-- 创建 Hive 数据库
CREATE DATABASE IF NOT EXISTS weather_dw
COMMENT '气象大数据仓库'
LOCATION '/user/${hiveconf:hdfs_user}/weather/hive/warehouse';

USE weather_dw;
