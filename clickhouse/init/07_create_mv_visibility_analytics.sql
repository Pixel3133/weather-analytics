CREATE TABLE IF NOT EXISTS weather_analytics.VISIBILITY_ANALYTICS_AGG
(
    hour DateTime('UTC'),
    station_id UInt32,
    weather_type_id UInt8,

    avg_visibility_state AggregateFunction(avg, Float32),
    min_visibility_state AggregateFunction(min, Float32),

    measurements_count_state AggregateFunction(count),
    poor_visibility_count_state AggregateFunction(countIf, UInt8)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (station_id, hour, weather_type_id);


CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics.MV_VISIBILITY_ANALYTICS
TO weather_analytics.VISIBILITY_ANALYTICS_AGG
AS
SELECT
    toStartOfHour(timestamp) AS hour,
    station_id,
    weather_type_id,

    avgState(visibility_km) AS avg_visibility_state,
    minState(visibility_km) AS min_visibility_state,

    countState() AS measurements_count_state,
    countIfState(toUInt8(visibility_km < 1.0)) AS poor_visibility_count_state

FROM weather_analytics.Weather_Measurements
GROUP BY
    hour,
    station_id,
    weather_type_id;