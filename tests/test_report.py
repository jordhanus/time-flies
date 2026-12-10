import json

import numpy as np
import pandas as pd

from time_flies.app import create_app
from time_flies.report import quality_reason, rank


def meter(days: int = 90) -> pd.Series:
    index = pd.date_range("2017-01-01", periods=24 * days, freq="h")
    return pd.Series(10 + np.random.default_rng(0).uniform(0, 1, len(index)), index=index)


def test_only_recent_bad_hours_count():
    old_gap, new_gap = meter(), meter()
    old_gap.iloc[:200] = np.nan
    new_gap.iloc[-100:] = np.nan
    assert quality_reason(old_gap, "electricity") is None
    reason = quality_reason(new_gap, "electricity")
    assert reason["check"] == "missing" and "mostly missing" in reason["text"]
    assert len(reason["daily"]) == 30 and reason["daily"][-1] == 1.0


def test_rank_is_leaks_then_partly_bad_then_dead():
    reasons = {
        "dead": [{"kind": "quality", "share": 1.0}],
        "slightly_bad": [{"kind": "quality", "share": 0.1}],
        "mostly_bad": [{"kind": "quality", "share": 0.9}, {"kind": "quality", "share": 1.0}],
        "leaking": [{"kind": "leak", "share": 0.1}],
    }
    assert rank(reasons) == ["leaking", "mostly_bad", "slightly_bad", "dead"]


def test_page_and_api_serve_the_report(tmp_path):
    row = {
        "building_id": "A_office_B",
        "usage": "Office",
        "site_id": "A",
        "drift": "not checked",
        "reasons": [
            {
                "kind": "leak",
                "check": "leak",
                "meter": "water",
                "text": "water: <night flow>",
                "share": 0.5,
                "daily": [0.0] * 29 + [1.0],
            }
        ],
    }
    path = tmp_path / "attention.json"
    report = {"as_of": "2017-12-31", "window_days": 30, "meters_checked": 1, "buildings": [row]}
    report["possible_leaks"] = 1
    path.write_text(json.dumps(report))
    client = create_app(path).test_client()

    page = client.get("/")
    assert page.status_code == 200 and "water: &lt;night flow&gt;" in page.text
    assert "Possible leaks come first" in page.text
    assert 'title="31 Dec: 100%"' in page.text
    assert client.get("/api/buildings/A_office_B").json == row
    assert client.get("/api/buildings/nope").status_code == 404
    assert create_app(tmp_path / "absent.json").test_client().get("/").status_code == 503
