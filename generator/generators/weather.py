
import math
import random

from datetime import datetime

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
) -> float:
    """Генерирует скорость ветра."""

    noise = rng.gauss(
        0,
        profile.wind_variation_ms / 2,
    )

    wind_speed = base_wind + noise

    return round(max(0, wind_speed), 2)

def generate_wind_direction(
    rng: random.Random,
) -> float:
    """Генерирует направление ветра в градусах."""

    direction = rng.random() * 360

    return round(direction, 2) % 360

def generate_uv_index(
    latitude: float,
    timestamp: datetime,
    rng: random.Random,
) -> float:
    """Генерирует УФ-индекс с учетом времени суток и широты."""

    hour = timestamp.hour + timestamp.minute / 60

    # Ночью УФ-излучение отсутствует
    if hour < 6 or hour > 18:
        return 0.0

    # Суточное изменение УФ-индекса
    daily_factor = math.sin(
        math.pi * (hour - 6) / 12
    )

    # Приближенная сезонная составляющая
    day_of_year = timestamp.timetuple().tm_yday

    seasonal_factor = (
        0.5 + 0.5 * math.cos(
            2 * math.pi * (day_of_year - 172) / 365.25
        )
    )

    # Учет географической широты
    latitude_factor = max(
        0.1,
        math.cos(math.radians(latitude))
    )

    uv_index = (
        10
        * daily_factor
        * (0.3 + 0.7 * seasonal_factor)
        * latitude_factor
    )

    if daily_factor <= 0:
        return 0.0

    noise = rng.gauss(0, 0.3)

    return round(max(0, uv_index + noise), 2)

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
    weather_type_id: int,
    rng: random.Random,
) -> WeatherMeasurement:
    """Создает одно погодное измерение."""

    from generator.generators.catalog import (
        CLIMATE_PROFILES,
        WEATHER_TYPES,
    )

    if station.station_id not in CLIMATE_PROFILES:
        raise ValueError(
            f"Не найден климатический профиль для станции {station.station_id}"
        )

    profile = CLIMATE_PROFILES[station.station_id]

    if weather_type_id not in WEATHER_TYPES:
        raise ValueError(
            f"Неизвестный weather_type_id: {weather_type_id}"
        )

    weather_type = WEATHER_TYPES[weather_type_id]

    temperature = generate_temperature(
        profile, timestamp, rng
    )

    humidity = generate_humidity(
        profile, station.humidity_base_pct, timestamp, rng
    )

    pressure = generate_pressure(
        profile, station.pressure_base_hpa, rng
    )

    wind_speed = generate_wind_speed(
        profile, station.wind_base_ms, rng
    )

    wind_direction = generate_wind_direction(rng)

    uv_index = generate_uv_index(
        station.latitude, timestamp, rng
    )

    visibility = generate_visibility(weather_type, rng)

    dew_point = generate_dew_point(
        temperature, humidity
    )

    return WeatherMeasurement(
        measurement_id=measurement_id,
        timestamp=timestamp,
        station_id=station.station_id,
        weather_type_id=weather_type_id,
        temperature_c=temperature,
        humidity_pct=humidity,
        pressure_hpa=pressure,
        wind_speed_ms=wind_speed,
        wind_direction_deg=wind_direction,
        is_anomaly=False,
        uv_index=uv_index,
        visibility_km=visibility,
        dew_point_c=dew_point,
    )
