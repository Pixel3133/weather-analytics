from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

print("\n=== UV ПО ЧАСАМ СУТОК ИЗ АГРЕГАТА ===")

query = """
SELECT
    station_id,
    toHour(hour) AS hour_utc,
    count() AS aggregate_rows,
    countMerge(measurements_count_state) AS measurements,
    round(avgMerge(avg_uv_state), 3) AS avg_uv,
    round(maxMerge(max_uv_state), 3) AS max_uv,
    countIfMerge(high_uv_count_state) AS high_uv_count
FROM UV_ANALYTICS_AGG
GROUP BY station_id, hour_utc
ORDER BY station_id, hour_utc
"""

result = client.query(query)

for row in result.result_rows:
    print(row)


print("\n=== ПОЧАСОВЫЕ ДАННЫЕ ЗА ПОСЛЕДНИЕ 10 ЧАСОВ ===")

query = """
SELECT
    station_id,
    hour,
    countMerge(measurements_count_state) AS measurements,
    round(avgMerge(avg_uv_state), 3) AS avg_uv,
    round(maxMerge(max_uv_state), 3) AS max_uv
FROM UV_ANALYTICS_AGG
GROUP BY station_id, hour
ORDER BY hour DESC, station_id
LIMIT 30
"""

result = client.query(query)

for row in result.result_rows:
    print(row)