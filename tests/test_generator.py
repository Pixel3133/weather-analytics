"""Offline: python -B -m unittest discover -s tests -v"""

import io
import json
import os
import signal
import struct
import unittest
import weakref
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from clickhouse_connect.driver.exceptions import DatabaseError, OperationalError
from clickhouse_connect.driver.httpclient import HttpClient
from urllib3.exceptions import NewConnectionError

from generator import main
from generator.config import BACKOFF_MAX_SECONDS, MAX_ATTEMPTS, parse_config
from generator.database.loader import EMPTY_START, insert_measurements
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS


LAST = datetime(2030, 4, 20, 6, 35, tzinfo=timezone.utc)
POSITION = [(n, 350000 * n, LAST, 350000) for n in (1, 2, 3)]


def result(rows):
    return SimpleNamespace(result_rows=rows)


def payload(call):
    return [json.loads(line) for line in call.kwargs["data"].splitlines()]


def stored(row):
    # ClickHouse stores each meteorological reading as Float32.
    return tuple(struct.unpack("f", struct.pack("f", v))[0] if isinstance(v, float)
                 else v for v in row)


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        os.environ["GENERATOR_LOCK_DIR"] = self.enterContext(TemporaryDirectory())
        self.enterContext(patch("generator.config.load_dotenv"))
        self.enterContext(patch("clickhouse_connect.get_client", side_effect=AssertionError))
        self.client = Mock()
        self.client.query.return_value = result(POSITION)
        self.connect = self.enterContext(patch.object(main, "get_clickhouse_client",
                                                    return_value=self.client))
        self.stop = Event()
        self.stop.wait = Mock(return_value=False)
        self.config = parse_config(3, ["--periods", "2"])

    def run_config(self, expected=0):
        self.assertEqual(main.run(self.config, self.stop), expected)
        self.client.close.assert_called_once_with()

    def test_writer_lock_before_connect_and_release(self):
        lock = Path(os.environ["GENERATOR_LOCK_DIR"]) / "writer"
        lock.mkdir()
        with patch("sys.argv", ["generator", "--periods", "1"]), patch("logging.basicConfig"):
            self.assertEqual(main.main(), 1)
            self.connect.assert_not_called()
            self.assertTrue(lock.is_dir())
            lock.rmdir()
            self.assertEqual(main.main(), 0)
            self.assertFalse(lock.exists())
            self.client.command.assert_called_once()

    def test_batch_legacy_args_partial_and_seed(self):
        self.config = parse_config(3, "--total-records 15 --batch-size 3 --seed 7".split())
        self.run_config()
        batches = list(map(payload, self.client.command.call_args_list))
        self.assertEqual(list(map(len, batches)), [9, 6])
        self.assertEqual([r[0] for b in batches for r in b], list(range(1050001, 1050016)))
        for i, batch in enumerate(batches):
            expected = generate_batch(STATIONS, LAST + timedelta(minutes=5 + 15*i),
                                      len(batch)//3, seed=7+i)
            self.assertEqual([r[4] for r in batch], [m.temperature_c for m in expected])
        self.stop.wait.assert_not_called()

    def test_modes(self):
        os.environ["GENERATOR_MODE"] = "stream"
        self.assertEqual(parse_config(3, []).mode, "stream")
        self.assertEqual(parse_config(3, ["--mode", "batch"]).mode, "batch")
        for size in ("--total-records", "--periods"):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                parse_config(3, [size, "3"])
        self.connect.assert_not_called()

    def test_stream_restart_position_rng_and_delay(self):
        self.config = parse_config(3, "--mode stream --batch-size 2 --delay-seconds 0.25".split())
        def collect():
            self.stop.wait.side_effect = [False, False, True]
            self.run_config()
            self.assertEqual([c.args[0] for c in self.stop.wait.call_args_list], [0.25]*3)
            return [r for c in self.client.command.call_args_list for r in payload(c)]
        rows = collect()
        self.assertEqual([r[0] for r in rows], list(range(1050001, 1050019)))
        for station in (1, 2, 3):
            times = [r[1] for r in rows if r[2] == station]
            self.assertEqual(times, [(LAST + timedelta(minutes=5*i)).strftime("%Y-%m-%d %H:%M:%S.000")
                                     for i in range(1, 7)])
        self.assertNotEqual([r[8] for r in rows[:6]], [r[8] for r in rows[6:12]])
        self.client.reset_mock()
        self.stop.wait.reset_mock()
        self.assertEqual(collect(), rows)

    def test_empty_uses_fixed_epoch_and_custom_interval(self):
        self.client.query.return_value = result([])
        self.config = parse_config(3, "--mode stream --batch-size 2 --interval-seconds 60".split())
        self.stop.wait.return_value = True
        self.run_config()
        first, second = payload(self.client.command.call_args)[:2]
        self.assertEqual(first[0], 1)
        self.assertEqual(first[1], EMPTY_START.strftime("%Y-%m-%d %H:%M:%S.000"))
        self.assertEqual(second[1], "2026-12-22 00:01:00.000")

    def test_unsynchronized_stations(self):
        self.client.query.return_value = result(POSITION[:-1])
        self.run_config(1)
        self.client.command.assert_not_called()

    def test_transient_connect_and_read(self):
        self.connect.side_effect = [OperationalError(), self.client]
        self.client.query.side_effect = [TimeoutError(), result(POSITION)]
        self.run_config()
        self.assertEqual(self.stop.wait.call_count, 2)
        self.client.command.assert_called_once()

    def test_retry_connect_before_send_only(self):
        error = OperationalError()
        error.__cause__ = NewConnectionError(None, "offline")
        self.client.command.side_effect = [error, None]
        self.run_config()
        first, second = self.client.command.call_args_list
        self.assertEqual(first, second)
        self.client.query.assert_called_once()

    def test_driver_disables_insert_replay(self):
        # Exercise the installed driver's real command classifier without opening a socket.
        client = object.__new__(HttpClient)
        client._backend = Mock()
        client._backend.execute_command.side_effect = TimeoutError()
        client.database = "weather_analytics"
        client.server_tz = timezone.utc
        client._validate_settings = lambda settings: settings
        batch = generate_batch(STATIONS, EMPTY_START, 2, seed=42)
        with self.assertRaises(TimeoutError):
            insert_measurements(client, batch)
        client._backend.execute_command.assert_called_once()
        runtime = client._backend.execute_command.call_args.args[4]
        self.assertFalse(runtime.retryable)
        self.assertEqual(runtime.retries, 0)

    def test_stream_stop_between_batches(self):
        self.config = parse_config(3, "--mode stream --batch-size 1 --delay-seconds 60".split())
        def interrupt(delay):
            self.assertEqual(delay, 60)
            self.stop.set()
            return True
        self.stop.wait.side_effect = interrupt
        self.run_config()
        self.client.command.assert_called_once()

    def test_stream_does_not_retain_previous_measurements(self):
        self.config = parse_config(3, "--mode stream --batch-size 1".split())
        refs = []
        def capture(**kwargs):
            batch = generate_batch(**kwargs)
            refs.append(weakref.ref(batch[0]))
            return batch
        self.stop.wait.side_effect = lambda delay: len(refs) >= 100
        with patch.object(main, "generate_batch", new=capture):
            self.run_config()
        self.assertEqual(self.client.command.call_count, 100)
        self.assertTrue(all(ref() is None for ref in refs))

    def test_exhausted_inserts(self):
        self.client.command.side_effect = ConnectionRefusedError()
        self.run_config(1)
        self.assertEqual(self.client.command.call_count, MAX_ATTEMPTS)
        self.assertEqual(self.stop.wait.call_count, MAX_ATTEMPTS - 1)
        self.client.query.assert_called_once()

    def test_exhausted_backoff(self):
        self.connect.side_effect = ConnectionRefusedError()
        with patch("generator.database.retry.random.uniform", side_effect=lambda a, b: b):
            self.assertEqual(main.run(self.config, self.stop), 1)
        self.assertEqual(self.connect.call_count, MAX_ATTEMPTS)
        delays = [c.args[0] for c in self.stop.wait.call_args_list]
        self.assertEqual(delays, [0.5, 1, 2, 4])
        self.assertLessEqual(max(delays), BACKOFF_MAX_SECONDS)
        self.client.command.assert_not_called()

    def test_permanent_insert_error(self):
        self.client.command.side_effect = DatabaseError("invalid column", code=47)
        self.run_config(1)
        self.client.command.assert_called_once()
        self.stop.wait.assert_not_called()

    def test_ambiguous_insert(self):
        for state in ("complete", "empty", "partial", "duplicate", "conflict", "unavailable"):
            with self.subTest(state=state):
                self.client.reset_mock()
                def read(sql, **kwargs):
                    if "GROUP BY" in sql:
                        return result(POSITION)
                    rows = list(map(stored, payload(self.client.command.call_args)))
                    if state == "unavailable":
                        raise TimeoutError
                    if state == "empty":
                        rows.clear()
                    if state == "partial":
                        rows.pop()
                    if state == "duplicate":
                        rows.append(rows[0])
                    if state == "conflict":
                        rows[0] = (*rows[0][:-1], 999.0)
                    return result(rows)
                self.client.query.side_effect = read
                self.client.command.side_effect = TimeoutError()
                self.run_config(0 if state == "complete" else 1)
                self.client.command.assert_called_once()

    def test_stop_in_backoff(self):
        self.client.command.side_effect = ConnectionRefusedError()
        self.stop.wait.return_value = True
        self.run_config()
        self.client.command.assert_called_once()

    def test_stop_during_generation(self):
        def stop_now(**kwargs):
            self.stop.set()
            return generate_batch(**kwargs)
        with patch.object(main, "generate_batch", side_effect=stop_now):
            self.run_config()
        self.client.command.assert_not_called()

    def test_signals_during_insert(self):
        for sig in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(sig=sig):
                self.client.reset_mock()
                original = signal.getsignal(sig)
                def stop_now(*args, **kwargs):
                    signal.getsignal(sig)(sig, None)
                self.client.command.side_effect = stop_now
                with patch("sys.argv", ["generator", "--mode", "stream", "--batch-size", "1"]), \
                     patch("logging.basicConfig"):
                    self.assertEqual(main.main(), 0)
                self.assertEqual(signal.getsignal(sig), original)
                self.client.command.assert_called_once()
                self.client.close.assert_called_once()
