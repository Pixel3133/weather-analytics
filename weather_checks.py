"""Shared helpers for read-only diagnostics of the accepted weather dataset."""

STATIONS = {1, 2, 3}
PER_STATION = 350_000
TOTAL = PER_STATION * len(STATIONS)
START = "2026-12-22 00:00:00.000"
END = "2030-04-20 06:35:00.000"
SETTINGS = {"max_threads": 2, "max_memory_usage": 512 * 1024**2}


def report(name, ok, **details):
    print("PASS" if ok else "FAIL", name, *(f"{k}={v}" for k, v in details.items()))
    return ok


def run(*checks):
    from generator.database.client import get_clickhouse_client

    try:
        client = get_clickhouse_client()
        try:
            def query(sql):
                result = client.query(sql, settings=SETTINGS)
                return [dict(zip(result.column_names, row)) for row in result.result_rows]

            results = []
            for check in checks:
                try:
                    results.append(check(query))
                except Exception as exc:
                    results.append(report(check.__name__, False, error=type(exc).__name__))
        finally:
            client.close()
    except Exception as exc:
        report("ClickHouse", False, error=type(exc).__name__)
        return 1
    return 0 if all(results) else 1


def compare(query, name, metrics, *, by_weather=False, joins=""):
    """Match logical keys after merging states. Each metric is (RAW, AGG, tolerance)."""
    keys = ["station_id", "hour"]
    raw = ["w.station_id AS station_id", "toStartOfHour(w.timestamp) AS hour"]
    if by_weather:
        keys.append("weather_type_id")
        raw.append("w.weather_type_id AS weather_type_id")
    agg = list(keys)
    errors = []
    for field, (raw_expr, agg_expr, tolerance) in metrics.items():
        raw.append(f"{raw_expr} AS raw_{field}")
        agg.append(f"{agg_expr} AS agg_{field}")
        left, right = f"raw_{field}", f"agg_{field}"
        mismatch = f"{left} != {right}"
        if tolerance is not None:
            mismatch = (
                f"NOT isFinite({left}) OR NOT isFinite({right}) "
                f"OR abs({left} - {right}) > {tolerance}"
            )
        errors.append(f"countIf(paired AND ({mismatch})) AS {field}_errors")

    group = ", ".join(keys)
    # Presence flags also work when ClickHouse fills unmatched columns with zeros.
    sql = f"""
        WITH
        r AS (
            SELECT {', '.join(raw)}, count() AS raw_n, 1 AS in_raw
            FROM Weather_Measurements AS w {joins}
            GROUP BY {group}
        ),
        a AS (
            SELECT {', '.join(agg)}, countMerge(measurements_count_state) AS agg_n,
                   1 AS in_agg
            FROM {name}_AGG
            GROUP BY {group}
        ),
        ifNull(in_raw, 0) = 1 AS has_raw,
        ifNull(in_agg, 0) = 1 AS has_agg,
        has_raw AND has_agg AS paired
        SELECT countIf(paired) AS matched,
               sum(raw_n) AS raw_total, sum(agg_n) AS agg_total,
               countIf(has_raw AND NOT has_agg) AS missing,
               countIf(has_agg AND NOT has_raw) AS extra,
               countIf(paired AND raw_n != agg_n) AS count_errors,
               {', '.join(errors)}
        FROM r FULL OUTER JOIN a USING ({group})
    """
    row, = query(sql)
    ok = (row["matched"] > 0 and row["raw_total"] == row["agg_total"] == TOTAL
          and row["missing"] == row["extra"] == 0
          and all(v == 0 for k, v in row.items() if k.endswith("_errors")))
    return report(name, ok, **row)


def run_versioned(check):
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy-utc", action="store_true",
                        help="Check historical UTC and fixed wind only")
    legacy = parser.parse_args().legacy_utc
    print("Historical UTC only, current model NOT checked" if legacy
          else "Current model: station time and seasonal wind")
    return run(lambda query: check(query, legacy=legacy))
