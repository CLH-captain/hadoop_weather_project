import os

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
MODEL_DIR = os.path.join(BACKEND_DIR, 'models')
SQL_DIR = os.path.join(BACKEND_DIR, 'sql')
BIGDATA_HIVE_EXPORT = os.path.join(PROJECT_ROOT, 'bigdata', 'data', 'hive_export')
BIGDATA_SPARK_EXPORT = os.path.join(PROJECT_ROOT, 'bigdata', 'data', 'spark_export')


def _load_dotenv():
    """轻量读取 backend/.env，不引入额外依赖"""
    env_path = os.path.join(BACKEND_DIR, '.env')
    if not os.path.exists(env_path):
        return
    with open(env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, value = line.partition('=')
            os.environ[key.strip()] = value.strip()


_load_dotenv()

# MySQL
DB_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', ''),
    'database': os.getenv('MYSQL_DATABASE', 'hadoop_project'),
    'port': int(os.getenv('MYSQL_PORT', '3306')),
    'charset': 'utf8mb4',
    'use_unicode': True,
    'autocommit': True,
}

# Flask
DEBUG = os.getenv('FLASK_DEBUG', 'true').lower() in ('1', 'true', 'yes')

# 安全与第三方服务
SECRET_KEY = os.getenv('JWT_SECRET', 'dev-only-change-in-production')
# 气象日级记录低于此阈值视为数据不足，实况/可视化中排除（当前 5 城：盐城/包头/兰州/南通/温州）
WEATHER_SPARSE_DAY_THRESHOLD = int(os.getenv('WEATHER_SPARSE_DAY_THRESHOLD', '100'))

QWEATHER_ENABLED = os.getenv('QWEATHER_ENABLED', 'false').lower() in ('1', 'true', 'yes')
QWEATHER_API_KEY = os.getenv('QWEATHER_API_KEY', '')
QWEATHER_API_HOST = os.getenv('QWEATHER_API_HOST', 'mb46h4gguj.re.qweatherapi.com')
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').rstrip('/')
OLLAMA_CHAT_URL = os.getenv('OLLAMA_CHAT_URL', f'{OLLAMA_BASE_URL}/api/chat')
OLLAMA_API_URL = os.getenv('OLLAMA_API_URL', f'{OLLAMA_BASE_URL}/api/generate')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'qwen3.5:4b')
OLLAMA_THINK = os.getenv('OLLAMA_THINK', 'true').lower() in ('1', 'true', 'yes')
OLLAMA_NUM_PREDICT = int(os.getenv('OLLAMA_NUM_PREDICT', '8192'))

FEATURE_COLS = [
    'month_num', 'season_num', 'weekday_num',
    'max_temp_lag1', 'max_temp_lag2', 'max_temp_lag3',
    'min_temp_lag1', 'min_temp_lag2', 'min_temp_lag3',
    'avg_max_temp_7d', 'avg_min_temp_7d', 'avg_humidity_7d',
    'sum_precipitation_7d', 'avg_aqi_7d',
]


def pymysql_config():
    return {k: v for k, v in DB_CONFIG.items()
            if k in ('host', 'user', 'password', 'database', 'port', 'charset')}
