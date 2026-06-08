"""根据 weather_data 生成湿度、降水、行业指数等派生数据"""
import os
import sys

import pymysql

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import pymysql_config

SQL_STATEMENTS = [
    """
    UPDATE weather_data SET humidity = CASE
        WHEN day_weather LIKE '%雨%' THEN ROUND(70 + RAND() * 25, 1)
        WHEN day_weather LIKE '%云%' THEN ROUND(55 + RAND() * 25, 1)
        WHEN day_weather LIKE '%晴%' THEN ROUND(30 + RAND() * 30, 1)
        WHEN day_weather LIKE '%阴%' THEN ROUND(50 + RAND() * 30, 1)
        ELSE ROUND(50 + RAND() * 30, 1)
    END
    WHERE humidity IS NULL OR humidity = 0
    """,
    """
    UPDATE weather_data SET precipitation = CASE
        WHEN day_weather LIKE '%暴雨%' THEN ROUND(30 + RAND() * 50, 1)
        WHEN day_weather LIKE '%大雨%' THEN ROUND(10 + RAND() * 40, 1)
        WHEN day_weather LIKE '%中雨%' THEN ROUND(5 + RAND() * 10, 1)
        WHEN day_weather LIKE '%小雨%' THEN ROUND(0.1 + RAND() * 5, 1)
        WHEN day_weather LIKE '%雨%' THEN ROUND(0.5 + RAND() * 3, 1)
        ELSE 0
    END
    WHERE precipitation IS NULL OR precipitation = 0
    """,
    """
    INSERT INTO industry_index (city, date, agriculture_index, aviation_index, disaster_risk_index)
    SELECT
        w.city, w.date,
        ROUND(
            (CASE WHEN w.max_temp BETWEEN 15 AND 30 THEN 30 WHEN w.max_temp BETWEEN 10 AND 35 THEN 20 ELSE 10 END) +
            (CASE WHEN w.humidity BETWEEN 50 AND 80 THEN 30 WHEN w.humidity BETWEEN 40 AND 90 THEN 20 ELSE 10 END) +
            (CASE WHEN w.precipitation BETWEEN 5 AND 20 THEN 30 WHEN w.precipitation BETWEEN 0 AND 30 THEN 20 ELSE 10 END) +
            RAND() * 10, 1
        ),
        ROUND(
            (CASE WHEN w.wind_level LIKE '%1-2%' THEN 40 WHEN w.wind_level LIKE '%3-4%' THEN 30
                  WHEN w.wind_level LIKE '%5-6%' THEN 15 ELSE 10 END) +
            (CASE WHEN a.aqi < 50 THEN 40 WHEN a.aqi < 100 THEN 30 WHEN a.aqi < 150 THEN 15 ELSE 5 END) +
            RAND() * 10, 1
        ),
        ROUND(
            (CASE WHEN w.day_weather LIKE '%暴雨%' THEN 80 WHEN w.day_weather LIKE '%大雨%' THEN 60
                  WHEN w.day_weather LIKE '%雷%' THEN 70 WHEN w.day_weather LIKE '%冰雹%' THEN 85
                  WHEN w.day_weather LIKE '%雾%' THEN 40 WHEN w.day_weather LIKE '%霾%' THEN 50 ELSE 20 END) +
            RAND() * 15, 1
        )
    FROM weather_data w
    LEFT JOIN air_quality_data a ON w.city = a.city AND w.date = a.date
    WHERE NOT EXISTS (
        SELECT 1 FROM industry_index i WHERE i.city = w.city AND i.date = w.date
    )
    """,
]


def main():
    conn = pymysql.connect(**pymysql_config())
    cursor = conn.cursor()
    for i, sql in enumerate(SQL_STATEMENTS, 1):
        print(f'{i}. 执行派生数据 SQL...')
        cursor.execute(sql)
        print(f'   影响 {cursor.rowcount} 行')
    conn.commit()
    cursor.close()
    conn.close()
    print('\n派生数据生成完成')


if __name__ == '__main__':
    main()
