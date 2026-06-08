"""清理 merged_weather_data.csv：统一城市名、去重"""
import os
import shutil
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import CITIES, MERGED_WEATHER_CSV, OUTPUT_ENCODING


def clean_city_name(name):
    key = str(name).strip().lower()
    return CITIES.get(key, name)


def main():
    if not os.path.exists(MERGED_WEATHER_CSV):
        print(f'文件不存在: {MERGED_WEATHER_CSV}')
        return

    backup = MERGED_WEATHER_CSV.replace('.csv', '_backup_before_clean.csv')
    shutil.copy2(MERGED_WEATHER_CSV, backup)
    print(f'已备份: {backup}')

    df = pd.read_csv(MERGED_WEATHER_CSV, encoding='utf-8')
    print(f'清理前: {len(df)} 条, 城市: {df["city"].nunique()} 个')

    df['city'] = df['city'].apply(clean_city_name)
    before = len(df)
    df = df.drop_duplicates(subset=['city', 'date'], keep='last')
    print(f'去重: {before} -> {len(df)}')

    df['date_parsed'] = pd.to_datetime(df['date'], errors='coerce')
    df = df.sort_values('date_parsed').drop(columns=['date_parsed'])
    df.to_csv(MERGED_WEATHER_CSV, index=False, encoding=OUTPUT_ENCODING)
    print(f'已保存: {MERGED_WEATHER_CSV}')


if __name__ == '__main__':
    main()
