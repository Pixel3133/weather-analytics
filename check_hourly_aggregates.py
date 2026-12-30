from weather_checks import compare, run


def hourly(query):
    return compare(query, "HOURLY_WEATHER", {
        "avg_temp": ("avg(temperature_c)", "avgMerge(avg_temperature_state)", 1e-6),
        "min_temp": ("min(temperature_c)", "minMerge(min_temperature_state)", 0),
        "max_temp": ("max(temperature_c)", "maxMerge(max_temperature_state)", 0),
        "humidity": ("avg(humidity_pct)", "avgMerge(avg_humidity_state)", 1e-6),
        "pressure": ("avg(pressure_hpa)", "avgMerge(avg_pressure_state)", 1e-6),
    })


if __name__ == "__main__":
    raise SystemExit(run(hourly))
