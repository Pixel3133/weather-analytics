CREATE TABLE IF NOT EXISTS weather_analytics.WEATHER_ANOMALIES_AGG
(
    hour DateTime('UTC'),
    station_id UInt32,
    weather_type_id UInt8,

    anomalies_count_state AggregateFunction(countIf, UInt8),
    measurements_count_state AggregateFunction(count),

    max_temperature_deviation_state AggregateFunction(max, Float32),
    max_pressure_deviation_state AggregateFunction(max, Float32),
    max_wind_deviation_state AggregateFunction(max, Float32)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMM(hour)
ORDER BY (station_id, hour, weather_type_id);


CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics.MV_WEATHER_ANOMALIES
TO weather_analytics.WEATHER_ANOMALIES_AGG
AS
WITH
    addHours(w.timestamp, transform(w.station_id, [1, 2, 3], [10, 9, 3], 0)) AS local_ts,
    transform(w.station_id, [1, 2, 3], [2.0, 2.5, 1.5], 0.0) AS wind_range,
    s.wind_base_ms + wind_range / 2
        * cos(2 * pi() * (toDayOfYear(local_ts) - 15) / 365.25) AS wind_reference
SELECT
    toStartOfHour(w.timestamp) AS hour,
    w.station_id AS station_id,
    w.weather_type_id AS weather_type_id,

    countIfState(toUInt8(w.is_anomaly)) AS anomalies_count_state,
    countState() AS measurements_count_state,

    maxState(
        toFloat32(abs(w.temperature_c - (
            (c.winter_temp_c + c.summer_temp_c) / 2
            - ((c.summer_temp_c - c.winter_temp_c) / 2)
              * cos(2 * pi() * (toDayOfYear(local_ts) - 15) / 365.25)
            + (c.daily_temp_amplitude_c / 2)
              * sin(2 * pi() * (
                  (toHour(local_ts) + toMinute(local_ts) / 60.0) - 9
              ) / 24)
        )))
    ) AS max_temperature_deviation_state,

    maxState(
        toFloat32(abs(w.pressure_hpa - s.pressure_base_hpa))
    ) AS max_pressure_deviation_state,

    maxState(
        toFloat32(abs(w.wind_speed_ms - wind_reference))
    ) AS max_wind_deviation_state

FROM weather_analytics.Weather_Measurements AS w

INNER JOIN weather_analytics.DIM_CLIMATE_PROFILES AS c
    ON w.station_id = c.station_id

INNER JOIN weather_analytics.DIM_STATIONS AS s
    ON w.station_id = s.station_id

GROUP BY
    hour,
    w.station_id,
    w.weather_type_id;