from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
SELECT
    station_id,
    max(timestamp) AS last_timestamp,
    count() AS total_measurements
FROM Weather_Measurements
GROUP BY station_id
ORDER BY station_id
"""

for row in client.query(query).result_rows:
    print(row)

client.close()