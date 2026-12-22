
from datetime import datetime, timezone

from generator.database.client import get_clickhouse_client
from generator.database.loader import insert_measurements
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS


def main():
    client = get_clickhouse_client()

    try:
        # Проверяем, что таблица фактов пока пустая.
        existing_count = client.query(
            "SELECT count() FROM Weather_Measurements"
        ).result_rows[0][0]

        if existing_count != 0:
            raise RuntimeError(
                "Таблица уже содержит данные. "
                "Тестовую загрузку повторно выполнять нельзя."
            )

        # Генерируем 24 часа измерений для трёх станций.
        measurements = generate_batch(
            stations=STATIONS,
            start=datetime(2026, 12, 22, tzinfo=timezone.utc),
            periods=24,
            seed=42,
        )

        print(f"Сгенерировано измерений: {len(measurements)}")

        # Загружаем пакет в ClickHouse.
        inserted_count = insert_measurements(
            client=client,
            measurements=measurements,
        )

        print(f"Отправлено в ClickHouse: {inserted_count}")

        # Проверяем общее количество записей.
        total_count = client.query(
            "SELECT count() FROM Weather_Measurements"
        ).result_rows[0][0]

        print(f"Всего записей в таблице: {total_count}")

        # Проверяем распределение по метеостанциям.
        station_counts = client.query(
            """
            SELECT station_id, count()
            FROM Weather_Measurements
            GROUP BY station_id
            ORDER BY station_id
            """
        ).result_rows

        print("Распределение по станциям:")

        for station_id, count in station_counts:
            print(f"Станция {station_id}: {count} измерений")

        # Проверяем уникальность пары станция + время.
        unique_count = client.query(
            """
            SELECT count()
            FROM (
                SELECT station_id, timestamp
                FROM Weather_Measurements
                GROUP BY station_id, timestamp
            )
            """
        ).result_rows[0][0]

        print(f"Уникальных пар станция/время: {unique_count}")

        if total_count != 72 or unique_count != 72:
            raise RuntimeError("Проверка загруженных данных не пройдена.")

        print("Интеграционный тест успешно пройден!")

    finally:
        client.close()


if __name__ == "__main__":
    main()
