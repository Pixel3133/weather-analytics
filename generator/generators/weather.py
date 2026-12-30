import math
import random

from datetime import datetime, timezone

from generator.generators.catalog import CLIMATE_PROFILES, STATION_ZONES, WEATHER_TYPE_IDS
from generator.generators.climate import ClimateProfile
from generator.models.weather import WeatherMeasurement
from generator.models.station import Station


def generate_temperature(
    profile: ClimateProfile,
    timestamp: datetime,
    rng: random.Random,
) -> float:
    """Генерирует температуру с учетом сезона и времени суток."""

    # Номер дня в году
    day_of_year = timestamp.timetuple().tm_yday

    # Сезонное изменение температуры
    seasonal_mean = (
        profile.winter_temp_c
        + profile.summer_temp_c
    ) / 2

    seasonal_amplitude = (
        profile.summer_temp_c
        - profile.winter_temp_c
    ) / 2

    seasonal_temperature = seasonal_mean - seasonal_amplitude * math.cos(
        2 * math.pi * (day_of_year - 15) / 365.25
    )

    # Суточное изменение температуры
    hour = timestamp.hour + timestamp.minute / 60

    daily_temperature = (
        profile.daily_temp_amplitude_c / 2
        * math.sin(2 * math.pi * (hour - 9) / 24)
    )

    # Случайное отклонение
    noise = rng.gauss(0, 1.5)

    temperature = (
        seasonal_temperature
        + daily_temperature
        + noise
    )

    return round(temperature, 2)


def generate_humidity(
    profile: ClimateProfile,
    base_humidity: float,
    timestamp: datetime,
    rng: random.Random,
) -> float:
    """Генерирует относительную влажность с учетом сезона."""

    day_of_year = timestamp.timetuple().tm_yday

    # Сезонное изменение влажности
    seasonal_humidity = profile.seasonal_humidity_variation_pct * math.cos(
        2 * math.pi * (day_of_year - 15) / 365.25
    )

    # Случайное отклонение
    noise = rng.gauss(0, profile.humidity_variation_pct / 2)

    humidity = base_humidity + seasonal_humidity + noise

    # Ограничиваем значение диапазоном 0–100%
    humidity = max(0, min(100, humidity))

    return round(humidity, 2)


def generate_pressure(
    profile: ClimateProfile,
    base_pressure: float,
    rng: random.Random,
) -> float:
    """Генерирует атмосферное давление."""

    noise = rng.gauss(
        0,
        profile.pressure_variation_hpa / 2,
    )

    pressure = base_pressure + noise

    return round(pressure, 2)


def generate_wind_speed(
    profile: ClimateProfile,
    base_wind: float,
    rng: random.Random,
    timestamp: datetime | None = None,
) -> float:
    """Генерирует скорость ветра."""

    noise = rng.gauss(
        0,
        profile.wind_variation_ms / 2,
    )

    # В профиле задан сезонный размах, как и для суточной температуры.
    seasonal = 0.0
    if timestamp is not None:
        day = timestamp.timetuple().tm_yday
        seasonal = profile.seasonal_wind_variation_ms / 2 * math.cos(
            2 * math.pi * (day - 15) / 365.25
        )
    wind_speed = base_wind + seasonal + noise

    return round(max(0, wind_speed), 2)


def generate_wind_direction(
    rng: random.Random,
) -> float:
    """Генерирует направление ветра в градусах."""

    direction = rng.random() * 360

    return round(direction, 2) % 360


def classify_weather(
    temperature: float, humidity: float, pressure: float, wind: float,
) -> str:
    """Эвристика виртуальных станций, пороги не являются прогнозом."""
    if wind >= 15:
        return "storm"
    if humidity >= 95 and wind <= 2:
        return "fog"
    if humidity >= 90 or (humidity >= 75 and pressure < 1010):
        return "snow" if temperature <= 0 else "rain"
    if humidity >= 70 or pressure < 1005:
        return "cloudy"
    return "clear"


