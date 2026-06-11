"""根据已清洗的 weather_data / air_quality_data 生成行业指数（无随机填充）。"""
import os
import sys

import pymysql

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import pymysql_config

INDUSTRY_SQL = """
    INSERT INTO industry_index (city, date, agriculture_index, aviation_index, disaster_risk_index)
    SELECT
        w.city, w.date,
        ROUND(
            (CASE WHEN w.max_temp BETWEEN 15 AND 30 THEN 30 WHEN w.max_temp BETWEEN 10 AND 35 THEN 20 ELSE 10 END) +
            (CASE WHEN w.humidity BETWEEN 50 AND 80 THEN 30 WHEN w.humidity BETWEEN 40 AND 90 THEN 20 ELSE 10 END) +
            (CASE WHEN w.precipitation BETWEEN 5 AND 20 THEN 30 WHEN w.precipitation BETWEEN 0 AND 30 THEN 20 ELSE 10 END),
            1
        ),
        ROUND(
            (CASE WHEN w.wind_level LIKE '%1%' OR w.wind_level LIKE '%2%' THEN 40
                  WHEN w.wind_level LIKE '%3%' OR w.wind_level LIKE '%4%' THEN 30
                  WHEN w.wind_level LIKE '%5%' OR w.wind_level LIKE '%6%' THEN 15 ELSE 10 END) +
            (CASE WHEN a.aqi < 50 THEN 40 WHEN a.aqi < 100 THEN 30 WHEN a.aqi < 150 THEN 15 ELSE 5 END),
            1
        ),
        ROUND(
            (CASE WHEN w.day_weather LIKE '%暴雨%' THEN 80 WHEN w.day_weather LIKE '%大雨%' THEN 60
                  WHEN w.day_weather LIKE '%雷%' THEN 70 WHEN w.day_weather LIKE '%冰雹%' THEN 85
                  WHEN w.day_weather LIKE '%雾%' THEN 40 WHEN w.day_weather LIKE '%霾%' THEN 50
                  WHEN w.precipitation >= 25 THEN 55 WHEN w.precipitation > 0 THEN 35 ELSE 20 END),
            1
        )
    FROM weather_data w
    LEFT JOIN air_quality_data a ON w.city = a.city AND w.date = a.date
    WHERE NOT EXISTS (
        SELECT 1 FROM industry_index i WHERE i.city = w.city AND i.date = w.date
    )
"""


def main():
    conn = pymysql.connect(**pymysql_config())
    cursor = conn.cursor()
    print('生成 industry_index（基于清洗后真实字段）...')
    cursor.execute(INDUSTRY_SQL)
    print(f'   写入 {cursor.rowcount} 行')
    conn.commit()
    cursor.close()
    conn.close()
    print('完成')


if __name__ == '__main__':
    main()
