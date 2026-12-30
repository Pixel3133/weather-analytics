"""Validate the main dataset and the historical backup against the stage 0 baseline."""
from weather_checks import END, PER_STATION, START, STATIONS, TOTAL, report, run


def volume(query):
    rows = query("""
        SELECT station_id, count() AS records, uniqExact(timestamp) AS timestamps,
               toString(min(timestamp), 'UTC') AS first_ts,
               toString(max(timestamp), 'UTC') AS last_ts
        FROM Weather_Measurements GROUP BY station_id ORDER BY station_id
    """)
    total = sum(row["records"] for row in rows)
    ok = report("main", total == TOTAL and {r["station_id"] for r in rows} == STATIONS,
                records=total)
    for row in rows:
        valid = (row["records"] == row["timestamps"] == PER_STATION
                 and row["first_ts"] == START and row["last_ts"] == END)
        ok &= report("volume", valid, **row)
    return ok


def backup(query):
    row, = query("""
        SELECT count() AS records, uniqExact(measurement_id) AS ids,
               uniqExact(tuple(station_id, timestamp)) AS pairs,
               uniqExact(station_id) AS stations,
               toString(min(timestamp), 'UTC') AS first_ts,
               toString(max(timestamp), 'UTC') AS last_ts
        FROM Weather_Measurements_BACKUP_20261229
    """)
    ok = (row["records"] == row["ids"] == row["pairs"] == TOTAL
          and row["stations"] == len(STATIONS) and row["first_ts"] == START
          and row["last_ts"] == "2031-10-18 04:30:00.000")
    return report("backup", ok, **row)


if __name__ == "__main__":
    raise SystemExit(run(volume, backup))
