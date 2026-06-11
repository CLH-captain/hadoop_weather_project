-- 分析任务 2：气象灾害日发生规律（分组 + 条件聚合 + 排序）
USE weather_dw;

DROP TABLE IF EXISTS ads_disaster_pattern;
CREATE TABLE ads_disaster_pattern
STORED AS ORC
AS
SELECT
    city,
    season,
    disaster_type,
    COUNT(*) AS disaster_days,
    ROUND(AVG(max_temp), 2) AS avg_max_temp,
    ROUND(AVG(min_temp), 2) AS avg_min_temp
FROM dwd_weather_detail
WHERE is_disaster = 1 AND disaster_type IS NOT NULL
GROUP BY city, season, disaster_type
HAVING COUNT(*) >= 2
ORDER BY disaster_days DESC, city;

SELECT * FROM ads_disaster_pattern LIMIT 10;
