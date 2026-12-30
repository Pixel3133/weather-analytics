from weather_checks import END, PER_STATION, START, STATIONS, report, run


def intervals(query):
    rows = query("""
        SELECT station_id, count() AS measurements,
               toString(min(ts), 'UTC') AS first_ts, toString(max(ts), 'UTC') AS last_ts,
               countIf(seq > 1) AS intervals,
               countIf(seq > 1 AND delta_ms != 300000) AS broken
        FROM (
            SELECT station_id, timestamp AS ts,
                   row_number() OVER timeline AS seq,
                   toUnixTimestamp64Milli(ts) -
                       lagInFrame(toUnixTimestamp64Milli(ts)) OVER timeline AS delta_ms
            FROM Weather_Measurements
            WINDOW timeline AS (PARTITION BY station_id ORDER BY timestamp
                                ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)
        )
        GROUP BY station_id ORDER BY station_id
    """)
    ids = {row["station_id"] for row in rows}
    ok = report("stations", ids == STATIONS, ids=sorted(ids))
    for row in rows:
        valid = (row["station_id"] in STATIONS and row["measurements"] == PER_STATION
                 and row["first_ts"] == START and row["last_ts"] == END
                 and row["intervals"] == PER_STATION - 1 and row["broken"] == 0)
        ok &= report("timeline", valid, **row)
    return ok


if __name__ == "__main__":
    raise SystemExit(run(intervals))
