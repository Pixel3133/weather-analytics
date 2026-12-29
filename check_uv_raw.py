
from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

queries = {
    "Типы полей": """
        SELECT
            toTypeName(timestamp),
            toTypeName(uv_index),
            min(timestamp),
            max(timestamp)
        FROM Weather_Measurements
    """,

    "Статистика UV по станциям": """
        SELECT
            station_id,
            count() AS records,
            countIf(isNull(uv_index)) AS null_uv,
            min(uv_index) AS min_uv,
            max(uv_index) AS max_uv,
            round(avg(uv_index), 3) AS avg_uv
        FROM Weather_Measurements
        GROUP BY station_id
        ORDER BY station_id
    """,

    "UV по часам суток": """
        SELECT
            station_id,
            toHour(timestamp) AS hour_utc,
            count() AS records,
            round(avg(uv_index), 3) AS avg_uv,
            min(uv_index) AS min_uv,
            max(uv_index) AS max_uv
        FROM Weather_Measurements
        GROUP BY station_id, hour_utc
        ORDER BY station_id, hour_utc
    """
}

for name, query in queries.items():
    print(f"\\n{'=' * 60}")
    print(name)
    print("=" * 60)

    result = client.query(query)

    for row in result.result_rows:
        print(row)
