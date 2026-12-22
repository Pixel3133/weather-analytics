
from datetime import datetime, timezone

from generator.database.client import get_clickhouse_client
from generator.database.loader import get_next_measurement_id
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS


def main():
    client = get_clickhouse_client()

    try:
        next_id = get_next_measurement_id(client)

        measurements = generate_batch(
            stations=STATIONS,
            start=datetime(2026, 12, 23, tzinfo=timezone.utc),
            periods=24,
            seed=42,
            measurement_id_start=next_id,
        )

        print(f"Начальный ID: {next_id}")
        print(f"Количество измерений: {len(measurements)}")
        print(f"Первый ID: {measurements[0].measurement_id}")
        print(f"Последний ID: {measurements[-1].measurement_id}")

        if measurements[0].measurement_id != next_id:
            raise RuntimeError("Начальный ID не совпадает")

        if len({
            item.measurement_id for item in measurements
        }) != len(measurements):
            raise RuntimeError("Обнаружены повторяющиеся ID")

        print("Проверка успешно пройдена!")

    finally:
        client.close()


if __name__ == "__main__":
    main()
