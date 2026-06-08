"""验证特征表与原始数据"""
import os
import sys

import pymysql

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import pymysql_config


def main():
    conn = pymysql.connect(**pymysql_config())
    cur = conn.cursor()

    cur.execute('SELECT MIN(feature_date), MAX(feature_date), COUNT(*) FROM ads_weather_train_features')
    r = cur.fetchone()
    print(f'特征表: {r[0]} ~ {r[1]}, 共 {r[2]} 条')

    cur.execute('SELECT MIN(date), MAX(date) FROM weather_data')
    r = cur.fetchone()
    print(f'原始数据: {r[0]} ~ {r[1]}')

    cur.execute("SELECT COUNT(*) FROM ads_weather_train_features WHERE feature_date >= '2026-03-01'")
    print(f'3月后特征: {cur.fetchone()[0]} 条')

    conn.close()


if __name__ == '__main__':
    main()
