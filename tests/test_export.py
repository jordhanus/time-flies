import json

import numpy as np
import pandas as pd

from time_flies import history
from time_flies.export import export, pick_buildings


def row(name: str, check: str) -> dict:
    reason = {"kind": "quality", "check": check, "meter": "electricity", "share": 0.5}
    return {
        "building_id": name,
        "usage": "Office",
        "site_id": "A",
        "drift": "not checked",
        "reasons": [{**reason, "daily": [0.0, 1.0]}],
    }


def test_two_buildings_per_problem():
    rows = [row("a", "spike"), row("b", "spike"), row("c", "spike"), row("d", "missing")]
    assert pick_buildings(rows) == ["a", "b", "d"]


def test_export_has_no_links_to_missing_pages(tmp_path, monkeypatch):
    index = pd.date_range("2017-01-01", periods=24 * 10, freq="h")
    values = 10 + np.random.default_rng(0).uniform(0, 1, len(index))
    long = pd.concat(
        pd.DataFrame({"building_id": name, "ts_local": index, "value": values}) for name in "abc"
    )
    long.to_parquet(tmp_path / "electricity.parquet", index=False)
    long.iloc[:0].to_parquet(tmp_path / "water.parquet", index=False)
    monkeypatch.setattr(history, "CLEAN_DIR", tmp_path)
    report = {"as_of": "2017-01-10", "window_days": 2, "meters_checked": 3, "possible_leaks": 0}
    report["buildings"] = [row(name, "spike") for name in "abc"]
    path = tmp_path / "attention.json"
    path.write_text(json.dumps(report))

    out = tmp_path / "site"
    assert export(path, out) == ["a", "b"]

    front = (out / "index.html").read_text()
    assert 'href="/time-flies/buildings/a"' in front
    assert "/time-flies/buildings/c" not in front
    assert 'href="/time-flies/static/style.css"' in front and (out / "static/style.css").exists()
    assert 'min="2017-01-09"' in (out / "buildings/a/index.html").read_text()
    days = sorted(p.name for p in (out / "buildings/a/electricity").iterdir())
    assert days == ["2017-01-09", "2017-01-10"]
    assert not (out / "buildings/a/water").exists()
