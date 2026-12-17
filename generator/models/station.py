from pydantic import BaseModel, Field, ConfigDict


class Station(BaseModel):
    """Модель метеостанции."""

    model_config = ConfigDict(frozen=True)

    station_id: int = Field(gt=0)
    name: str = Field(min_length=1)
    city: str = Field(min_length=1)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    altitude: float

    mean_annual_temp_c: float
    annual_temp_amplitude_c: float = Field(ge=0)
    daily_temp_amplitude_c: float = Field(ge=0)

    humidity_base_pct: float = Field(ge=0, le=100)
    pressure_base_hpa: float = Field(gt=0)
    wind_base_ms: float = Field(ge=0)
