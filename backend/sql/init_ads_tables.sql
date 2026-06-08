-- ============================================
-- ADS 层：机器学习与预测结果表
-- ============================================

CREATE TABLE IF NOT EXISTS ads_weather_forecast_7d (
    id INT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(50),
    base_date DATE,
    target_date DATE,
    day_offset INT,
    pred_max_temp FLOAT,
    pred_min_temp FLOAT,
    pred_avg_temp FLOAT,
    risk_level VARCHAR(10),
    warning_type VARCHAR(50),
    model_name VARCHAR(50),
    model_version VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ads_weather_train_features (
    id INT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(50),
    feature_date DATE,
    month_num INT,
    season_num INT,
    weekday_num INT,
    max_temp_lag1 FLOAT,
    max_temp_lag2 FLOAT,
    max_temp_lag3 FLOAT,
    min_temp_lag1 FLOAT,
    min_temp_lag2 FLOAT,
    min_temp_lag3 FLOAT,
    avg_max_temp_7d FLOAT,
    avg_min_temp_7d FLOAT,
    avg_humidity_7d FLOAT,
    sum_precipitation_7d FLOAT,
    avg_aqi_7d FLOAT,
    target_max_temp FLOAT,
    target_min_temp FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
