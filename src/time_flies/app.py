"""Serve the attention list as a page and as JSON. Run `make report` first."""

import json
from pathlib import Path

from flask import Flask, abort, render_template

from time_flies.report import REPORT_PATH


def create_app(report_path: Path = REPORT_PATH) -> Flask:
    app = Flask(__name__)

    def report() -> dict:
        if not report_path.exists():
            abort(503, "No report yet. Run `make report`.")
        return json.loads(report_path.read_text())

    @app.get("/")
    def page():
        return render_template("index.html", report=report())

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
