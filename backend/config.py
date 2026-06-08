import os

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
MODEL_DIR = os.path.join(BACKEND_DIR, 'models')
SQL_DIR = os.path.join(BACKEND_DIR, 'sql')
CSV_PATH = os.path.join(PROJECT_ROOT, 'crawler', 'data_output', 'merged_weather_data.csv')
AIR_QUALITY_CSV = os.path.join(PROJECT_ROOT, 'crawler', 'data_output', 'merged_air_quality_data.csv')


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
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

# MySQL
DB_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', ''),
    'database': os.getenv('MYSQL_DATABASE', 'hive_weather_db'),
    'port': int(os.getenv('MYSQL_PORT', '3306')),
    'charset': 'utf8mb4',
    'use_unicode': True,
    'autocommit': True,
}

# Flask
DEBUG = os.getenv('FLASK_DEBUG', 'true').lower() in ('1', 'true', 'yes')

# 安全与第三方服务
SECRET_KEY = os.getenv('JWT_SECRET', 'dev-only-change-in-production')
QWEATHER_API_KEY = os.getenv('QWEATHER_API_KEY', '')
OLLAMA_API_URL = os.getenv('OLLAMA_API_URL', 'http://localhost:11434/api/generate')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'deepseek-r1:1.5b')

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
