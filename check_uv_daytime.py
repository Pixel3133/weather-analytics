
from generator.database.client import get_clickhouse_client


client = get_clickhouse_client()

query = """
SELECT
    toHour(hour) AS hour_of_day,
    station_id,
    round(avgMerge(avg_uv_state), 3) AS avg_uv,
    round(maxMerge(max_uv_state), 3) AS max_uv,
    countMerge(measurements_count_state) AS measurements
FROM UV_ANALYTICS_AGG
WHERE toHour(hour) BETWEEN 11 AND 17
GROUP BY
    hour_of_day,
    station_id
ORDER BY
    hour_of_day,
    station_id
"""

try:
    for row in client.query(query).result_rows:
        print(row)
finally:
    client.close()
