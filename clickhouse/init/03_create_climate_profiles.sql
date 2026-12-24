CREATE TABLE IF NOT EXISTS weather_analytics.DIM_CLIMATE_PROFILES
(
    station_id UInt32,
    winter_temp_c Float32,
    summer_temp_c Float32,
    daily_temp_amplitude_c Float32
)
ENGINE = MergeTree
ORDER BY station_id;