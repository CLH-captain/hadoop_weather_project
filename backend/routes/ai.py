from flask import Blueprint, jsonify, request
import requests
import json

from config import OLLAMA_API_URL, OLLAMA_MODEL

bp = Blueprint('ai', __name__, url_prefix='/api/ai')

# 聊天接口
@bp.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '')
        
        if not user_message:
            return jsonify({
                'status': 'error',
                'message': '消息不能为空'
            }), 400
        
        # 构建提示词（针对气象领域优化）
        prompt = f"""你是一个专业的气象数据分析助手。请用简洁、专业的语言回答以下问题：

问题：{user_message}

请提供准确、有用的回答。"""
        
        # 调用 Ollama API
        response = requests.post(
            OLLAMA_API_URL,
            json={
                'model': OLLAMA_MODEL,
                'prompt': prompt,
                'stream': False
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get('response', '抱歉，我无法生成回答。')
            
            return jsonify({
                'status': 'success',
                'response': ai_response
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': 'Ollama API 调用失败'
            }), 500
            
    except requests.exceptions.Timeout:
        return jsonify({
            'status': 'error',
            'message': 'AI 响应超时，请重试'
        }), 504
    except requests.exceptions.ConnectionError:
        return jsonify({
            'status': 'error',
            'message': 'Ollama 服务未启动，请先运行 ollama serve'
        }), 503
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# 流式聊天接口（可选，用于逐字显示）
@bp.route('/chat-stream', methods=['POST'])
def chat_stream():
    try:
        data = request.json
        user_message = data.get('message', '')
        
        if not user_message:
            return jsonify({
                'status': 'error',
                'message': '消息不能为空'
            }), 400
        
        prompt = f"""你是一个专业的气象数据分析助手。请用简洁、专业的语言回答以下问题：

问题：{user_message}

请提供准确、有用的回答。"""
        
        def generate():
            response = requests.post(
                OLLAMA_API_URL,
                json={
                    'model': OLLAMA_MODEL,
                    'prompt': prompt,
                    'stream': True
                },
                stream=True,
                timeout=60
            )
            
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if 'response' in chunk:
                            yield f"data: {json.dumps({'text': chunk['response']})}\n\n"
                    except:
                        pass
        
        return generate(), {
            'Content-Type': 'text/event-stream',
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# 检查 Ollama 服务状态
@bp.route('/status', methods=['GET'])
def check_status():
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=5)
        if response.status_code == 200:
            models = response.json().get('models', [])
            return jsonify({
                'status': 'success',
                'ollama_running': True,
                'models': [m['name'] for m in models]
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'ollama_running': False
            }), 200
    except:
        return jsonify({
            'status': 'error',
            'ollama_running': False,
            'message': 'Ollama 服务未启动'
        }), 200
