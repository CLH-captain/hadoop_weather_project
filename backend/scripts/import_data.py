"""从 crawler CSV 导入天气数据到 MySQL"""
import os
import re
import sys

import pandas as pd
import pymysql

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import CSV_PATH, SQL_DIR, pymysql_config

PREDICTIONS_SQL = os.path.join(SQL_DIR, 'create_predictions_table.sql')


def convert_date(date_str):
    match = re.match(r'(\d{4})年(\d{2})月(\d{2})日', str(date_str))
    if match:
        return f'{match.group(1)}-{match.group(2)}-{match.group(3)}'
    return None


def main():
    conn = pymysql.connect(**pymysql_config())
    cursor = conn.cursor()

    print('1. 创建预测表...')
    with open(PREDICTIONS_SQL, encoding='utf-8') as f:
        cursor.execute(f.read())
    print('   完成')

    print('\n2. 读取 CSV...')
    df = pd.read_csv(CSV_PATH, encoding='utf-8')
    df['date_converted'] = df['date'].apply(convert_date)
    df = df.dropna(subset=['date_converted'])
    df = df.drop_duplicates(subset=['city', 'date_converted'], keep='last')
    print(f'   待导入 {len(df)} 条')

    print('\n3. 写入 weather_data...')
    inserted = skipped = 0
    sql = """
        INSERT IGNORE INTO weather_data
        (city, date, day_weather, night_weather, max_temp, min_temp, wind_direction, wind_level)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    for _, row in df.iterrows():
        try:
            cursor.execute(sql, (
                row['city'], row['date_converted'],
                row['day_weather'] if pd.notna(row.get('day_weather')) else '',
                row['night_weather'] if pd.notna(row.get('night_weather')) else '',
                row['max_temp'] if pd.notna(row['max_temp']) else None,
                row['min_temp'] if pd.notna(row['min_temp']) else None,
                row['wind_direction'] if pd.notna(row.get('wind_direction')) else '',
                row['wind_level'] if pd.notna(row.get('wind_level')) else '',
            ))
            inserted += 1
        except Exception as e:
            skipped += 1
            if skipped <= 3:
                print(f'   跳过: {row["city"]} {row["date_converted"]} - {e}')

    conn.commit()
    print(f'   成功 {inserted} 条, 跳过 {skipped} 条')

    cursor.execute('SELECT COUNT(*) FROM weather_data')
    print(f'\n4. weather_data 共 {cursor.fetchone()[0]} 条')
    cursor.close()
    conn.close()
    print('\n导入完成')
    print('\n建议继续执行:')
    print('  python scripts/import_air_quality.py  # 如有空气质量 CSV')
    print('  python scripts/seed_derived_data.py')
    print('  python scripts/rebuild_features.py')
    print('  python scripts/retrain_model.py')
    print('  python scripts/generate_forecasts.py')


if __name__ == '__main__':
    main()
