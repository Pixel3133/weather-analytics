
import json
import struct
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone

from clickhouse_connect.driver import Client

from generator.config import measurement_interval
from generator.models.weather import WeatherMeasurement


MEASUREMENT_COLUMNS = [
    "measurement_id",
    "timestamp",
    "station_id",
    "weather_type_id",
    "temperature_c",
    "humidity_pct",
    "pressure_hpa",
    "wind_speed_ms",
    "wind_direction_deg",
    "is_anomaly",
    "uv_index",
    "visibility_km",
    "dew_point_c",
]

EMPTY_START = datetime(2026, 12, 22, tzinfo=timezone.utc)


def next_position(client: Client, stations: set[int], interval: timedelta) -> tuple[int, datetime]:
    """Один снимок прогресса. Не перескакиваем через отставшие станции."""
    rows = client.query("""
        SELECT station_id, max(measurement_id), max(timestamp), count()
        FROM Weather_Measurements GROUP BY station_id
    """).result_rows
    if not rows:
        return 1, EMPTY_START
    if {r[0] for r in rows} != stations or len({(r[2], r[3]) for r in rows}) != 1:
        raise StationMismatch("Станции рассинхронизированы. Проверьте полноту последнего пакета")
    last = rows[0][2]
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return max(r[1] for r in rows) + 1, last.astimezone(timezone.utc) + interval


class StationMismatch(ValueError):
    """Запуск невозможен без проверки предыдущих записей."""


def get_next_measurement_id(client: Client) -> int:
    """Возвращает следующий свободный ID измерения."""

    result = client.query(
        "SELECT ifNull(max(measurement_id), 0) + 1 "
        "FROM Weather_Measurements"
    )

    return result.result_rows[0][0]


def get_next_timestamp(
    client: Client,
    interval: timedelta | None = None,
) -> datetime:
    """Возвращает следующую временную отметку с заданным интервалом."""

    if interval is None:
        interval = measurement_interval()
    if interval.total_seconds() <= 0:
        raise ValueError("Интервал должен быть положительным")

    result = client.query(
        """
        SELECT
            count(),
            max(timestamp)
        FROM Weather_Measurements
        """
    )

    record_count, last_timestamp = result.result_rows[0]

    # Если таблица пустая, начинаем с начальной даты проекта.
    if record_count == 0:
        return EMPTY_START

    if last_timestamp.tzinfo is None:
        last_timestamp = last_timestamp.replace(tzinfo=timezone.utc)

    return last_timestamp + interval


def _row(item: WeatherMeasurement) -> list:
    row = [getattr(item, column) for column in MEASUREMENT_COLUMNS]
    ts = item.timestamp
    if ts.tzinfo is not None:
        ts = ts.astimezone(timezone.utc)
    row[1] = ts.replace(tzinfo=None).isoformat(" ", timespec="milliseconds")
    return row


def batch_matches(client: Client, measurements: Sequence[WeatherMeasurement]) -> bool:
    """После потери ответа сверяем ключи и все значения в точности хранения RAW."""
    columns = MEASUREMENT_COLUMNS.copy()
    columns[1] = "toString(timestamp, 'UTC')"
    rows = client.query(f"""
        SELECT {', '.join(columns)} FROM Weather_Measurements
        WHERE measurement_id >= %(first_id)s
           OR timestamp >= toDateTime64(%(first_ts)s, 3, 'UTC')
        ORDER BY measurement_id LIMIT {len(measurements) + 1}
    """, parameters={"first_id": measurements[0].measurement_id,
                     "first_ts": _row(measurements[0])[1]}).result_rows
    if len(rows) != len(measurements):
        return False
    for item, actual in zip(measurements, rows):
        expected = _row(item)
        for i, value in enumerate(expected):
            if isinstance(value, float):
                expected[i] = struct.unpack("f", struct.pack("f", value))[0]
        if tuple(expected) != tuple(actual):
            return False
    return True


def insert_measurements(
    client: Client,
    measurements: Sequence[WeatherMeasurement],
) -> int:
    """Пакетно загружает погодные измерения в ClickHouse."""

    if not measurements:
        return 0

    if not all(
        isinstance(item, WeatherMeasurement)
        for item in measurements
    ):
        raise TypeError(
            "Все элементы должны быть объектами WeatherMeasurement"
        )

    measurement_ids = [
        item.measurement_id for item in measurements
    ]

    if len(measurement_ids) != len(set(measurement_ids)):
        raise ValueError(
            "В пакете обнаружены повторяющиеся measurement_id"
        )

    station_timestamps = [
        (item.station_id, item.timestamp)
        for item in measurements
    ]

    if len(station_timestamps) != len(set(station_timestamps)):
        raise ValueError(
            "В пакете обнаружены повторяющиеся пары station_id и timestamp"
        )

    # В clickhouse-connect 1.14 insert() может повторить запрос при обрыве ответа.
    # command() классифицирует этот INSERT как неповторяемую операцию.
    payload = "\n".join(json.dumps(_row(item), allow_nan=False) for item in measurements)
    client.command(
        f"INSERT INTO Weather_Measurements ({', '.join(MEASUREMENT_COLUMNS)}) "
        "FORMAT JSONCompactEachRow",
        data=payload + "\n",
        settings={"async_insert": 0},
    )
    return len(measurements)
