
from dataclasses import dataclass


@dataclass(frozen=True)
class ClimateProfile:
    """Климатический профиль метеостанции."""

    station_id: int

    winter_temp_c: float
    summer_temp_c: float

    daily_temp_amplitude_c: float

    humidity_variation_pct: float
    pressure_variation_hpa: float
    wind_variation_ms: float

    seasonal_humidity_variation_pct: float
    seasonal_wind_variation_ms: float
