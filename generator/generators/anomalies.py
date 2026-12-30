
import random

from generator.generators.catalog import STATIONS, STATION_ZONES, WEATHER_TYPE_IDS
from generator.generators.weather import (
    classify_weather,
    generate_dew_point,
    generate_uv_index,
    generate_visibility,
)
from generator.models.weather import WeatherMeasurement


def apply_weather_anomaly(
    measurement: WeatherMeasurement,
    rng: random.Random,
    probability: float = 0.02,
) -> WeatherMeasurement:
    """С вероятностью probability применяет одну погодную аномалию."""

    if not 0 <= probability <= 1:
        raise ValueError("Вероятность должна находиться в диапазоне от 0 до 1")

    if rng.random() >= probability:
        return measurement

    anomaly_type = rng.choice(
        ["temperature", "pressure", "wind", "humidity"]
    )

    data = measurement.model_dump()

    if anomaly_type == "temperature":
        deviation = rng.uniform(10, 20) * rng.choice([-1, 1])

        data["temperature_c"] = round(
            measurement.temperature_c + deviation, 2
        )

    elif anomaly_type == "pressure":
        deviation = rng.uniform(30, 45) * rng.choice([-1, 1])

        data["pressure_hpa"] = round(
            measurement.pressure_hpa + deviation, 2
        )

    elif anomaly_type == "wind":
        deviation = rng.uniform(15, 25)

        data["wind_speed_ms"] = round(
            measurement.wind_speed_ms + deviation, 2
        )

    elif anomaly_type == "humidity":
        data["humidity_pct"] = round(
            rng.choice([
                rng.uniform(1, 10),
                rng.uniform(95, 100),
            ]),
            2,
        )

    temperature, humidity = data["temperature_c"], data["humidity_pct"]
    data["dew_point_c"] = generate_dew_point(temperature, humidity)
    weather_type = classify_weather(
        temperature, humidity, data["pressure_hpa"], data["wind_speed_ms"]
    )
    if WEATHER_TYPE_IDS[weather_type] != measurement.weather_type_id:
        station = next(s for s in STATIONS if s.station_id == measurement.station_id)
        local = measurement.timestamp.astimezone(STATION_ZONES[station.station_id])
        data["weather_type_id"] = WEATHER_TYPE_IDS[weather_type]
        data["visibility_km"] = generate_visibility(weather_type, rng)
        data["uv_index"] = generate_uv_index(station.latitude, local, rng, weather_type)
    data["is_anomaly"] = True

    return WeatherMeasurement.model_validate(data)
