import logging
import os
from pathlib import Path
import random
import signal
from threading import Event

from generator.config import GeneratorConfig, parse_config
from generator.database.client import get_clickhouse_client
from generator.database.loader import StationMismatch, batch_matches, insert_measurements, next_position
from generator.database.retry import Stopped, before_send, retry, transient
from generator.generators.batch import generate_batch
from generator.generators.catalog import STATIONS

log = logging.getLogger(__name__)


class UnconfirmedInsert(RuntimeError):
    """Продолжать запись без проверки состояния базы небезопасно."""


def deliver(client, batch, stop):
    try:
        # Повторяется только сбой установки соединения до передачи запроса.
        return retry(lambda: insert_measurements(client, batch), stop, "INSERT",
                     retry_if=before_send)
    except Exception as exc:
        if before_send(exc) or not transient(exc):
            raise
        log.warning("Нет подтверждения INSERT для ID %d–%d. Сверяем RAW без повторной записи",
                    batch[0].measurement_id, batch[-1].measurement_id)
        try:
            matched = retry(lambda: batch_matches(client, batch), stop, "Сверка RAW")
        except Exception as check_error:
            raise UnconfirmedInsert from check_error
        if not matched:
            raise UnconfirmedInsert from exc
        log.warning("RAW содержит весь пакет. INSERT не повторяем. Проверьте MV отдельно")
        return len(batch)


def generate(client, config: GeneratorConfig, stop: Event):
    station_ids = {station.station_id for station in STATIONS}
    next_id, start = retry(
        lambda: next_position(client, station_ids, config.interval), stop, "Чтение позиции"
    )
    streaming = config.mode == "stream"
    rng = random.Random(config.seed) if streaming else None
    remaining = config.periods
    number = 0
    log.info("Режим %s, первый ID %d, начало %s, шаг %s",
             config.mode, next_id, start, config.interval)
    while not stop.is_set() and (streaming or remaining > 0):
        periods = config.batch_size if streaming else min(config.batch_size, remaining)
        batch = generate_batch(
            stations=STATIONS, start=start, periods=periods, interval=config.interval,
            measurement_id_start=next_id, rng=rng,
            seed=None if streaming else config.seed + number,
        )
        if stop.is_set():
            break
        inserted = deliver(client, batch, stop)
        del batch
        number += 1
        next_id += inserted
        start += config.interval * periods
        log.info("Пакет %d: подтверждено %d измерений, последний ID %d",
                 number, inserted, next_id - 1)
        if not streaming:
            remaining -= periods
        elif stop.wait(config.delay_seconds):
            break


def run(config: GeneratorConfig, stop: Event) -> int:
    try:
        client = retry(get_clickhouse_client, stop, "Подключение")
        try:
            # Контролируем транспортные повторы генератора на уровне приложения.
            client.http_retries = 0
            client.query_retries = 0
            generate(client, config, stop)
        finally:
            client.close()
    except Stopped:
        pass
    except StationMismatch as exc:
        log.error("%s", exc)
        return 1
    except UnconfirmedInsert:
        log.error("Результат INSERT не подтверждён. Перед перезапуском проверьте RAW и MV")
        return 1
    except Exception as exc:
        log.error("Генерация прервана: %s", type(exc).__name__)
        return 1
    log.info("Генератор остановлен по сигналу" if stop.is_set() else "Генерация завершена")
    return 0


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = parse_config(len(STATIONS))
    stop = Event()

    def request_stop(signum, frame):
        stop.set()

    signals = [signal.SIGINT, signal.SIGTERM]
    if hasattr(signal, "SIGBREAK"):
        signals.append(signal.SIGBREAK)
    previous = {sig: signal.signal(sig, request_stop) for sig in signals}
    try:
        # mkdir is exclusive across Compose containers and local CLI processes.
        root = Path(os.getenv("GENERATOR_LOCK_DIR", Path(__file__).resolve().parents[1] / ".generator-lock"))
        root.mkdir(parents=True, exist_ok=True)
        lock = root / "writer"
        try:
            lock.mkdir()
        except FileExistsError:
            log.error("Блокировка writer занята. Проверьте генератор и состояние RAW/MV")
            return 1
        try:
            return run(config, stop)
        finally:
            lock.rmdir()
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    raise SystemExit(main())
