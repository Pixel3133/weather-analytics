from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

try:
    result = client.query("""
        SELECT
            count() - uniqExact(measurement_id) AS duplicate_ids
        FROM Weather_Measurements
    """)

    print("Дубликаты ID:", result.result_rows[0][0])

    result = client.query("""
        SELECT count()
        FROM (
            SELECT station_id, timestamp
            FROM Weather_Measurements
            GROUP BY station_id, timestamp
            HAVING count() > 1
        )
    """)

    print("Повторяющиеся пары станция-время:", result.result_rows[0][0])

finally:
    client.close()