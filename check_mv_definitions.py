"""Compare live MV targets and normalized SELECTs with the five init scripts."""
from pathlib import Path
import re

from weather_checks import report, run

INIT = Path(__file__).resolve().parent / "clickhouse" / "init"
VIEWS = ("HOURLY_WEATHER", "UV_ANALYTICS", "VISIBILITY_ANALYTICS",
         "DEW_POINT_ANALYTICS", "WEATHER_ANOMALIES")


def definitions(query):
    ok = True
    for number, name in enumerate(VIEWS, start=5):
        view = f"MV_{name}"
        path = INIT / f"{number:02}_create_{view.lower()}.sql"
        ddl = path.read_text(encoding="utf-8")
        match = re.search(
            rf"CREATE MATERIALIZED VIEW IF NOT EXISTS weather_analytics\.{view}\s+"
            rf"TO weather_analytics\.{name}_AGG\s+AS\s+(SELECT .+);\s*$",
            ddl.replace("\n", " "), re.DOTALL,
        )
        if not match:
            ok &= report(view, False, invalid_reference=path.name)
            continue
        # The reference SQL is passed as string data to the formatter, never executed.
        reference = match[1].encode().hex()
        rows = query(f"""
            SELECT engine,
                   position(create_table_query, ' TO weather_analytics.{name}_AGG ') > 0 AS target_ok,
                   formatQuerySingleLineOrNull(as_select) =
                       formatQuerySingleLine(unhex('{reference}')) AS select_ok
            FROM system.tables
            WHERE database = currentDatabase() AND name = '{view}'
        """)
        if not rows:
            ok &= report(view, False, missing=True)
            continue
        row, = rows
        valid = row["engine"] == "MaterializedView" and row["target_ok"] and row["select_ok"]
        ok &= report(view, bool(valid), **row)
    return ok


if __name__ == "__main__":
    raise SystemExit(run(definitions))
