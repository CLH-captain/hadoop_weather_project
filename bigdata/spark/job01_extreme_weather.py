# -*- coding: utf-8 -*-
"""Spark job 1: extreme weather event detection."""
import os
import sys

from pyspark.sql import functions as F
from pyspark.sql.window import Window

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spark_utils import build_spark_session


def main():
    spark, cfg = build_spark_session('extreme_weather_detection')
    hdfs_csv = '{}/dwd/weather/daily_city/*.csv'.format(cfg['hdfs_base'])

    df = (
        spark.read.option('header', True).option('inferSchema', True).csv(hdfs_csv)
        .withColumn('dt', F.to_date('date'))
        .filter(F.col('dt').isNotNull() & (F.col('city') != ''))
        .withColumn('is_disaster', F.when(F.col('total_precip_1h') >= 25, 1).otherwise(0))
    )
    df.cache()

    thresholds = (
        df.groupBy('city')
        .agg(F.expr('percentile_approx(max_temp, 0.95)').alias('p95_max_temp'))
    )

    w = Window.partitionBy('city').orderBy('dt').rowsBetween(-6, 0)
    enriched = (
        df
        .withColumn('rolling_7d_avg_max', F.round(F.avg('max_temp').over(w), 2))
        .withColumn('rolling_7d_avg_min', F.round(F.avg('min_temp').over(w), 2))
        .join(F.broadcast(thresholds), on='city', how='left')
        .withColumn(
            'is_extreme_heat',
            F.when(F.col('max_temp') >= F.col('p95_max_temp'), 1).otherwise(0),
        )
        .withColumn(
            'is_extreme_disaster',
            F.when(F.col('is_disaster') == 1, 1).otherwise(0),
        )
    )

    result = (
        enriched.filter((F.col('is_extreme_heat') == 1) | (F.col('is_extreme_disaster') == 1))
        .select(
            'city', 'date', F.lit('').alias('day_weather'), 'max_temp', 'min_temp',
            'rolling_7d_avg_max', 'rolling_7d_avg_min', 'p95_max_temp',
            'is_extreme_heat', 'is_extreme_disaster',
        )
        .orderBy(F.col('max_temp').desc())
    )

    output = '{}/spark/output/extreme_events'.format(cfg['hdfs_base'])
    result.write.mode('overwrite').option('header', True).csv(output)
    print('extreme_events written: {}'.format(output))
    print('count: {}'.format(result.count()))
    result.show(10, truncate=False)
    spark.stop()


if __name__ == '__main__':
    main()
