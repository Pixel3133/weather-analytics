from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

views = [
    "MV_UV_ANALYTICS",
    "MV_VISIBILITY_ANALYTICS",
    "MV_DEW_POINT_ANALYTICS",
    "MV_WEATHER_ANOMALIES",
]

try:
    for view in views:
        print(f"\n{'=' * 70}")
        print(f"ОПРЕДЕЛЕНИЕ: {view}")
        print("=" * 70)

        result = client.query(f"SHOW CREATE TABLE {view}")
        print(result.result_rows[0][0])

finally:
    client.close()