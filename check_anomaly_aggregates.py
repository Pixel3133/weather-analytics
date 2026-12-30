from weather_checks import compare, run


def anomalies(query):
    expected_temp = """
        (c.winter_temp_c + c.summer_temp_c) / 2
        - (c.summer_temp_c - c.winter_temp_c) / 2
          * cos(2 * pi() * (toDayOfYear(w.timestamp) - 15) / 365.25)
        + c.daily_temp_amplitude_c / 2
          * sin(2 * pi() * (toHour(w.timestamp) + toMinute(w.timestamp) / 60.0 - 9) / 24)
    """
    return compare(query, "WEATHER_ANOMALIES", {
        "anomalies": ("countIf(w.is_anomaly)", "countIfMerge(anomalies_count_state)", None),
        "temp_deviation": (f"max(toFloat32(abs(w.temperature_c - ({expected_temp}))))",
                           "maxMerge(max_temperature_deviation_state)", 1e-5),
        "pressure_deviation": ("max(toFloat32(abs(w.pressure_hpa - s.pressure_base_hpa)))",
                               "maxMerge(max_pressure_deviation_state)", 0),
        "wind_deviation": ("max(toFloat32(abs(w.wind_speed_ms - s.wind_base_ms)))",
                           "maxMerge(max_wind_deviation_state)", 0),
    }, by_weather=True, joins="""
        INNER JOIN DIM_CLIMATE_PROFILES AS c ON w.station_id = c.station_id
        INNER JOIN DIM_STATIONS AS s ON w.station_id = s.station_id
    """)


if __name__ == "__main__":
    raise SystemExit(run(anomalies))
