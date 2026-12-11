"""Serve the attention list as a page and as JSON. Run `make report` first."""

import json
from collections import Counter
from pathlib import Path

import pandas as pd
from flask import Flask, abort, render_template
from werkzeug.routing import BaseConverter, ValidationError

from time_flies.config import METER_TYPES
from time_flies.history import building_charts, day_detail, load_values
from time_flies.report import REPORT_PATH

LABELS = {
    "leak": "Possible leak",
    "daily_resolution": "One value all day",
    "missing": "Missing data",
    "spike": "Spikes",
    "flatline": "Stuck reading",
    "dropout": "Dropouts to zero",
    "negative": "Negative values",
}


def page_context(report: dict) -> dict:
    """What the page shows beyond the report itself."""
    counts = Counter(r["check"] for row in report["buildings"] for r in row["reasons"])
    days = pd.date_range(end=report["as_of"], periods=report["window_days"])
    return {
        "report": report,
        "labels": LABELS,
        "counts": counts.most_common(),
        "days": [f"{day.day} {day:%b}" for day in days],
    }


class DateConverter(BaseConverter):
    regex = r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])"

    def to_python(self, value: str) -> pd.Timestamp:
        try:
            return pd.Timestamp(value)
        except ValueError:  # 31 February and the like
            raise ValidationError from None


def create_app(report_path: Path = REPORT_PATH) -> Flask:
    app = Flask(__name__)
    app.url_map.converters["date"] = DateConverter
    app.config["SNAPSHOT"] = None  # set by export.py

    def report() -> dict:
        if not report_path.exists():
            abort(503, "No report yet. Run `make report`.")
        return json.loads(report_path.read_text())

    @app.get("/")
    def page():
        return render_template("index.html", **page_context(report()))

    @app.get("/buildings/<building_id>")
    def detail(building_id: str):
        charts = building_charts(building_id)
        if not charts:
            abort(404, "No meter data for this building.")
        row = next((r for r in report()["buildings"] if r["building_id"] == building_id), None)
        return render_template(
            "building.html", building_id=building_id, row=row, charts=charts, labels=LABELS
        )

    @app.get("/buildings/<building_id>/<meter_type>/<date:day>")
    def day_view(building_id: str, meter_type: str, day: pd.Timestamp):
        values = load_values(building_id, meter_type) if meter_type in METER_TYPES else None
        detail = None if values is None else day_detail(values, meter_type, day)
        if detail is None:
            abort(404, "No data for that day.")
        return render_template("day.html", meter=meter_type, day=detail, labels=LABELS)

    @app.get("/api/buildings")
    def buildings():
        return report()

    @app.get("/api/buildings/<building_id>")
    def building(building_id: str):
        for row in report()["buildings"]:
            if row["building_id"] == building_id:
                return row
        abort(404, "Not on the attention list.")

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
