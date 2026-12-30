from generator.config import parse_config
from generator.database.client import get_clickhouse_client
from generator.database.loader import (
    get_next_measurement_id,
    get_next_timestamp,
    insert_measurements,
)
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS


def main():
    station_count = len(STATIONS)
    config = parse_config(station_count)
    periods = config.periods
    total_measurements = station_count * periods
    interval = config.interval

    client = get_clickhouse_client()

    try:
        next_id = get_next_measurement_id(client)
        start = get_next_timestamp(client, interval)

        inserted_total = 0
        batch_number = 0

        print(f"Количество станций: {station_count}")
        print(f"Измерений на станцию: {periods}")
        print(f"Всего запланировано: {total_measurements}")
        print(f"Размер пакета: {config.batch_size} периодов")
        print(f"Начальная временная отметка: {start}")

        while inserted_total < total_measurements:
            current_periods = min(
                config.batch_size,
                periods - batch_number * config.batch_size,
            )

            measurements = generate_batch(
                stations=STATIONS,
                start=start + interval * (
                    batch_number * config.batch_size
                ),
                periods=current_periods,
                interval=interval,
                seed=config.seed + batch_number,
                measurement_id_start=next_id + inserted_total,
            )

            inserted = insert_measurements(client, measurements)

            inserted_total += inserted
            batch_number += 1

            print(
                f"Пакет {batch_number}: "
                f"загружено {inserted}, "
                f"всего {inserted_total}/{total_measurements}"
            )

        print("Генерация завершена")
        print(f"Всего загружено: {inserted_total}")
        print(f"Первый ID: {next_id}")
        print(f"Последний ID: {next_id + inserted_total - 1}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
