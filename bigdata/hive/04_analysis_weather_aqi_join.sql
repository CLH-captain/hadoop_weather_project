-- 分析任务 3：天气与空气质量关联（城市日级 JOIN）
USE weather_dw;

DROP TABLE IF EXISTS dwd_weather_aqi_join;
CREATE TABLE dwd_weather_aqi_join STORED AS ORC AS
SELECT
    w.city,
    CAST(w.data_date AS DATE) AS dt,
    w.season,
    w.max_temp,
    w.min_temp,
    CASE WHEN w.total_precip_1h > 0 THEN 1 ELSE 0 END AS is_rainy,
    a.aqi_mean AS aqi,
    a.pm25_mean AS pm25,
    a.pm10_mean AS pm10,
    a.aqi_max
FROM ods_weather_daily_city w
INNER JOIN ods_air_daily a
    ON w.city = a.city AND w.data_date = a.data_date;

DROP TABLE IF EXISTS ads_weather_aqi_corr;
CREATE TABLE ads_weather_aqi_corr STORED AS ORC AS
SELECT
    city,
    season,
    CASE
        WHEN is_rainy = 1 THEN 'rainy'
        WHEN max_temp >= 30 THEN 'hot'
        WHEN max_temp <= 5 THEN 'cold'
        ELSE 'mild'
    END AS weather_group,
    COUNT(*) AS sample_days,
    ROUND(AVG(aqi), 2) AS avg_aqi,
    ROUND(AVG(pm25), 2) AS avg_pm25,
    ROUND(AVG(max_temp), 2) AS avg_max_temp
FROM dwd_weather_aqi_join
WHERE aqi IS NOT NULL
GROUP BY city, season,
    CASE
        WHEN is_rainy = 1 THEN 'rainy'
        WHEN max_temp >= 30 THEN 'hot'
        WHEN max_temp <= 5 THEN 'cold'
        ELSE 'mild'
    END
ORDER BY city, season, weather_group;

SELECT * FROM ads_weather_aqi_corr LIMIT 10;