# Условные коэффициенты пропускания УФ для синтетических условий.
UV_TRANSMISSION = {
    "clear": 1.0, "cloudy": 0.65, "rain": 0.4,
    "snow": 0.45, "fog": 0.35, "storm": 0.25,
}


def generate_uv_index(
    latitude: float,
    timestamp: datetime,
    rng: random.Random,
    weather_type: str = "clear",
) -> float:
    """Оценка УФ по высоте солнца. Полдень приближённо равен 12:00 местного времени."""
    day = timestamp.timetuple().tm_yday
    hour = timestamp.hour + timestamp.minute / 60
    lat = math.radians(latitude)
    declination = math.radians(23.44) * math.cos(2 * math.pi * (day - 172) / 365.25)
    hour_angle = math.pi * (hour - 12) / 12
    elevation_sine = (
        math.sin(lat) * math.sin(declination)
        + math.cos(lat) * math.cos(declination) * math.cos(hour_angle)
    )
    if elevation_sine <= 0:
        return 0.0

    # Шум пропорционален сигналу и не создаёт всплесков у горизонта.
    clear_uv = max(0.0, rng.gauss(10, 0.4)) * elevation_sine ** 2
    return round(clear_uv * UV_TRANSMISSION[weather_type], 2)


def generate_visibility(
    weather_type: str,
    rng: random.Random,
) -> float:
    """Генерирует горизонтальную видимость в километрах."""

    visibility_ranges = {
        "clear": (10.0, 20.0),
        "cloudy": (7.0, 15.0),
        "rain": (2.0, 8.0),
        "snow": (0.5, 5.0),
        "fog": (0.1, 1.0),
        "storm": (1.0, 6.0),
    }

    if weather_type not in visibility_ranges:
        raise ValueError(
            f"Неизвестный тип погоды: {weather_type}"
        )

    min_visibility, max_visibility = visibility_ranges[weather_type]

    visibility = rng.uniform(
        min_visibility,
        max_visibility,
    )

    return round(visibility, 2)


def generate_dew_point(
    temperature: float,
    humidity: float,
) -> float:
    """Рассчитывает точку росы по температуре и влажности."""

    humidity = max(1.0, min(100.0, humidity))

    gamma = (
        math.log(humidity / 100)
        + (17.27 * temperature) / (237.7 + temperature)
    )

    dew_point = (
        237.7 * gamma
        / (17.27 - gamma)
    )

    return round(dew_point, 2)


def generate_weather_measurement(
    measurement_id: int,
    station: Station,
    timestamp: datetime,
    rng: random.Random,
) -> WeatherMeasurement:
    """Суточные циклы считаются локально, измерение хранится в UTC."""
    if timestamp.tzinfo is None:
        # Совместимость с прежними вызовами без явного часового пояса.
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    timestamp = timestamp.astimezone(timezone.utc)
    if station.station_id not in CLIMATE_PROFILES:
        raise ValueError(f"Не найден климатический профиль станции {station.station_id}")

    local = timestamp.astimezone(STATION_ZONES[station.station_id])
    profile = CLIMATE_PROFILES[station.station_id]
    temperature = generate_temperature(profile, local, rng)
    humidity = generate_humidity(profile, station.humidity_base_pct, local, rng)
    pressure = generate_pressure(profile, station.pressure_base_hpa, rng)
    wind_speed = generate_wind_speed(profile, station.wind_base_ms, rng, local)
    weather_type = classify_weather(temperature, humidity, pressure, wind_speed)

    return WeatherMeasurement(
        measurement_id=measurement_id,
        timestamp=timestamp,
        station_id=station.station_id,
        weather_type_id=WEATHER_TYPE_IDS[weather_type],
        temperature_c=temperature,
        humidity_pct=humidity,
        pressure_hpa=pressure,
        wind_speed_ms=wind_speed,
        wind_direction_deg=generate_wind_direction(rng),
        is_anomaly=False,
        uv_index=generate_uv_index(station.latitude, local, rng, weather_type),
        visibility_km=generate_visibility(weather_type, rng),
        dew_point_c=generate_dew_point(temperature, humidity),
    )
