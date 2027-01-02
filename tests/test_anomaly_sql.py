"""Compare the actual MV SELECT with the noise-free Python model."""

import os
import subprocess
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from generator.generators.catalog import STATIONS
from generator.generators.weather import generate_weather_measurement


INIT = Path(__file__).resolve().parents[1] / "clickhouse" / "init"
VIEW = (INIT / "09_create_mv_weather_anomalies.sql").read_text(encoding="utf8")
SELECT = VIEW.split("\nAS\n", 1)[1].strip().removesuffix(";")


class AnomalySQLTest(unittest.TestCase):
    def test_backfill_matches_view(self):
        backfill = (INIT / "10_backfill_weather_anomalies.sql").read_text(encoding="utf8")
        self.assertEqual(backfill.strip(), "INSERT INTO weather_analytics.WEATHER_ANOMALIES_AGG\n"
                         + SELECT + ";")

    @unittest.skipUnless(os.getenv("WEATHER_TEST_CONTAINER"), "Requires isolated ClickHouse")
    def test_sql_against_generator(self):
        container = os.environ["WEATHER_TEST_CONTAINER"]
        days = ["2027-12-31", "2028-01-01", "2028-02-28", "2028-02-29",
                "2028-03-01", "2028-04-15", "2028-07-15", "2028-10-15", "2028-12-31"]
        times = [datetime.fromisoformat(f"{day}T{h:02}:{55 if h % 2 else 0:02}:00+00:00")
                 for day in days for h in range(24)]
        # One synthetic observation per group. All probes exceed the baselines,
        # so subtracting the deviations recovers the three SQL references.
        values = ",".join(f"({s.station_id},{int(t.timestamp())})"
                          for s in STATIONS for t in times)
        source = f"""(
            SELECT station_id, toDateTime64(epoch, 3, 'UTC') AS timestamp,
                   1 AS weather_type_id, 0 AS is_anomaly, toFloat32(100) AS temperature_c,
                   toFloat32(1200) AS pressure_hpa, toFloat32(50) AS wind_speed_ms
            FROM values('station_id UInt32, epoch UInt32', {values})
        )"""
        self.assertIn("FROM weather_analytics.Weather_Measurements AS w", SELECT)
        body = SELECT.replace("weather_analytics.Weather_Measurements", source)
        query = f"""SELECT station_id, toUnixTimestamp(hour),
                   100 - finalizeAggregation(max_temperature_deviation_state),
                   1200 - finalizeAggregation(max_pressure_deviation_state),
                   50 - finalizeAggregation(max_wind_deviation_state)
                   FROM ({body}) ORDER BY station_id, hour"""
        result = subprocess.check_output(
            ["docker", "exec", "-i", container, "clickhouse-client", "--readonly", "1",
             "--max_threads", "2", "--format", "TSV"], input=query.encode())
        rows = result.decode().splitlines()
        self.assertEqual(len(rows), len(times) * len(STATIONS))
        rng = Mock()
        rng.gauss.side_effect = lambda mean, std: mean
        rng.random.return_value = 0.5
        rng.uniform.side_effect = lambda low, high: (low + high) / 2
        cases = ((s, t) for s in STATIONS for t in times)
        for line, (station, ts) in zip(rows, cases, strict=True):
            sid, epoch, *actual = line.split("\t")
            self.assertEqual(int(sid), station.station_id)
            self.assertEqual(datetime.fromtimestamp(int(epoch), timezone.utc), ts.replace(minute=0))
            m = generate_weather_measurement(1, station, ts, rng)
            for sql, python in zip(actual, (m.temperature_c, m.pressure_hpa, m.wind_speed_ms),
                                   strict=True):
                # Python rounds to hundredths; SQL stores the deviation as Float32.
                self.assertAlmostEqual(float(sql), python, delta=0.00502, msg=(sid, ts))
