from weather_checks import TOTAL, report, run


def duplicates(query):
    row, = query("""
        SELECT count() AS records, uniqExact(measurement_id) AS ids,
               uniqExact(tuple(station_id, timestamp)) AS pairs
        FROM Weather_Measurements
    """)
    ids = report("measurement_id", row["records"] == row["ids"] == TOTAL,
                 unique=row["ids"], duplicates=row["records"] - row["ids"])
    pairs = report("station/time", row["records"] == row["pairs"] == TOTAL,
                   unique=row["pairs"], duplicates=row["records"] - row["pairs"])
    return ids and pairs


if __name__ == "__main__":
    raise SystemExit(run(duplicates))
