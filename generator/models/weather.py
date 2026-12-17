from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class WeatherMeasurement(BaseModel):
    """Модель одного погодного измерения."""

    model_config = ConfigDict(frozen=True)

    measurement_id: int = Field(gt=0)
    timestamp: datetime

    station_id: int = Field(gt=0)
    weather_type_id: int = Field(gt=0)

    temperature_c: float
    humidity_pct: float = Field(ge=0, le=100)
    pressure_hpa: float = Field(gt=0)

    wind_speed_ms: float = Field(ge=0)
    wind_direction_deg: float = Field(ge=0, lt=360)

    is_anomaly: bool

    uv_index: float = Field(ge=0)
    visibility_km: float = Field(ge=0)
    dew_point_c: float
