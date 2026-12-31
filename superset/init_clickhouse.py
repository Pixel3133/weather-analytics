"""Register the weather database once, using Superset's password storage."""

import logging
import os
import sys
import time

from sqlalchemy.engine import URL, make_url
from superset.app import create_app


NAME = "Weather Analytics"


def register():
    from superset import db
    from superset.models.core import Database

    host = os.environ["CLICKHOUSE_HOST"]
    port = int(os.environ["CLICKHOUSE_PORT"])
    schema = os.environ["CLICKHOUSE_DATABASE"]
    existing = None
    for database in db.session.query(Database).all():
        url = make_url(database.sqlalchemy_uri)
        if (url.get_backend_name() in {"clickhousedb", "clickhouse"}
                and (url.host, url.port or 8123, url.database) == (host, port, schema)):
            existing = database
            break
        if database.database_name == NAME:
            sys.exit("Weather Analytics points to another target. Check it manually.")

    if existing is None:
        if not os.environ.get("CLICKHOUSE_PASSWORD"):
            sys.exit("Missing CLICKHOUSE_PASSWORD.")
        url = URL.create(
            "clickhousedb+connect", username=os.environ["CLICKHOUSE_USER"],
            password=os.environ["CLICKHOUSE_PASSWORD"], host=host, port=port,
            database=schema,
        )
        database = Database(database_name=NAME, expose_in_sqllab=True, allow_dml=False)
        database.set_sqlalchemy_uri(url.render_as_string(hide_password=False))
    else:
        database = existing

    for attempt in range(1, 4):
        try:
            with database.get_sqla_engine() as engine, engine.connect() as conn:
                if conn.exec_driver_sql("SELECT currentDatabase()").scalar() != schema:
                    sys.exit("Unexpected ClickHouse database.")
            break
        except Exception as exc:
            # Driver messages may contain credentials. Report only the error class.
            print(f"ClickHouse check {attempt}/3 failed ({type(exc).__name__})",
                  file=sys.stderr, flush=True)
            if attempt == 3:
                sys.exit("Check ClickHouse availability and credentials, then rerun superset-init.")
            time.sleep(2 ** attempt)

    if existing is None:
        db.session.add(database)
        db.session.commit()
        print("ClickHouse connection created.")
    else:
        print("Existing ClickHouse connection verified and left unchanged.")


if __name__ == "__main__":
    try:
        with create_app().app_context():
            logging.disable(logging.CRITICAL)
            register()
    except Exception as exc:
        sys.exit(f"ClickHouse initialization failed ({type(exc).__name__}).")
