from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

try:
    result = client.query("""
        SELECT
            count(),
            max(measurement_id)
        FROM Weather_Measurements
    """)

    print(result.result_rows[0])

finally:
    client.close()