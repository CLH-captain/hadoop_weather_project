-- 分析任务 1：各城市月度气温变化趋势
USE weather_dw;

DROP TABLE IF EXISTS ads_city_monthly_trend;
CREATE TABLE ads_city_monthly_trend STORED AS ORC AS
SELECT
    city,
    CONCAT(CAST(year AS STRING), '-', LPAD(CAST(month AS STRING), 2, '0')) AS year_month,
    ROUND(AVG(max_temp), 2) AS avg_max_temp,
    ROUND(AVG(min_temp), 2) AS avg_min_temp,
    ROUND(AVG(avg_temp), 2) AS avg_temp,
    ROUND(SUM(CASE WHEN total_precip_1h > 0 THEN 1 ELSE 0 END), 0) AS rainy_days,
    COUNT(*) AS record_days
FROM ods_weather_daily_city
WHERE city IS NOT NULL AND city != ''
GROUP BY city, year, month
ORDER BY city, year_month;

SELECT * FROM ads_city_monthly_trend LIMIT 10;
