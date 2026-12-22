
-- Создание базы данных
CREATE DATABASE IF NOT EXISTS weather_analytics;

-- 1. Справочник метеостанций
CREATE TABLE IF NOT EXISTS weather_analytics.DIM_STATIONS
(
    station_id UInt32,
    name String,
    city String,

    latitude Float64,
    longitude Float64,
    altitude Float32,

    mean_annual_temp_c Float32,
    annual_temp_amplitude_c Float32,
    daily_temp_amplitude_c Float32,

    humidity_base_pct Float32,
    pressure_base_hpa Float32,
    wind_base_ms Float32
)
ENGINE = MergeTree
ORDER BY station_id;


-- 2. Справочник типов погоды
CREATE TABLE IF NOT EXISTS weather_analytics.DIM_WEATHER_TYPES
(
    weather_type_id UInt8,
    weather_type String
)
ENGINE = MergeTree
ORDER BY weather_type_id;


-- 3. Таблица фактов: погодные измерения
CREATE TABLE IF NOT EXISTS weather_analytics.Weather_Measurements
(
    measurement_id UInt64,
    timestamp DateTime64(3, 'UTC'),

    station_id UInt32,
    weather_type_id UInt8,

    temperature_c Float32,
    humidity_pct Float32,
    pressure_hpa Float32,

    wind_speed_ms Float32,
    wind_direction_deg Float32,

    is_anomaly Bool,

    uv_index Float32,
    visibility_km Float32,
    dew_point_c Float32
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(timestamp)
ORDER BY (station_id, timestamp);
