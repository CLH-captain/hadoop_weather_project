"""从 crawler CSV 导入空气质量数据（需先爬取并合并）"""
import os
import sys

import pandas as pd
import pymysql

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import AIR_QUALITY_CSV, pymysql_config


def main():
    if not os.path.exists(AIR_QUALITY_CSV):
        print(f'文件不存在: {AIR_QUALITY_CSV}')
        print('请先运行 crawler 爬取空气质量并合并为 merged_air_quality_data.csv')
        return

    df = pd.read_csv(AIR_QUALITY_CSV, encoding='utf-8-sig')
    df = df.drop_duplicates(subset=['city', 'date'], keep='last')
    print(f'待导入 {len(df)} 条')

    conn = pymysql.connect(**pymysql_config())
    cursor = conn.cursor()
    sql = """
        INSERT IGNORE INTO air_quality_data
        (city, date, aqi, air_quality, pm25, pm10, no2, so2, co, o3)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    inserted = 0
    for _, row in df.iterrows():
        cursor.execute(sql, (
            row['city'], row['date'],
            row.get('aqi'), row.get('air_quality'),
            row.get('pm25'), row.get('pm10'),
            row.get('no2'), row.get('so2'),
            row.get('co'), row.get('o3'),
        ))
        inserted += 1
    conn.commit()
    cursor.close()
    conn.close()
    print(f'导入完成: {inserted} 条')


if __name__ == '__main__':
    main()
