"""Параметры генератора. Явные аргументы CLI имеют приоритет над окружением."""

import argparse
import math
import os
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv


DEFAULT_INTERVAL_SECONDS = 300
MAX_ATTEMPTS = 5  # Включая первую попытку.
BACKOFF_BASE_SECONDS = 0.5
BACKOFF_MAX_SECONDS = 4.0


@dataclass(frozen=True)
class GeneratorConfig:
    periods: int
    mode: str
    seed: int
    batch_size: int
    interval: timedelta
    delay_seconds: float


def measurement_interval(seconds: int | None = None) -> timedelta:
    """Общий шаг для CLI и вызовов генератора и загрузчика без явного шага."""
    if seconds is None:
        seconds = int(os.getenv("GENERATOR_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS))
    if seconds <= 0:
        raise ValueError("Интервал должен быть положительным")
    return timedelta(seconds=seconds)


def parse_config(station_count: int, argv: list[str] | None = None) -> GeneratorConfig:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
    parser = argparse.ArgumentParser(description="Генератор погодных данных")
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--total-records", type=int, help="Общее количество измерений")
    size.add_argument("--periods", type=int, help="Число периодов на станцию (24)")

    # argparse преобразует строковые значения из env только для пропущенных опций.
    parser.add_argument("--mode", default=os.getenv("GENERATOR_MODE", "batch"),
                        choices=("batch", "stream"), help="Конечная загрузка или непрерывный поток")
    parser.add_argument("--seed", type=int, default=os.getenv("GENERATOR_SEED", 42),
                        help="Начальное значение генератора случайных чисел")
    parser.add_argument("--batch-size", type=int, default=os.getenv("GENERATOR_BATCH_SIZE", 1000),
                        help="Количество периодов на станцию в пакете")
    parser.add_argument("--interval-seconds", type=int,
                        default=os.getenv("GENERATOR_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS),
                        help="Шаг времени измерений в секундах")
    parser.add_argument("--delay-seconds", type=float, default=os.getenv("GENERATOR_DELAY_SECONDS", 1.0),
                        help="Пауза между пакетами stream в секундах")
    args = parser.parse_args(argv)

    if args.mode not in ("batch", "stream"):
        parser.error("GENERATOR_MODE: допустимы только batch и stream")
    if args.mode == "stream" and (args.periods is not None or args.total_records is not None):
        parser.error("--periods и --total-records применимы только к batch")
    if station_count <= 0:
        parser.error("Список станций пуст")
    if args.total_records is not None:
        if args.total_records <= 0 or args.total_records % station_count:
            parser.error(f"--total-records должен быть положительным и делиться на {station_count}")
        periods = args.total_records // station_count
    else:
        periods = args.periods if args.periods is not None else 24
    if periods <= 0:
        parser.error("--periods должен быть больше нуля")
    if args.batch_size <= 0:
        parser.error("--batch-size должен быть больше нуля")
    if not math.isfinite(args.delay_seconds) or args.delay_seconds < 0:
        parser.error("--delay-seconds должен быть конечным неотрицательным числом")
    try:
        interval = measurement_interval(args.interval_seconds)
    except (ValueError, OverflowError):
        parser.error("--interval-seconds должен задавать допустимый положительный интервал")

    return GeneratorConfig(periods, args.mode, args.seed, args.batch_size, interval, args.delay_seconds)
