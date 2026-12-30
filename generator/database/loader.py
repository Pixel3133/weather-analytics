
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
        return datetime(2026, 12, 22, tzinfo=timezone.utc)

    if last_timestamp.tzinfo is None:
        last_timestamp = last_timestamp.replace(tzinfo=timezone.utc)

    return last_timestamp + interval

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

    rows = [
        [
            item.measurement_id,
            item.timestamp,
            item.station_id,
            item.weather_type_id,
            item.temperature_c,
            item.humidity_pct,
            item.pressure_hpa,
            item.wind_speed_ms,
            item.wind_direction_deg,
            item.is_anomaly,
            item.uv_index,
            item.visibility_km,
            item.dew_point_c,
        ]
        for item in measurements
    ]

    client.insert(
        table="Weather_Measurements",
        data=rows,
        column_names=MEASUREMENT_COLUMNS,
    )

    return len(rows)
