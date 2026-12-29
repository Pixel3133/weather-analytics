from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
SELECT
    station_id,
    count() AS measurements,
    min(timestamp) AS first_timestamp,
    max(timestamp) AS last_timestamp,
    countDistinct(timestamp) AS unique_timestamps
FROM Weather_Measurements
WHERE
    timestamp > toDateTime('2026-12-22 23:00:00', 'UTC')
    AND timestamp < toDateTime('2026-12-28 05:00:00', 'UTC')
GROUP BY station_id
ORDER BY station_id
"""

try:
    print("ИСХОДНЫЕ ДАННЫЕ ВНУТРИ ОБНАРУЖЕННОГО РАЗРЫВА")

    for row in client.query(query).result_rows:
        print(row)

finally:
    client.close()