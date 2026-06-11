# -*- coding: utf-8 -*-
"""Spark job shared config (Python 2.7 + Spark 2.1 compatible)."""
import os


def _bigdata_dir():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config():
    bigdata_dir = _bigdata_dir()
    cfg = {
        'hdfs_user': os.getenv('HDFS_USER', 'your_username'),
        'hdfs_base': os.getenv('HDFS_BASE', '/user/your_username/weather'),
        'hive_db': os.getenv('HIVE_DB', 'weather_dw'),
        'spark_master': os.getenv('SPARK_MASTER', 'local[*]'),
    }
    env_file = os.path.join(bigdata_dir, 'config.env')
    if os.path.isfile(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, value = line.split('=', 1)
                key = key.strip().lower()
                value = value.strip()
                if key == 'hdfs_user':
                    cfg['hdfs_user'] = value
                elif key == 'hdfs_base':
                    cfg['hdfs_base'] = value
                elif key == 'hive_db':
                    cfg['hive_db'] = value
                elif key == 'spark_master':
                    cfg['spark_master'] = value
    if '${' in cfg['hdfs_base'] and cfg['hdfs_user'] not in ('your_username', ''):
        cfg['hdfs_base'] = '/user/{}/weather'.format(cfg['hdfs_user'])
    return cfg


def build_spark_session(app_name):
    from pyspark.sql import SparkSession

    cfg = load_config()
    builder = (
        SparkSession.builder
        .appName(app_name)
        .master(cfg['spark_master'])
        .config('spark.sql.shuffle.partitions', '8')
    )
    if cfg['spark_master'].startswith('yarn') or os.getenv('ENABLE_HIVE_SUPPORT') == '1':
        builder = builder.enableHiveSupport()
    return builder.getOrCreate(), cfg
