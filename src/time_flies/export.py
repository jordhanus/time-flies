"""Save the app's pages as static files, for GitHub Pages. Run `make report` first."""

import json
import shutil
from pathlib import Path

import pandas as pd

from time_flies.app import create_app
from time_flies.config import DATA_DIR, METER_TYPES
from time_flies.report import REPORT_PATH

SITE_DIR = DATA_DIR.parent / "site"
BASE_PATH = "/time-flies/"  # GitHub Pages serves a project under its repository name
REPO_URL = "https://github.com/jordhanus/time-flies"
PER_PROBLEM = 2


def pick_buildings(rows: list[dict]) -> list[str]:
    """The highest-ranked buildings for each kind of problem, so every kind can be opened."""
    taken: dict[str, int] = {}
    picked = []
    for row in rows:
        checks = [r["check"] for r in row["reasons"]]
        if any(taken.get(check, 0) < PER_PROBLEM for check in checks):
            picked.append(row["building_id"])
            for check in checks:
                taken[check] = taken.get(check, 0) + 1
    return picked


def export(report_path: Path = REPORT_PATH, out: Path = SITE_DIR) -> list[str]:
    """Render the list, some buildings and their recent days. Returns the buildings."""
    report = json.loads(report_path.read_text())
    days = pd.date_range(end=report["as_of"], periods=report["window_days"])
    buildings = pick_buildings(report["buildings"])

    app = create_app(report_path)
    app.config["SNAPSHOT"] = {
        "repo": REPO_URL,
        "buildings": set(buildings),
        "first_day": f"{days[0]:%Y-%m-%d}",
    }
    client = app.test_client()

    def save(path: str, name: str) -> bool:
        # base_url makes url_for put BASE_PATH in front of every link
        response = client.get(path, base_url=f"http://localhost{BASE_PATH}")
        if response.status_code == 404:
            return False  # the building has no such meter
        assert response.status_code == 200, (path, response.status_code)
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.data)
        return True

    shutil.rmtree(out, ignore_errors=True)
    save("/", "index.html")
    shutil.copytree(app.static_folder, out / "static")
    for building in buildings:
        assert save(f"/buildings/{building}", f"buildings/{building}/index.html")
        for meter in METER_TYPES:
            for day in days:
                path = f"buildings/{building}/{meter}/{day:%Y-%m-%d}"
                save(f"/{path}", path)  # no extension: history.js asks for exactly this
    return buildings


if __name__ == "__main__":
    print(f"{len(export())} buildings exported to {SITE_DIR}")
