
import os

import clickhouse_connect
from dotenv import load_dotenv


def get_clickhouse_client():
    """Создаёт и возвращает подключение к ClickHouse."""

    load_dotenv()

    required_variables = [
        "CLICKHOUSE_HOST",
        "CLICKHOUSE_PORT",
        "CLICKHOUSE_USER",
        "CLICKHOUSE_PASSWORD",
        "CLICKHOUSE_DATABASE",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise RuntimeError(
            f"Отсутствуют переменные окружения: {', '.join(missing_variables)}"
        )

    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST"),
        port=int(os.getenv("CLICKHOUSE_PORT")),
        username=os.getenv("CLICKHOUSE_USER"),
        password=os.getenv("CLICKHOUSE_PASSWORD"),
        database=os.getenv("CLICKHOUSE_DATABASE"),
        connect_timeout=10,
        send_receive_timeout=30,
    )
