
from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

aggregate_query = """
SELECT
    hour,
    station_id,
    finalizeAggregation(avg_uv_state) AS avg_uv,
    finalizeAggregation(max_uv_state) AS max_uv,
    finalizeAggregation(measurements_count_state) AS measurements,
    finalizeAggregation(high_uv_count_state) AS high_uv_count
FROM UV_ANALYTICS_AGG
WHERE hour = '2028-12-30 08:00:00'
ORDER BY station_id
"""

raw_query = """
SELECT
    toStartOfHour(timestamp) AS hour,
    station_id,
    count() AS measurements,
    round(avg(uv_index), 3) AS avg_uv,
    round(max(uv_index), 3) AS max_uv
FROM Weather_Measurements
WHERE timestamp >= '2028-12-30 08:00:00'
  AND timestamp < '2028-12-30 09:00:00'
GROUP BY
    hour,
    station_id
ORDER BY station_id
"""

try:
    print("=== ОТДЕЛЬНЫЕ СОСТОЯНИЯ UV-АГРЕГАТА ===")
    for row in client.query(aggregate_query).result_rows:
        print(row)

    print("\n=== ИСХОДНЫЕ ИЗМЕРЕНИЯ ===")
    for row in client.query(raw_query).result_rows:
        print(row)

finally:
    client.close()
