"""Синтетические проверки погодной модели без клиента БД."""

import random
import unittest
from datetime import datetime, timedelta, timezone
from statistics import mean
from unittest.mock import Mock

from generator.generators.anomalies import apply_weather_anomaly
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS, WEATHER_TYPES
from generator.generators.weather import (
    classify_weather,
    generate_dew_point,
    generate_uv_index,
    generate_weather_measurement,
)


UTC = timezone.utc
OFFSETS = {1: 10, 2: 9, 3: 3}
SUMMER = datetime(2027, 6, 21, 12, tzinfo=UTC)


def local_day(station, month):
    start = datetime(2027, month, 15, tzinfo=UTC) - timedelta(hours=OFFSETS[station.station_id])
    return generate_batch([station], start, 24 * 10, interval=timedelta(hours=1),
                          anomaly_probability=0, seed=42)


class WeatherTest(unittest.TestCase):
    def test_station_profiles_and_seasons(self):
        for station, winter, summer in zip(STATIONS, [-2, -35, 7], [22, 19, 25]):
            with self.subTest(city=station.city):
                jan, jul = local_day(station, 1), local_day(station, 7)
                self.assertAlmostEqual(mean(m.temperature_c for m in jan), winter, delta=1)
                self.assertAlmostEqual(mean(m.temperature_c for m in jul), summer, delta=1)
                for field in ("humidity_pct", "wind_speed_ms"):
                    self.assertGreater(mean(getattr(m, field) for m in jan),
                                       mean(getattr(m, field) for m in jul))

    def test_local_cycle_and_utc_storage(self):
        for station in STATIONS:
            readings = local_day(station, 6)
            self.assertTrue(all(m.timestamp.tzinfo == UTC for m in readings))
            night = mean(m.temperature_c for m in readings[3::24])
            afternoon = mean(m.temperature_c for m in readings[15::24])
            self.assertGreater(afternoon, night + 3)
            self.assertTrue(all(m.uv_index == 0 for m in readings[::24]))
            self.assertTrue(all(m.uv_index > 0 for m in readings[12::24]))

    def test_same_instant_different_timezone(self):
        other = SUMMER.astimezone(timezone(timedelta(hours=-7)))
        for station in STATIONS:
            def at(ts):
                return generate_weather_measurement(1, station, ts, random.Random(12))
            self.assertEqual(at(SUMMER), at(other))
            self.assertEqual(at(SUMMER), at(SUMMER.replace(tzinfo=None)))
            self.assertEqual(at(other).timestamp.tzinfo, UTC)

    def test_uv_daylight_season_and_cloud_cover(self):
        for station in STATIONS:
            def uv(when, weather="clear"):
                return generate_uv_index(station.latitude, when, random.Random(42), weather)
            winter = SUMMER.replace(month=12)
            self.assertGreater(uv(SUMMER), uv(winter))
            self.assertGreater(uv(SUMMER), uv(SUMMER.replace(hour=9)))
            self.assertGreater(uv(SUMMER.replace(hour=6)), 0)
            self.assertEqual(uv(winter.replace(hour=6)), 0)
            for kind in WEATHER_TYPES.values():
                self.assertEqual(uv(SUMMER.replace(hour=0), kind), 0)
                if kind != "clear":
                    self.assertLess(uv(SUMMER, kind), uv(SUMMER))

    def test_dew_point(self):
        self.assertAlmostEqual(generate_dew_point(20, 50), 9.25, delta=0.1)
        for temperature in (-50, -10, 0, 25, 45):
            points = [generate_dew_point(temperature, rh) for rh in (1, 25, 50, 90, 100)]
            self.assertEqual(points, sorted(points))
            self.assertEqual(points[-1], temperature)

    def test_weather_categories(self):
        for values, expected in [
            ((25, 50, 1015, 3), "clear"), ((20, 75, 1013, 5), "cloudy"),
            ((2, 80, 1000, 3), "rain"), ((0, 80, 1000, 3), "snow"),
            ((10, 98, 1013, 1), "fog"), ((8, 99, 995, 17), "storm"),
        ]:
            self.assertEqual(classify_weather(*values), expected)

    def test_physical_bounds_and_visibility(self):
        limits = {"clear": (10, 20), "cloudy": (7, 15), "rain": (2, 8),
                  "snow": (0.5, 5), "fog": (0.1, 1), "storm": (1, 6)}
        for probability in (0, 1):
            rows = generate_batch(STATIONS, SUMMER, 730, interval=timedelta(hours=12),
                                  anomaly_probability=probability, seed=9)
            for m in rows:
                self.assertEqual(m.is_anomaly, bool(probability))
                self.assertTrue(-90 < m.temperature_c < 65)
                self.assertTrue(0 < m.humidity_pct <= 100)
                self.assertTrue(850 < m.pressure_hpa < 1100)
                self.assertTrue(0 <= m.wind_speed_ms < 60)
                self.assertTrue(0 <= m.wind_direction_deg < 360)
                self.assertTrue(0 <= m.uv_index <= 12)
                self.assertLessEqual(m.dew_point_c, m.temperature_c)
                self.assertEqual(m.dew_point_c, generate_dew_point(m.temperature_c, m.humidity_pct))
                kind = WEATHER_TYPES[m.weather_type_id]
                low, high = limits[kind]
                self.assertTrue(low <= m.visibility_km <= high)
                self.assertEqual(kind, classify_weather(m.temperature_c, m.humidity_pct,
                                                        m.pressure_hpa, m.wind_speed_ms))

    def test_anomalies_refresh_dependent_values(self):
        # Во Владивостоке 02:00 UTC соответствует местному полудню.
        original = generate_weather_measurement(1, STATIONS[0], SUMMER.replace(hour=2),
                                                random.Random(42))
        for kind, choices, expected in [
            ("temperature", [-1], "snow"), ("pressure", [-1], "rain"),
            ("wind", [], "storm"), ("humidity", [98], "fog"),
        ]:
            with self.subTest(kind=kind):
                before = original.model_copy(update={
                    "temperature_c": 5, "humidity_pct": 80, "wind_speed_ms": 1,
                    "pressure_hpa": 1000 if kind == "temperature" else 1013,
                    "weather_type_id": 3 if kind == "temperature" else 2,
                    "uv_index": 0.0, "visibility_km": 8.0,
                })
                rng = Mock(wraps=random.Random(42))
                rng.choice.side_effect = [kind, *choices]
                after = apply_weather_anomaly(before, rng, probability=1)
                self.assertTrue(after.is_anomaly)
                self.assertEqual(WEATHER_TYPES[after.weather_type_id], expected)
                self.assertLess(after.visibility_km, 8)
                self.assertGreater(after.uv_index, 0)
                self.assertEqual(after.dew_point_c,
                                 generate_dew_point(after.temperature_c, after.humidity_pct))
                self.assertEqual(after.timestamp, before.timestamp)

    def test_reproducibility(self):
        def sample(seed):
            return generate_batch(STATIONS, SUMMER, 32, interval=timedelta(minutes=5),
                                  anomaly_probability=0.5, seed=seed)
        self.assertEqual(sample(42), sample(42))
        self.assertNotEqual(sample(42), sample(43))
