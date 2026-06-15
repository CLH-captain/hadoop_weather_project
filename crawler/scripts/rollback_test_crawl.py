# -*- coding: utf-8 -*-
"""回滚测试爬取：气象 > 2025-08-24，空气 > 2026-06-06。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mysql.connector
import pandas as pd

from config import (
    DB_CONFIG,
    MERGED_AIR_QUALITY_CSV,
    MERGED_WEATHER_CSV,
    OUTPUT_ENCODING,
    TEMP_NEW_AIR_DATA_CSV,
    TEMP_NEW_DATA_CSV,
)

WEATHER_CUTOFF = '2025-08-24'
AIR_CUTOFF = '2026-06-06'


def trim_csv(path: str, cutoff: str) -> int:
    if not os.path.exists(path):
        print(f'跳过 CSV（不存在）: {path}')
        return 0
    df = pd.read_csv(path, encoding=OUTPUT_ENCODING)
    before = len(df)
    df = df[df['date'] <= cutoff]
    df.to_csv(path, index=False, encoding=OUTPUT_ENCODING)
    removed = before - len(df)
    print(f'CSV {os.path.basename(path)}: 删除 {removed} 条, 剩余 {len(df)}, max={df["date"].max()}')
    return removed


def delete_mysql(table: str, cutoff: str) -> int:
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(f'DELETE FROM `{table}` WHERE `date` > %s', (cutoff,))
    deleted = cur.rowcount
    conn.commit()
    cur.execute(f'SELECT MAX(`date`) FROM `{table}`')
    max_d = cur.fetchone()[0]
    cur.close()
    conn.close()
    print(f'MySQL {table}: 删除 {deleted} 条, max={max_d}')
    return deleted


def remove_temp():
    for p in (TEMP_NEW_DATA_CSV, TEMP_NEW_AIR_DATA_CSV):
        if os.path.exists(p):
            os.remove(p)
            print(f'已删除临时文件: {p}')


def main():
    print('=== 回滚测试爬取数据 ===')
    trim_csv(MERGED_WEATHER_CSV, WEATHER_CUTOFF)
    trim_csv(MERGED_AIR_QUALITY_CSV, AIR_CUTOFF)
    delete_mysql('weather_data', WEATHER_CUTOFF)
    delete_mysql('air_quality_data', AIR_CUTOFF)
    remove_temp()
    print('=== 完成 ===')


if __name__ == '__main__':
    main()
