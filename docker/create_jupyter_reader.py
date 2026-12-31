"""One-time provisioning for a running ClickHouse with the weather schema."""

import hashlib
import os
from pathlib import Path
import secrets
import subprocess


def create_reader(container, password):
    digest = hashlib.sha256(password.encode()).hexdigest()
    sql = f"""
        CREATE USER jupyter_reader IDENTIFIED WITH sha256_hash BY '{digest}'
            SETTINGS readonly = 1, max_threads = 2, max_memory_usage = 536870912;
        GRANT SELECT ON weather_analytics.Weather_Measurements TO jupyter_reader;
        GRANT SELECT ON weather_analytics.DIM_STATIONS TO jupyter_reader;
        GRANT SELECT ON weather_analytics.HOURLY_WEATHER_AGG TO jupyter_reader;
    """
    result = subprocess.run(
        ["docker", "exec", "-i", container, "clickhouse-client", "--multiquery"],
        input=sql.encode(), capture_output=True,
    )
    if result.returncode:
        # ClickHouse errors may echo the SQL, including the password hash.
        raise SystemExit(f"Reader setup failed (exit {result.returncode}). "
                         "Check container, user and grants before retrying.")


if __name__ == "__main__":
    path = Path(os.environ.get("JUPYTER_PASSWORD_FILE", ".env.jupyter"))
    password = secrets.token_urlsafe(32)
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        file.write(password)
    create_reader("weather-clickhouse", password)
