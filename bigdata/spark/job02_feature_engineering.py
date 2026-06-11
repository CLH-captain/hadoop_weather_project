# -*- coding: utf-8 -*-
"""Spark job 2: feature engineering with window functions and join."""
import os
import sys

from pyspark.sql import functions as F
from pyspark.sql.window import Window

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spark_utils import build_spark_session


def main():
    spark, cfg = build_spark_session('weather_feature_engineering')
    weather_path = '{}/dwd/weather/daily_city/*.csv'.format(cfg['hdfs_base'])
    air_path = '{}/dwd/air/daily/*.csv'.format(cfg['hdfs_base'])

    weather = (
        spark.read.option('header', True).option('inferSchema', True).csv(weather_path)
        .withColumn('dt', F.to_date('date'))
        .filter(F.col('dt').isNotNull() & (F.col('city') != ''))
    )

    air = (
        spark.read.option('header', True).option('inferSchema', True).csv(air_path)
        .select(
            'city',
            'date',
            F.col('aqi_mean').alias('aqi'),
            F.col('pm25_mean').alias('pm25'),
        )
    )
    joined = weather.join(air, on=['city', 'date'], how='left')

    w = Window.partitionBy('city').orderBy('dt')
    w7 = w.rowsBetween(-6, 0)

    features = (
        joined
        .withColumn('month_num', F.month('dt'))
        .withColumn('weekday_num', F.expr("cast(date_format(dt, 'u') as int)"))
        .withColumn(
            'season_num',
            F.when(F.col('month_num').isin(3, 4, 5), 1)
            .when(F.col('month_num').isin(6, 7, 8), 2)
            .when(F.col('month_num').isin(9, 10, 11), 3)
            .otherwise(4),
        )
        .withColumn('max_temp_lag1', F.lag('max_temp', 1).over(w))
        .withColumn('max_temp_lag2', F.lag('max_temp', 2).over(w))
        .withColumn('max_temp_lag3', F.lag('max_temp', 3).over(w))
        .withColumn('min_temp_lag1', F.lag('min_temp', 1).over(w))
        .withColumn('min_temp_lag2', F.lag('min_temp', 2).over(w))
        .withColumn('min_temp_lag3', F.lag('min_temp', 3).over(w))
        .withColumn('avg_max_temp_7d', F.round(F.avg('max_temp').over(w7), 2))
        .withColumn('avg_min_temp_7d', F.round(F.avg('min_temp').over(w7), 2))
        .withColumn('avg_aqi_7d', F.round(F.avg('aqi').over(w7), 2))
        .withColumn('target_max_temp', F.lead('max_temp', 1).over(w))
        .withColumn('target_min_temp', F.lead('min_temp', 1).over(w))
        .filter(F.col('max_temp_lag3').isNotNull())
    )

    features.cache()
    output = '{}/spark/output/train_features'.format(cfg['hdfs_base'])
    (
        features.select(
            'city', F.col('dt').alias('feature_date'),
            'month_num', 'season_num', 'weekday_num',
            'max_temp_lag1', 'max_temp_lag2', 'max_temp_lag3',
            'min_temp_lag1', 'min_temp_lag2', 'min_temp_lag3',
            'avg_max_temp_7d', 'avg_min_temp_7d', 'avg_aqi_7d',
            'target_max_temp', 'target_min_temp',
        )
        .write.mode('overwrite').option('header', True).csv(output)
    )
    row_count = features.count()
    print('train_features written: {}'.format(output))
    print('count: {}'.format(row_count))
    spark.stop()


if __name__ == '__main__':
    main()
