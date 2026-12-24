CREATE TABLE IF NOT EXISTS weather_analytics.UV_ANALYTICS_AGG
(
    hour DateTime('UTC'),
    station_id UInt32,

    avg_uv_state AggregateFunction(avg, Float32),
    max_uv_state AggregateFunction(max, Float32),

    measurements_count_state AggregateFunction(count),
    high_uv_count_state AggregateFunction(countIf, UInt8)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (station_id, hour);


CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics.MV_UV_ANALYTICS
TO weather_analytics.UV_ANALYTICS_AGG
AS
SELECT
    toStartOfHour(timestamp) AS hour,
    station_id,

    avgState(uv_index) AS avg_uv_state,
    maxState(uv_index) AS max_uv_state,

    countState() AS measurements_count_state,
    countIfState(toUInt8(uv_index >= 6.0)) AS high_uv_count_state

FROM weather_analytics.Weather_Measurements
GROUP BY
    hour,
    station_id;