from generator.database.client import get_clickhouse_client

client = get_clickhouse_client()

query = """
SELECT
    station_id,
    count() AS measurements,
    arraySort(groupArray(timestamp)) AS timestamps
FROM Weather_Measurements
WHERE measurement_id >= 158119
GROUP BY station_id
ORDER BY station_id
"""

try:
    rows = client.query(query).result_rows

    for station_id, measurements, timestamps in rows:
        gaps = [
            (timestamps[i] - timestamps[i - 1]).total_seconds()
            for i in range(1, len(timestamps))
        ]

        print(f"\nСтанция: {station_id}")
        print(f"Количество записей: {measurements}")
        print(f"Первая отметка: {timestamps[0]}")
        print(f"Последняя отметка: {timestamps[-1]}")
        print(f"Количество интервалов: {len(gaps)}")
        print(f"Интервалы в секундах: {sorted(set(gaps))}")
        print(f"Все интервалы по 300 секунд: {all(gap == 300 for gap in gaps)}")

finally:
    client.close()