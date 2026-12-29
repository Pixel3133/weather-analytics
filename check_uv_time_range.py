
from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
SELECT
    station_id,
    count() AS rows_count,
    min(hour) AS first_hour,
    max(hour) AS last_hour,
    countDistinct(hour) AS unique_hours
FROM UV_ANALYTICS_AGG
GROUP BY station_id
ORDER BY station_id
"""

try:
    for row in client.query(query).result_rows:
        print(row)
finally:
    client.close()
