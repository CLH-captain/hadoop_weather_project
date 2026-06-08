-- ============================================
-- ODS 层：业务原始数据表
-- ============================================

CREATE TABLE IF NOT EXISTS weather_data (
    id INT PRIMARY KEY AUTO_INCREMENT,
    city VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    day_weather VARCHAR(20),
    night_weather VARCHAR(20),
    max_temp FLOAT,
    min_temp FLOAT,
    humidity FLOAT,
    precipitation FLOAT,
    wind_direction VARCHAR(20),
    wind_level VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_city_date (city, date),
    INDEX idx_city (city),
    INDEX idx_date (date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS air_quality_data (
    id INT PRIMARY KEY AUTO_INCREMENT,
    city VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    aqi INT,
    air_quality VARCHAR(10),
    pm25 FLOAT,
    pm10 FLOAT,
    no2 FLOAT,
    so2 FLOAT,
    co FLOAT,
    o3 FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_city_date (city, date),
    INDEX idx_city (city),
    INDEX idx_date (date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS industry_index (
    id INT PRIMARY KEY AUTO_INCREMENT,
    city VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    agriculture_index FLOAT,
    aviation_index FLOAT,
    disaster_risk_index FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_city_date (city, date),
    INDEX idx_city (city),
    INDEX idx_date (date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS real_time_weather (
    id INT PRIMARY KEY AUTO_INCREMENT,
    city VARCHAR(50) NOT NULL,
    temp FLOAT,
    humidity FLOAT,
    aqi INT,
    weather VARCHAR(20),
    wind_speed FLOAT,
    update_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_city (city),
    INDEX idx_update_time (update_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 数据导入与衍生字段生成请使用 Python 脚本（在项目根目录 .venv 下执行）：
--   python backend/scripts/import_data.py
--   python backend/scripts/import_air_quality.py   # 可选，需先爬取空气质量数据
--   python backend/scripts/seed_derived_data.py
