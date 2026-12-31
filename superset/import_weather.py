"""Install the credential-free Superset 6.1 export using the local connection."""

import json
import os
from pathlib import Path

import yaml
from flask import g
from sqlalchemy.engine import make_url
from superset.app import create_app


def install(folder, *, upgrade=False):
    from superset import db, security_manager
    from superset.charts.schemas import ImportV1ChartSchema
    from superset.commands.chart.importers.v1.utils import import_chart
    from superset.commands.dashboard.importers.v1.utils import import_dashboard, update_id_refs
    from superset.commands.dataset.importers.v1.utils import import_dataset
    from superset.commands.utils import update_chart_config_dataset
    from superset.dashboards.schemas import ImportV1DashboardSchema
    from superset.datasets.schemas import ImportV1DatasetSchema
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice
    from superset.connectors.sqla.models import SqlaTable

    def read(group, schema):
        return [schema.load(yaml.safe_load(path.read_text(encoding="utf-8")))
                for path in sorted((folder / group).rglob("*.yaml"))]

    g.user = security_manager.find_user(username=os.environ.get("SUPERSET_ADMIN_USERNAME", "admin"))
    if not g.user or not security_manager.is_admin():
        raise RuntimeError("Superset administrator required")
    dashboard, = read("dashboards", ImportV1DashboardSchema())
    current = db.session.query(Dashboard).filter_by(uuid=dashboard["uuid"]).first()
    if current and not upgrade:
        print("Weather dashboard already installed. No metadata changes.")
        return

    matches = []
    for database in db.session.query(Database):
        if database.sqlalchemy_uri.startswith("clickhouse"):
            url = make_url(database.sqlalchemy_uri)
            if (url.host, url.port or 8123, url.database) == ("clickhouse", 8123, "weather_analytics"):
                matches.append(database)
    if len(matches) != 1:
        raise RuntimeError("Expected one local weather connection")

    datasets = {}
    for config in read("datasets", ImportV1DatasetSchema()):
        config["database_id"] = matches[0].id
        dataset = import_dataset(config, overwrite=upgrade and bool(config.get("sql")))
        if dataset.database_id != matches[0].id:
            raise RuntimeError("Dataset UUID belongs to a different connection")
        datasets[str(dataset.uuid)] = dict(datasource_id=dataset.id,
                                           datasource_type=dataset.datasource_type,
                                           datasource_name=dataset.table_name)

    charts = {}
    for config in read("charts", ImportV1ChartSchema()):
        source = datasets[str(config["dataset_uuid"])]
        config = update_chart_config_dataset(config, source)
        previous = db.session.query(Slice).filter_by(uuid=config["uuid"]).first()
        chart = import_chart(config, overwrite=upgrade)
        if not previous or upgrade:
            params = json.loads(chart.params)
            params["slice_id"] = chart.id
            params.pop("dashboards", None)
            chart.params = json.dumps(params)
            chart.query_context = None
        if chart.datasource_id != source["datasource_id"]:
            raise RuntimeError("Chart UUID belongs to a different dataset")
        charts[str(chart.uuid)] = chart

    ids = {key: chart.id for key, chart in charts.items()}
    dashboard = update_id_refs(dashboard, ids, datasets)
    if current and any(str(c.uuid) not in charts for c in current.slices):
        raise RuntimeError("Existing dashboard has extra charts")
    item = import_dashboard(dashboard, overwrite=upgrade)
    item.slices = list(charts.values())
    db.session.commit()
    print(f"Installed {len(charts)} charts for dashboard {item.id}")


if __name__ == "__main__":
    with create_app().test_request_context():
        install(Path(__file__).with_name("weather"))

