"""Generate a local secret, or provision and verify the reader inside superset-init."""

import argparse
import hashlib
import logging
import os
from pathlib import Path
import secrets
import sys


TABLES = ("Weather_Measurements", "DIM_STATIONS", "HOURLY_WEATHER_AGG")


def provision():
    import clickhouse_connect

    password = Path("/run/secrets/jupyter_password").read_text().rstrip("\n")
    if not password:
        sys.exit("Empty Jupyter reader password.")
    target = dict(host=os.environ["CLICKHOUSE_HOST"], port=int(os.environ["CLICKHOUSE_PORT"]),
                  database="weather_analytics")
    with clickhouse_connect.get_client(**target, username=os.environ["CLICKHOUSE_USER"],
                                       password=os.environ["CLICKHOUSE_PASSWORD"]) as admin:
        if not admin.query("SELECT name FROM system.users WHERE name='jupyter_reader'").result_rows:
            digest = hashlib.sha256(password.encode()).hexdigest()
            admin.command(f"CREATE USER jupyter_reader IDENTIFIED WITH sha256_hash BY '{digest}' "
                          "SETTINGS readonly = 1, max_threads = 2, max_memory_usage = 536870912")
            for table in TABLES:
                admin.command(f"GRANT SELECT ON weather_analytics.{table} TO jupyter_reader")
        grants = {row[0] for row in admin.query("SHOW GRANTS FOR jupyter_reader").result_rows}
        if grants != {f"GRANT SELECT ON weather_analytics.{t} TO jupyter_reader" for t in TABLES}:
            sys.exit("Unexpected reader privileges. Review manually.")

    with clickhouse_connect.get_client(**target, username="jupyter_reader", password=password) as reader:
        if reader.query("SELECT getSetting('readonly')").first_row[0] != 1:
            sys.exit("Reader is not read-only. Review manually.")
        for table in TABLES:
            reader.query(f"SELECT * FROM {table} LIMIT 0")
    print("Jupyter reader verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provision", action="store_true")
    if parser.parse_args().provision:
        logging.disable(logging.CRITICAL)
        try:
            provision()
        except Exception as exc:
            sys.exit(f"Reader setup failed ({type(exc).__name__}). Check secret and grants.")
        sys.exit(0)
    path = Path(os.environ.get("JUPYTER_PASSWORD_FILE", ".env.jupyter"))
    if path.exists():
        sys.exit("Existing Jupyter secret left unchanged.")
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        file.write(secrets.token_urlsafe(32))
