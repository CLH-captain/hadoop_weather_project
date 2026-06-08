from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector
import threading
import time

from config import DB_CONFIG
from routes import auth, ai, data, predict, realtime

app = Flask(__name__)
CORS(app)


class NonAsciiJSONProvider(app.json_provider_class):
    def dumps(self, obj, **kwargs):
        kwargs.setdefault('ensure_ascii', False)
        kwargs.setdefault('sort_keys', False)
        return super().dumps(obj, **kwargs)


app.json_provider_class = NonAsciiJSONProvider
app.json = NonAsciiJSONProvider(app)


@app.after_request
def after_request(response):
    response.headers['Content-Type'] = 'application/json; charset=utf-8'
    return response


app.register_blueprint(auth.bp)
app.register_blueprint(ai.bp)
app.register_blueprint(data.bp)
app.register_blueprint(predict.bp)
app.register_blueprint(realtime.bp)

realtime.init_realtime_table()


def _scheduler():
    time.sleep(3)
    realtime.refresh_all_cities()
    while True:
        time.sleep(3600)
        realtime.refresh_all_cities()


threading.Thread(target=_scheduler, daemon=True).start()


@app.route('/api/health', methods=['GET'])
def health():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        conn.close()
        return jsonify({'status': 'ok', 'message': 'Database connected'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
