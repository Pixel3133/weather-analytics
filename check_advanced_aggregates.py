from weather_checks import compare, run


def ultraviolet(query):
    return compare(query, "UV_ANALYTICS", {
        "avg_uv": ("avg(uv_index)", "avgMerge(avg_uv_state)", 1e-6),
        "max_uv": ("max(uv_index)", "maxMerge(max_uv_state)", 0),
        "high_uv": ("countIf(uv_index >= 6)", "countIfMerge(high_uv_count_state)", None),
    })


def visibility(query):
    return compare(query, "VISIBILITY_ANALYTICS", {
        "avg_visibility": ("avg(visibility_km)", "avgMerge(avg_visibility_state)", 1e-6),
        "min_visibility": ("min(visibility_km)", "minMerge(min_visibility_state)", 0),
        "poor_visibility": ("countIf(visibility_km < 1)",
                            "countIfMerge(poor_visibility_count_state)", None),
    }, by_weather=True)


def dew_point(query):
    return compare(query, "DEW_POINT_ANALYTICS", {
        "dew_point": ("avg(dew_point_c)", "avgMerge(avg_dew_point_state)", 1e-6),
        "difference": ("avg(toFloat32(temperature_c - dew_point_c))",
                       "avgMerge(avg_temp_dew_point_diff_state)", 1e-6),
        "near_dew": ("countIf(temperature_c - dew_point_c <= 2)",
                     "countIfMerge(near_dew_point_count_state)", None),
    })


if __name__ == "__main__":
    raise SystemExit(run(ultraviolet, visibility, dew_point))
