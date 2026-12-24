CREATE TABLE IF NOT EXISTS weather_analytics.DEW_POINT_ANALYTICS_AGG
(
    hour DateTime('UTC'),
    station_id UInt32,

    avg_dew_point_state AggregateFunction(avg, Float32),
    avg_temp_dew_point_diff_state AggregateFunction(avg, Float32),

    measurements_count_state AggregateFunction(count),
    near_dew_point_count_state AggregateFunction(countIf, UInt8)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (station_id, hour);


CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics.MV_DEW_POINT_ANALYTICS
TO weather_analytics.DEW_POINT_ANALYTICS_AGG
AS
SELECT
    toStartOfHour(timestamp) AS hour,
    station_id,

    avgState(dew_point_c) AS avg_dew_point_state,
    avgState(toFloat32(temperature_c - dew_point_c))
        AS avg_temp_dew_point_diff_state,

    countState() AS measurements_count_state,
    countIfState(
        toUInt8((temperature_c - dew_point_c) <= 2.0)
    ) AS near_dew_point_count_state

FROM weather_analytics.Weather_Measurements
GROUP BY
    hour,
    station_id;