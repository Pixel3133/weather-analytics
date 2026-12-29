
from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
WITH
raw AS
(
    SELECT
        toStartOfHour(timestamp) AS hour,
        station_id,
        avg(temperature_c) AS raw_avg_temp,
        min(temperature_c) AS raw_min_temp,
        max(temperature_c) AS raw_max_temp,
        avg(humidity_pct) AS raw_avg_humidity,
        avg(pressure_hpa) AS raw_avg_pressure,
        count() AS raw_count
    FROM Weather_Measurements
    GROUP BY hour, station_id
),
agg AS
(
    SELECT
        hour,
        station_id,
        avgMerge(avg_temperature_state) AS agg_avg_temp,
        minMerge(min_temperature_state) AS agg_min_temp,
        maxMerge(max_temperature_state) AS agg_max_temp,
        avgMerge(avg_humidity_state) AS agg_avg_humidity,
        avgMerge(avg_pressure_state) AS agg_avg_pressure,
        countMerge(measurements_count_state) AS agg_count
    FROM HOURLY_WEATHER_AGG
    GROUP BY hour, station_id
)
SELECT
    count() AS compared_groups,
    countIf(abs(raw_avg_temp - agg_avg_temp) > 0.01) AS avg_temp_errors,
    countIf(raw_min_temp != agg_min_temp) AS min_temp_errors,
    countIf(raw_max_temp != agg_max_temp) AS max_temp_errors,
    countIf(abs(raw_avg_humidity - agg_avg_humidity) > 0.01) AS humidity_errors,
    countIf(abs(raw_avg_pressure - agg_avg_pressure) > 0.01) AS pressure_errors,
    countIf(raw_count != agg_count) AS count_errors
FROM raw
INNER JOIN agg
    ON raw.hour = agg.hour
    AND raw.station_id = agg.station_id
"""

try:
    print("Сравнение HOURLY_WEATHER_AGG:")
    result = client.query(query)
    print(result.column_names)
    print(result.result_rows)
finally:
    client.close()
