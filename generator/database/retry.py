"""Повторы операций ClickHouse. Неизвестный результат INSERT не повторяем."""

import logging
import random
from threading import Event

from clickhouse_connect.driver.exceptions import DatabaseError, OperationalError
from urllib3.exceptions import ConnectTimeoutError, MaxRetryError

from generator.config import BACKOFF_BASE_SECONDS, BACKOFF_MAX_SECONDS, MAX_ATTEMPTS

log = logging.getLogger(__name__)


class Stopped(Exception):
    """Остановка между попытками."""


def before_send(exc: Exception) -> bool:
    # У драйвера ошибка установления соединения обёрнута в OperationalError.
    cause = exc.__cause__ if isinstance(exc, OperationalError) else exc
    if isinstance(cause, MaxRetryError):
        cause = cause.reason
    return isinstance(cause, (ConnectionRefusedError, ConnectTimeoutError))


def transient(exc: Exception) -> bool:
    if isinstance(exc, DatabaseError) and getattr(exc, "code", None) is not None:
        # TIMEOUT_EXCEEDED, TOO_MANY_SIMULTANEOUS_QUERIES, SOCKET_TIMEOUT, NETWORK_ERROR.
        return exc.code in {159, 202, 209, 210}
    return isinstance(exc, (ConnectionError, TimeoutError, OperationalError)) or before_send(exc)


def retry(operation, stop: Event, label: str, *, retry_if=transient):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        if stop.is_set():
            raise Stopped
        try:
            return operation()
        except Exception as exc:
            if not retry_if(exc) or attempt == MAX_ATTEMPTS:
                log.error("%s: попытка %d/%d, %s. Повторов больше нет",
                          label, attempt, MAX_ATTEMPTS, type(exc).__name__)
                raise
            cap = min(BACKOFF_MAX_SECONDS, BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
            delay = random.uniform(cap / 2, cap)
            log.warning("%s: попытка %d/%d, %s. Повтор через %.2f с",
                        label, attempt, MAX_ATTEMPTS, type(exc).__name__, delay)
            if stop.wait(delay):
                raise Stopped from exc
