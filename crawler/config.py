import json
import os
import sys

CRAWLER_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CRAWLER_DIR)
DATA_DIR = os.path.join(CRAWLER_DIR, 'data_output')
LOG_DIR = os.path.join(CRAWLER_DIR, 'logs')
BACKUP_DIR = os.path.join(CRAWLER_DIR, 'backup')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)

with open(os.path.join(CRAWLER_DIR, 'config.json'), encoding='utf-8') as f:
    _cfg = json.load(f)

CITIES = _cfg['cities']
SPIDER_SETTINGS = _cfg['spider_config']
VALIDATION = _cfg['data_validation']
OUTPUT_ENCODING = _cfg['output']['encoding']

WEATHER_BASE_URL = _cfg['spider_config']['base_url'] + _cfg['spider_config']['weather_path']
AIR_QUALITY_BASE_URL = _cfg['spider_config']['base_url'] + _cfg['spider_config']['air_quality_path']
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

MERGED_WEATHER_CSV = os.path.join(DATA_DIR, _cfg['output']['weather_merged_file'])
MERGED_AIR_QUALITY_CSV = os.path.join(DATA_DIR, _cfg['output']['air_quality_merged_file'])
TEMP_NEW_DATA_CSV = os.path.join(DATA_DIR, 'temp_new_data.csv')

# 复用 backend 数据库配置
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'backend'))
try:
    from config import DB_CONFIG  # noqa: E402
except ImportError:
    import os as _os
    DB_CONFIG = {
        'host': _os.getenv('MYSQL_HOST', 'localhost'),
        'user': _os.getenv('MYSQL_USER', 'root'),
        'password': _os.getenv('MYSQL_PASSWORD', ''),
        'database': _os.getenv('MYSQL_DATABASE', 'hive_weather_db'),
        'charset': 'utf8mb4',
    }
