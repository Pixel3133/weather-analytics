
import time
from statistics import mean

from generator.database.client import get_clickhouse_client


client = get_clickhouse_client()

queries = {
    "Temperature RAW": """
        SELECT
            station_id,
            toStartOfHour(timestamp) AS hour,
            avg(temperature_c) AS avg_temperature,
            min(temperature_c) AS min_temperature,
            max(temperature_c) AS max_temperature
        FROM Weather_Measurements
        GROUP BY station_id, hour
    """,

    "Temperature AGG": """
        SELECT
            station_id,
            hour,
            avgMerge(avg_temperature_state) AS avg_temperature,
            minMerge(min_temperature_state) AS min_temperature,
            maxMerge(max_temperature_state) AS max_temperature
        FROM HOURLY_WEATHER_AGG
        GROUP BY station_id, hour
    """,

    "UV RAW": """
        SELECT
            station_id,
            toStartOfHour(timestamp) AS hour,
            avg(uv_index) AS avg_uv,
            max(uv_index) AS max_uv,
            countIf(uv_index >= 6) AS high_uv_count
        FROM Weather_Measurements
        GROUP BY station_id, hour
    """,

    "UV AGG": """
        SELECT
            station_id,
            hour,
            avgMerge(avg_uv_state) AS avg_uv,
            maxMerge(max_uv_state) AS max_uv,
            countIfMerge(high_uv_count_state) AS high_uv_count
        FROM UV_ANALYTICS_AGG
        GROUP BY station_id, hour
    """,

    "Visibility RAW": """
        SELECT
            station_id,
            weather_type_id,
            toStartOfHour(timestamp) AS hour,
            avg(visibility_km) AS avg_visibility,
            min(visibility_km) AS min_visibility,
            countIf(visibility_km < 1) AS poor_visibility_count
        FROM Weather_Measurements
        GROUP BY station_id, weather_type_id, hour
    """,

    "Visibility AGG": """
        SELECT
            station_id,
            weather_type_id,
            hour,
            avgMerge(avg_visibility_state) AS avg_visibility,
            minMerge(min_visibility_state) AS min_visibility,
            countIfMerge(poor_visibility_count_state) AS poor_visibility_count
        FROM VISIBILITY_ANALYTICS_AGG
        GROUP BY station_id, weather_type_id, hour
    """,

    "Dew Point RAW": """
        SELECT
            station_id,
            toStartOfHour(timestamp) AS hour,
            avg(dew_point_c) AS avg_dew_point,
            avg(temperature_c - dew_point_c) AS avg_difference,
            countIf(temperature_c - dew_point_c <= 2) AS near_dew_point_count
        FROM Weather_Measurements
        GROUP BY station_id, hour
    """,

    "Dew Point AGG": """
        SELECT
            station_id,
            hour,
            avgMerge(avg_dew_point_state) AS avg_dew_point,
            avgMerge(avg_temp_dew_point_diff_state) AS avg_difference,
            countIfMerge(near_dew_point_count_state) AS near_dew_point_count
        FROM DEW_POINT_ANALYTICS_AGG
        GROUP BY station_id, hour
    """    ,

    "Anomalies RAW": """
        SELECT
            toStartOfHour(w.timestamp) AS hour,
            w.station_id,
            w.weather_type_id,
            countIf(w.is_anomaly) AS anomalies_count,
            count() AS measurements_count,
            max(abs(w.pressure_hpa - s.pressure_base_hpa))
                AS max_pressure_deviation,
            max(abs(w.wind_speed_ms - s.wind_base_ms))
                AS max_wind_deviation
        FROM Weather_Measurements AS w
        INNER JOIN DIM_STATIONS AS s
            ON w.station_id = s.station_id
        GROUP BY hour, w.station_id, w.weather_type_id
    """,

    "Anomalies AGG": """
        SELECT
            hour,
            station_id,
            weather_type_id,
            countIfMerge(anomalies_count_state) AS anomalies_count,
            countMerge(measurements_count_state) AS measurements_count,
            maxMerge(max_pressure_deviation_state)
                AS max_pressure_deviation,
            maxMerge(max_wind_deviation_state)
                AS max_wind_deviation
        FROM WEATHER_ANOMALIES_AGG
        GROUP BY hour, station_id, weather_type_id
    """
}

ITERATIONS = 5

try:
    print("ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ CLICKHOUSE")
    print("=" * 65)

    print("Количество записей:")
    print(client.query(
        "SELECT count() FROM Weather_Measurements"
    ).result_rows[0][0])

    print(f"Количество повторений: {ITERATIONS}")

    for name, query in queries.items():
        timings = []

        # Первый запуск прогревает запрос и кэш
        client.query(query)

        for _ in range(ITERATIONS):
            start = time.perf_counter()
            client.query(query)
            elapsed = time.perf_counter() - start
            timings.append(elapsed)

        print(f"\n{name}")
        print(f"Среднее время: {mean(timings):.6f} сек.")
        print(f"Минимальное время: {min(timings):.6f} сек.")
        print(f"Максимальное время: {max(timings):.6f} сек.")

finally:
    client.close()
