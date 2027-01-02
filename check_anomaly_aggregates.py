from weather_checks import compare


def anomalies(query, *, legacy=False):
    clock = "w.timestamp" if legacy else (
        "addHours(w.timestamp, transform(w.station_id, [1, 2, 3], [10, 9, 3], 0))"
    )
    season = f"cos(2 * pi() * (toDayOfYear({clock}) - 15) / 365.25)"
    wind = "s.wind_base_ms"
    if not legacy:
        wind += f" + transform(w.station_id, [1, 2, 3], [2.0, 2.5, 1.5], 0.0) / 2 * {season}"
    expected_temp = f"""
        (c.winter_temp_c + c.summer_temp_c) / 2
        - (c.summer_temp_c - c.winter_temp_c) / 2
          * {season}
        + c.daily_temp_amplitude_c / 2
          * sin(2 * pi() * (toHour({clock}) + toMinute({clock}) / 60.0 - 9) / 24)
    """
    return compare(query, "WEATHER_ANOMALIES", {
        "anomalies": ("countIf(w.is_anomaly)", "countIfMerge(anomalies_count_state)", None),
        "temp_deviation": (f"max(toFloat32(abs(w.temperature_c - ({expected_temp}))))",
                           "maxMerge(max_temperature_deviation_state)", 1e-5),
        "pressure_deviation": ("max(toFloat32(abs(w.pressure_hpa - s.pressure_base_hpa)))",
                               "maxMerge(max_pressure_deviation_state)", 0),
        "wind_deviation": (f"max(toFloat32(abs(w.wind_speed_ms - ({wind}))))",
                           "maxMerge(max_wind_deviation_state)", 0),
    }, by_weather=True, joins="""
        INNER JOIN DIM_CLIMATE_PROFILES AS c ON w.station_id = c.station_id
        INNER JOIN DIM_STATIONS AS s ON w.station_id = s.station_id
    """)


if __name__ == "__main__":
    from weather_checks import run_versioned
    raise SystemExit(run_versioned(anomalies))
