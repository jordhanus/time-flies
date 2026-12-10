import numpy as np
import pandas as pd

from time_flies import history
from time_flies.app import create_app


def readings(days: int = 10) -> pd.Series:
    index = pd.date_range("2017-01-01", periods=24 * days, freq="h")
    values = pd.Series(10 + np.random.default_rng(0).uniform(0, 1, len(index)), index=index)
    values.loc["2017-01-04"] = np.nan
    return values


def test_daily_history_and_a_break_in_the_line_for_a_missing_day():
    daily = history.daily_history(readings(), "electricity")
    assert len(daily) == 10 and daily.loc["2017-01-04", "flagged"] == 1.0
    drawn = history.chart(daily)
    assert drawn["line"].count("M") == 2
    assert drawn["hover"][3] == ["4 Jan 2017", None, None, None, 1.0]
    assert [cell["level"] for cell in drawn["cells"]] == [3]


def test_tiny_values_are_not_rounded_to_zero():
    index = pd.date_range("2017-01-01", periods=24, freq="h")
    daily = history.daily_history(pd.Series(0.0002, index=index), "electricity")
    assert history.chart(daily)["hover"][0][1] == 0.0002


def test_building_page(tmp_path, monkeypatch):
    values = readings()
    long = pd.DataFrame({"building_id": "a", "ts_local": values.index, "value": values.to_numpy()})
    long.to_parquet(tmp_path / "electricity.parquet", index=False)
    long.iloc[:0].to_parquet(tmp_path / "water.parquet", index=False)
    monkeypatch.setattr(history, "CLEAN_DIR", tmp_path)
    report = tmp_path / "attention.json"
    report.write_text('{"buildings": []}')
    client = create_app(report).test_client()

    page = client.get("/buildings/a")
    assert page.status_code == 200 and "Electricity, per day" in page.text
    assert "Water, per day" not in page.text
    assert client.get("/buildings/nobody").status_code == 404
