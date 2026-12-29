from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

queries = {
    "UV_ANALYTICS_AGG": """
        WITH
        raw AS
        (
            SELECT
                toStartOfHour(timestamp) AS hour,
                station_id,
                avg(uv_index) AS raw_avg,
                max(uv_index) AS raw_max,
                count() AS raw_count,
                countIf(uv_index >= 6) AS raw_high_count
            FROM Weather_Measurements
            GROUP BY hour, station_id
        ),
        agg AS
        (
            SELECT
                hour,
                station_id,
                avgMerge(avg_uv_state) AS agg_avg,
                maxMerge(max_uv_state) AS agg_max,
                countMerge(measurements_count_state) AS agg_count,
                countIfMerge(high_uv_count_state) AS agg_high_count
            FROM UV_ANALYTICS_AGG
            GROUP BY hour, station_id
        )
        SELECT
            count() AS compared_groups,
            countIf(abs(raw_avg - agg_avg) > 0.01) AS avg_errors,
            countIf(abs(raw_max - agg_max) > 0.01) AS max_errors,
            countIf(raw_count != agg_count) AS count_errors,
            countIf(raw_high_count != agg_high_count) AS high_uv_errors
        FROM raw
        INNER JOIN agg USING (hour, station_id)
    """,

    "VISIBILITY_ANALYTICS_AGG": """
        WITH
        raw AS
        (
            SELECT
                toStartOfHour(timestamp) AS hour,
                station_id,
                weather_type_id,
                avg(visibility_km) AS raw_avg,
                min(visibility_km) AS raw_min,
                count() AS raw_count,
                countIf(visibility_km < 1) AS raw_poor_count
            FROM Weather_Measurements
            GROUP BY hour, station_id, weather_type_id
        ),
        agg AS
        (
            SELECT
                hour,
                station_id,
                weather_type_id,
                avgMerge(avg_visibility_state) AS agg_avg,
                minMerge(min_visibility_state) AS agg_min,
                countMerge(measurements_count_state) AS agg_count,
                countIfMerge(poor_visibility_count_state) AS agg_poor_count
            FROM VISIBILITY_ANALYTICS_AGG
            GROUP BY hour, station_id, weather_type_id
        )
        SELECT
            count() AS compared_groups,
            countIf(abs(raw_avg - agg_avg) > 0.01) AS avg_errors,
            countIf(raw_min != agg_min) AS min_errors,
            countIf(raw_count != agg_count) AS count_errors,
            countIf(raw_poor_count != agg_poor_count) AS poor_visibility_errors
        FROM raw
        INNER JOIN agg USING (hour, station_id, weather_type_id)
    """,

    "DEW_POINT_ANALYTICS_AGG": """
        WITH
        raw AS
        (
            SELECT
                toStartOfHour(timestamp) AS hour,
                station_id,
                avg(dew_point_c) AS raw_avg_dew,
                avg(temperature_c - dew_point_c) AS raw_avg_diff,
                count() AS raw_count,
                countIf(temperature_c - dew_point_c <= 2) AS raw_near_count
            FROM Weather_Measurements
            GROUP BY hour, station_id
        ),
        agg AS
        (
            SELECT
                hour,
                station_id,
                avgMerge(avg_dew_point_state) AS agg_avg_dew,
                avgMerge(avg_temp_dew_point_diff_state) AS agg_avg_diff,
                countMerge(measurements_count_state) AS agg_count,
                countIfMerge(near_dew_point_count_state) AS agg_near_count
            FROM DEW_POINT_ANALYTICS_AGG
            GROUP BY hour, station_id
        )
        SELECT
            count() AS compared_groups,
            countIf(abs(raw_avg_dew - agg_avg_dew) > 0.01) AS dew_point_errors,
            countIf(abs(raw_avg_diff - agg_avg_diff) > 0.01) AS difference_errors,
            countIf(raw_count != agg_count) AS count_errors,
            countIf(raw_near_count != agg_near_count) AS near_dew_point_errors
        FROM raw
        INNER JOIN agg USING (hour, station_id)
    """
}

try:
    for name, query in queries.items():
        print(f"\n{'=' * 65}")
        print(f"ПРОВЕРКА: {name}")
        print("=" * 65)

        result = client.query(query)
        print(result.column_names)
        print(result.result_rows)

finally:
    client.close()