
import random

from datetime import datetime, timedelta

from generator.config import measurement_interval
from generator.generators.anomalies import apply_weather_anomaly
from generator.generators.catalog import WEATHER_TYPES
from generator.generators.weather import generate_weather_measurement
from generator.models.station import Station
from generator.models.weather import WeatherMeasurement


def generate_batch(
    stations: list[Station],
    start: datetime,
    periods: int,
    interval: timedelta | None = None,
    anomaly_probability: float = 0.02,
    seed: int | None = None,
    measurement_id_start: int = 1,
    *,
    rng: random.Random | None = None,
) -> list[WeatherMeasurement]:
    """Генерирует пакет погодных измерений для нескольких станций."""

    if not stations:
        raise ValueError("Список метеостанций не должен быть пустым")

    if periods <= 0:
        raise ValueError("Количество периодов должно быть больше нуля")

    if interval is None:
        interval = measurement_interval()
    if interval.total_seconds() <= 0:
        raise ValueError("Интервал должен быть положительным")

    if not 0 <= anomaly_probability <= 1:
        raise ValueError("Вероятность аномалии должна быть от 0 до 1")

    if measurement_id_start <= 0:
        raise ValueError("Начальный ID измерения должен быть больше нуля")

    station_ids = [station.station_id for station in stations]

    if len(station_ids) != len(set(station_ids)):
        raise ValueError("В списке обнаружены повторяющиеся ID станций")

    if rng is None:
        rng = random.Random(seed)
    elif seed is not None:
        raise ValueError("Укажите либо rng, либо seed")
    measurements = []

    measurement_id = measurement_id_start
    weather_type_ids = list(WEATHER_TYPES.keys())

    for station in stations:
        for period in range(periods):
            timestamp = start + interval * period

            weather_type_id = rng.choice(weather_type_ids)

            measurement = generate_weather_measurement(
                measurement_id=measurement_id,
                station=station,
                timestamp=timestamp,
                weather_type_id=weather_type_id,
                rng=rng,
            )

            measurement = apply_weather_anomaly(
                measurement=measurement,
                rng=rng,
                probability=anomaly_probability,
            )

            measurements.append(measurement)
            measurement_id += 1

    return measurements
