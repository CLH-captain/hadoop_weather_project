-- ODS / DWD 建表（外部表 → hdfs_bundle / warehouse 分层路径）
-- 执行: hive -hiveconf hdfs_user=你的用户名 -f bigdata/hive/01_create_ods.sql

USE weather_dw;

-- ========== 气象：小时级 ==========
DROP TABLE IF EXISTS ods_weather_hourly;
CREATE EXTERNAL TABLE ods_weather_hourly (
    station_key         STRING,
    station_usaf        STRING,
    station_wban        STRING,
    station_name        STRING,
    country             STRING,
    city_cn             STRING,
    datetime            STRING,
    data_date           STRING,
    hour                INT,
    year                INT,
    month               INT,
    season              STRING,
    temp_c              DOUBLE,
    dew_point_c         DOUBLE,
    pressure_hpa        DOUBLE,
    wind_direction_deg  DOUBLE,
    wind_direction_cn   STRING,
    wind_speed_ms       DOUBLE,
    wind_level          STRING,
    sky_code            DOUBLE,
    precip_1h_mm        DOUBLE,
    precip_6h_mm        DOUBLE,
    data_source         STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dwd/weather/hourly'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== 气象：站点日级 ==========
DROP TABLE IF EXISTS ods_weather_daily_station;
CREATE EXTERNAL TABLE ods_weather_daily_station (
    station_key      STRING,
    station_name     STRING,
    country          STRING,
    city_cn          STRING,
    data_date        STRING,
    year             INT,
    month            INT,
    season           STRING,
    max_temp         DOUBLE,
    min_temp         DOUBLE,
    avg_temp         DOUBLE,
    avg_dew_point    DOUBLE,
    avg_pressure     DOUBLE,
    total_precip_1h  DOUBLE,
    avg_wind_speed   DOUBLE,
    wind_direction_deg DOUBLE,
    sky_code         DOUBLE,
    obs_hours        INT,
    temp_range       DOUBLE,
    wind_direction_cn STRING,
    wind_level       STRING,
    day_weather      STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dwd/weather/daily_station'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== 气象：城市日级 ==========
DROP TABLE IF EXISTS ods_weather_daily_city;
CREATE EXTERNAL TABLE ods_weather_daily_city (
    data_date        STRING,
    year             INT,
    month            INT,
    season           STRING,
    max_temp         DOUBLE,
    min_temp         DOUBLE,
    avg_temp         DOUBLE,
    total_precip_1h  DOUBLE,
    avg_wind_speed   DOUBLE,
    obs_hours        INT,
    station_count    INT,
    city             STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dwd/weather/daily_city'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== 空气：小时级 ==========
DROP TABLE IF EXISTS ods_air_hourly;
CREATE EXTERNAL TABLE ods_air_hourly (
    city         STRING,
    data_date    STRING,
    hour         INT,
    datetime     STRING,
    year         INT,
    month        INT,
    season       STRING,
    aqi          INT,
    aqi_level    STRING,
    pm25         DOUBLE,
    pm10         DOUBLE,
    pm25_24h     DOUBLE,
    data_source  STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dwd/air/hourly'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== 空气：日级 ==========
DROP TABLE IF EXISTS ods_air_daily;
CREATE EXTERNAL TABLE ods_air_daily (
    city            STRING,
    data_date       STRING,
    year            INT,
    month           INT,
    season          STRING,
    aqi_mean        DOUBLE,
    aqi_max         INT,
    aqi_min         INT,
    pm25_mean       DOUBLE,
    pm25_max        DOUBLE,
    pm10_mean       DOUBLE,
    pm10_max        DOUBLE,
    pm25_24h_mean   DOUBLE,
    valid_hours     INT,
    data_source     STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dwd/air/daily'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== 维表 ==========
DROP TABLE IF EXISTS dim_station;
CREATE EXTERNAL TABLE dim_station (
    station_key  STRING,
    station_usaf STRING,
    station_wban STRING,
    station_name STRING,
    country      STRING,
    icao         STRING,
    lat          DOUBLE,
    lon          DOUBLE,
    elev_m       DOUBLE,
    city_cn      STRING,
    begin_date   STRING,
    end_date     STRING,
    data_source  STRING
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/${hiveconf:hdfs_user}/weather/dim/station'
TBLPROPERTIES ('skip.header.line.count'='1');

-- ========== DWD 物化（供分析 SQL 使用） ==========
DROP TABLE IF EXISTS dwd_weather_detail;
CREATE TABLE dwd_weather_detail STORED AS ORC AS
SELECT
    city_cn AS city,
    CAST(data_date AS DATE) AS dt,
    year,
    month,
    season,
    day_weather,
    day_weather AS night_weather,
    max_temp,
    min_temp,
    avg_temp,
    temp_range AS temp_diff,
    wind_direction_cn AS wind_direction,
    wind_level,
    CASE WHEN total_precip_1h > 0 OR day_weather LIKE '%雨%' THEN 1 ELSE 0 END AS is_rainy,
  -- day_weather 多为晴/阴/雨，需结合气温与降水判定灾害日
    CASE
        WHEN min_temp <= -20 THEN '极端低温'
        WHEN max_temp >= 40 THEN '极端高温'
        WHEN day_weather RLIKE '暴雨|大雨|雷|冰雹|暴雪|大雾|霾|沙尘' THEN day_weather
        WHEN total_precip_1h >= 10 THEN '强降雨'
        ELSE NULL
    END AS disaster_type,
    CASE
        WHEN min_temp <= -20 OR max_temp >= 40
            OR day_weather RLIKE '暴雨|大雨|雷|冰雹|暴雪|大雾|霾|沙尘'
            OR total_precip_1h >= 10 THEN 1
        ELSE 0
    END AS is_disaster
FROM ods_weather_daily_station
WHERE city_cn IS NOT NULL AND city_cn != '' AND data_date IS NOT NULL;

DROP TABLE IF EXISTS dwd_air_detail;
CREATE TABLE dwd_air_detail STORED AS ORC AS
SELECT
    city,
    CAST(data_date AS DATE) AS dt,
    year,
    month,
    season,
    CAST(aqi_mean AS INT) AS aqi,
    pm25_mean AS pm25,
    pm10_mean AS pm10,
    aqi_max,
    valid_hours
FROM ods_air_daily
WHERE city IS NOT NULL AND data_date IS NOT NULL;
