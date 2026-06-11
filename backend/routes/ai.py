from flask import Blueprint, jsonify, request, Response, stream_with_context
import requests
import json

from config import (
    OLLAMA_CHAT_URL,
    OLLAMA_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_THINK,
    OLLAMA_NUM_PREDICT,
)

bp = Blueprint('ai', __name__, url_prefix='/api/ai')

OLLAMA_TIMEOUT = 180
SYSTEM_PROMPT = (
    '你是专业的气象数据分析助手。'
    '思考阶段：只做简要推理（尽量控制在150字以内），不要长篇复述题目。'
    '回答阶段：给出充分、具体、对用户有用的正文，'
    '优先分点说明，包含结论、依据与建议；正文至少100字，复杂问题可更长。'
    '使用简洁专业的中文。'
)


def _chat_body(user_message, stream=True):
    return {
        'model': OLLAMA_MODEL,
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': user_message},
        ],
        'stream': stream,
        'think': OLLAMA_THINK,
        'options': {
            'num_predict': OLLAMA_NUM_PREDICT,
        },
    }


def _sse(payload):
    return f'data: {json.dumps(payload, ensure_ascii=False)}\n\n'


@bp.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json or {}
        user_message = (data.get('message') or '').strip()
        if not user_message:
            return jsonify({'status': 'error', 'message': '消息不能为空'}), 400

        response = requests.post(
            OLLAMA_CHAT_URL,
            json=_chat_body(user_message, stream=False),
            timeout=OLLAMA_TIMEOUT,
        )
        if response.status_code != 200:
            try:
                err = response.json().get('error', response.text)
            except Exception:
                err = response.text or f'HTTP {response.status_code}'
            return jsonify({
                'status': 'error',
                'message': f'Ollama 调用失败（{OLLAMA_MODEL}）：{err}',
            }), 500

        message = response.json().get('message', {})
        return jsonify({
            'status': 'success',
            'response': message.get('content', ''),
            'thinking': message.get('thinking', ''),
        }), 200

    except requests.exceptions.Timeout:
        return jsonify({
            'status': 'error',
            'message': f'AI 响应超时（>{OLLAMA_TIMEOUT}s）',
        }), 504
    except requests.exceptions.ConnectionError:
        return jsonify({'status': 'error', 'message': 'Ollama 服务未启动'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/chat-stream', methods=['POST'])
def chat_stream():
    data = request.json or {}
    user_message = (data.get('message') or '').strip()
    if not user_message:
        return jsonify({'status': 'error', 'message': '消息不能为空'}), 400

    def event_stream():
        try:
            response = requests.post(
                OLLAMA_CHAT_URL,
                json=_chat_body(user_message, stream=True),
                stream=True,
                timeout=OLLAMA_TIMEOUT,
            )
            if response.status_code != 200:
                try:
                    err = response.json().get('error', response.text)
                except Exception:
                    err = response.text or f'HTTP {response.status_code}'
                yield _sse({'error': f'Ollama 调用失败（{OLLAMA_MODEL}）：{err}'})
                return

            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                    msg = chunk.get('message', {})
                    if msg.get('thinking'):
                        yield _sse({'thinking': msg['thinking']})
                    if msg.get('content'):
                        yield _sse({'text': msg['content']})
                except json.JSONDecodeError:
                    continue

            yield _sse({'done': True})
        except requests.exceptions.Timeout:
            yield _sse({'error': f'AI 响应超时（>{OLLAMA_TIMEOUT}s）'})
        except requests.exceptions.ConnectionError:
            yield _sse({'error': 'Ollama 服务未启动'})
        except Exception as e:
            yield _sse({'error': str(e)})

    return Response(
        stream_with_context(event_stream()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive',
        },
    )


@bp.route('/status', methods=['GET'])
def check_status():
    try:
        tags_url = f'{OLLAMA_BASE_URL}/api/tags'
        response = requests.get(tags_url, timeout=5)
        if response.status_code == 200:
            models = [m['name'] for m in response.json().get('models', [])]
            model_ok = OLLAMA_MODEL in models or any(
                m.startswith(OLLAMA_MODEL.split(':')[0]) for m in models
            )
            return jsonify({
                'status': 'success',
                'ollama_running': True,
                'models': models,
                'current_model': OLLAMA_MODEL,
                'model_ready': model_ok,
                'think_enabled': OLLAMA_THINK,
            }), 200
        return jsonify({'status': 'error', 'ollama_running': False}), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'ollama_running': False,
            'message': str(e),
        }), 200
