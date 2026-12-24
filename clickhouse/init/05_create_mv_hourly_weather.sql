CREATE TABLE IF NOT EXISTS weather_analytics.HOURLY_WEATHER_AGG
(
    hour DateTime('UTC'),
    station_id UInt32,

    avg_temperature_state AggregateFunction(avg, Float32),
    min_temperature_state AggregateFunction(min, Float32),
    max_temperature_state AggregateFunction(max, Float32),

    avg_humidity_state AggregateFunction(avg, Float32),
    avg_pressure_state AggregateFunction(avg, Float32),

    measurements_count_state AggregateFunction(count)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (station_id, hour);


CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics.MV_HOURLY_WEATHER
TO weather_analytics.HOURLY_WEATHER_AGG
AS
SELECT
    toStartOfHour(timestamp) AS hour,
    station_id,

    avgState(temperature_c) AS avg_temperature_state,
    minState(temperature_c) AS min_temperature_state,
    maxState(temperature_c) AS max_temperature_state,

    avgState(humidity_pct) AS avg_humidity_state,
    avgState(pressure_hpa) AS avg_pressure_state,

    countState() AS measurements_count_state

FROM weather_analytics.Weather_Measurements
GROUP BY
    hour,
    station_id;