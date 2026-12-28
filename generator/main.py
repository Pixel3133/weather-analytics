
import argparse
from datetime import timedelta

from generator.database.client import get_clickhouse_client
from generator.database.loader import (
    get_next_measurement_id,
    get_next_timestamp,
    insert_measurements,
)
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS


def main():
    parser = argparse.ArgumentParser(
        description="Генератор погодных данных"
    )

    parser.add_argument(
        "--total-records",
        type=int,
        default=None,
        help="Общее количество измерений",
    )

    parser.add_argument(
        "--periods",
        type=int,
        default=None,
        help="Количество измерений на одну станцию",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Начальное значение генератора случайных чисел",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Количество временных периодов на станцию в одном пакете",
    )

    args = parser.parse_args()

    station_count = len(STATIONS)

    if args.total_records is not None and args.periods is not None:
        parser.error(
            "Укажите только один параметр: --total-records или --periods"
        )

    if args.total_records is not None:
        if args.total_records <= 0:
            parser.error("--total-records должен быть больше нуля")

        if args.total_records % station_count != 0:
            parser.error(
                f"Количество записей должно делиться на {station_count} станций"
            )

        periods = args.total_records // station_count

    elif args.periods is not None:
        if args.periods <= 0:
            parser.error("--periods должен быть больше нуля")

        periods = args.periods

    else:
        periods = 24

    if args.batch_size <= 0:
        parser.error("--batch-size должен быть больше нуля")

    total_measurements = station_count * periods

    interval = timedelta(minutes=5)

    client = get_clickhouse_client()

    try:
        next_id = get_next_measurement_id(client)
        start = get_next_timestamp(client, interval)

        inserted_total = 0
        batch_number = 0

        print(f"Количество станций: {station_count}")
        print(f"Измерений на станцию: {periods}")
        print(f"Всего запланировано: {total_measurements}")
        print(f"Размер пакета: {args.batch_size} периодов")
        print(f"Начальная временная отметка: {start}")

        while inserted_total < total_measurements:
            current_periods = min(
                args.batch_size,
                periods - batch_number * args.batch_size,
            )

            measurements = generate_batch(
                stations=STATIONS,
                start=start + interval * (
                    batch_number * args.batch_size
                ),
                periods=current_periods,
                interval=interval,
                seed=args.seed + batch_number,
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
