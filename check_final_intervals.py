from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
SELECT
    station_id,
    count() AS measurements,
    countDistinct(timestamp) AS unique_timestamps,
    min(timestamp) AS first_timestamp,
    max(timestamp) AS last_timestamp,
    countIf(gap_seconds NOT IN (0, 300)) AS incorrect_intervals
FROM
(
    SELECT
        station_id,
        timestamp,
        dateDiff(
            'second',
            lagInFrame(
                timestamp,
                1,
                timestamp
            ) OVER (
                PARTITION BY station_id
                ORDER BY timestamp
                ROWS BETWEEN UNBOUNDED PRECEDING
                AND CURRENT ROW
            ),
            timestamp
        ) AS gap_seconds
    FROM Weather_Measurements
    WHERE measurement_id >= 158149
)
GROUP BY station_id
ORDER BY station_id
"""

try:
    for row in client.query(query).result_rows:
        print(row)

finally:
    client.close()