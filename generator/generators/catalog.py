
from datetime import timedelta, timezone

from generator.models.station import Station
from generator.generators.climate import ClimateProfile


STATIONS = [
    Station(
        station_id=1,
        name="Владивосток",
        city="Владивосток",
        latitude=43.1155,
        longitude=131.8855,
        altitude=10,
        mean_annual_temp_c=5.0,
        annual_temp_amplitude_c=35.0,
        daily_temp_amplitude_c=7.0,
        humidity_base_pct=70.0,
        pressure_base_hpa=1013.0,
        wind_base_ms=4.0,
    ),
    Station(
        station_id=2,
        name="Якутск",
        city="Якутск",
        latitude=62.0355,
        longitude=129.6755,
        altitude=100,
        mean_annual_temp_c=-8.0,
        annual_temp_amplitude_c=60.0,
        daily_temp_amplitude_c=12.0,
        humidity_base_pct=65.0,
        pressure_base_hpa=1013.0,
        wind_base_ms=2.5,
    ),
    Station(
        station_id=3,
        name="Сочи",
        city="Сочи",
        latitude=43.5855,
        longitude=39.7231,
        altitude=20,
        mean_annual_temp_c=14.0,
        annual_temp_amplitude_c=18.0,
        daily_temp_amplitude_c=6.0,
        humidity_base_pct=75.0,
        pressure_base_hpa=1013.0,
        wind_base_ms=3.0,
    ),
]


# Фиксированные смещения для моделируемого периода. В БД всегда пишем UTC.
STATION_ZONES = {
    1: timezone(timedelta(hours=10)),  # Владивосток
    2: timezone(timedelta(hours=9)),   # Якутск
    3: timezone(timedelta(hours=3)),   # Сочи
}


CLIMATE_PROFILES = {
    1: ClimateProfile(
        station_id=1,
        winter_temp_c=-2.0,
        summer_temp_c=22.0,
        daily_temp_amplitude_c=7.0,
        humidity_variation_pct=12.0,
        pressure_variation_hpa=8.0,
        wind_variation_ms=3.0,
        seasonal_humidity_variation_pct=10.0,
        seasonal_wind_variation_ms=2.0,
    ),
    2: ClimateProfile(
        station_id=2,
        winter_temp_c=-35.0,
        summer_temp_c=19.0,
        daily_temp_amplitude_c=12.0,
        humidity_variation_pct=15.0,
        pressure_variation_hpa=10.0,
        wind_variation_ms=4.0,
        seasonal_humidity_variation_pct=12.0,
        seasonal_wind_variation_ms=2.5,
    ),
    3: ClimateProfile(
        station_id=3,
        winter_temp_c=7.0,
        summer_temp_c=25.0,
        daily_temp_amplitude_c=6.0,
        humidity_variation_pct=10.0,
        pressure_variation_hpa=7.0,
        wind_variation_ms=2.5,
        seasonal_humidity_variation_pct=8.0,
        seasonal_wind_variation_ms=1.5,
    ),
}

WEATHER_TYPES = {
    1: "clear",
    2: "cloudy",
    3: "rain",
    4: "snow",
    5: "fog",
    6: "storm",
}
WEATHER_TYPE_IDS = {name: key for key, name in WEATHER_TYPES.items()}
