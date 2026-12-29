from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
WITH
raw AS
(
    SELECT
    toStartOfHour(w.timestamp) AS hour,
    w.station_id AS station_id,
    w.weather_type_id AS weather_type_id,
        countIf(w.is_anomaly) AS raw_anomalies,
        count() AS raw_count,

        max(abs(
            w.temperature_c -
            (
                ((c.winter_temp_c + c.summer_temp_c) / 2)
                -
                (((c.summer_temp_c - c.winter_temp_c) / 2)
                * cos((2 * pi() * (toDayOfYear(w.timestamp) - 15)) / 365.25))
                +
                ((c.daily_temp_amplitude_c / 2)
                * sin((2 * pi() *
                ((toHour(w.timestamp) + toMinute(w.timestamp) / 60.) - 9)) / 24))
            )
        )) AS raw_temp_deviation,

        max(abs(w.pressure_hpa - s.pressure_base_hpa))
            AS raw_pressure_deviation,

        max(abs(w.wind_speed_ms - s.wind_base_ms))
            AS raw_wind_deviation

    FROM Weather_Measurements AS w
    INNER JOIN DIM_CLIMATE_PROFILES AS c
        ON w.station_id = c.station_id
    INNER JOIN DIM_STATIONS AS s
        ON w.station_id = s.station_id
    GROUP BY hour, w.station_id, w.weather_type_id
),
agg AS
(
    SELECT
    hour AS hour,
    station_id AS station_id,
    weather_type_id AS weather_type_id,
        countIfMerge(anomalies_count_state) AS agg_anomalies,
        countMerge(measurements_count_state) AS agg_count,
        maxMerge(max_temperature_deviation_state) AS agg_temp_deviation,
        maxMerge(max_pressure_deviation_state) AS agg_pressure_deviation,
        maxMerge(max_wind_deviation_state) AS agg_wind_deviation
    FROM WEATHER_ANOMALIES_AGG
    GROUP BY hour, station_id, weather_type_id
)
SELECT
    count() AS compared_groups,
    countIf(r.raw_anomalies != a.agg_anomalies) AS anomaly_count_errors,
    countIf(r.raw_count != a.agg_count) AS measurement_count_errors,
    countIf(abs(r.raw_temp_deviation - a.agg_temp_deviation) > 0.01)
        AS temperature_deviation_errors,
    countIf(abs(r.raw_pressure_deviation - a.agg_pressure_deviation) > 0.01)
        AS pressure_deviation_errors,
    countIf(abs(r.raw_wind_deviation - a.agg_wind_deviation) > 0.01)
        AS wind_deviation_errors
FROM raw AS r
INNER JOIN agg AS a
    ON r.hour = a.hour
    AND r.station_id = a.station_id
    AND r.weather_type_id = a.weather_type_id
"""

try:
    print("Сравнение WEATHER_ANOMALIES_AGG:")
    result = client.query(query)
    print(result.column_names)
    print(result.result_rows)
finally:
    client.close()