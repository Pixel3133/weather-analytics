from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

try:
    result = client.query("""
        SELECT
            count(),
            min(measurement_id),
            max(measurement_id),
            min(timestamp),
            max(timestamp)
        FROM Weather_Measurements
    """)

    print("ОБЩАЯ СТАТИСТИКА")
    print(result.result_rows[0])

    print("\nКОЛИЧЕСТВО ЗАПИСЕЙ ПО СТАНЦИЯМ")

    result = client.query("""
        SELECT
            station_id,
            count(),
            min(timestamp),
            max(timestamp),
            countDistinct(timestamp)
        FROM Weather_Measurements
        GROUP BY station_id
        ORDER BY station_id
    """)

    for row in result.result_rows:
        print(row)

finally:
    client.close()