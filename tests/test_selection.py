import pandas as pd

from time_flies import selection


def test_load_wide_has_one_alphabetical_column_per_meter(tmp_path, monkeypatch):
    stamps = pd.date_range("2016-01-01", periods=2, freq="h")
    long = pd.DataFrame(
        {"building_id": ["b", "b", "a", "a"], "ts_local": [*stamps, *stamps], "value": range(4)}
    )
    long.to_parquet(tmp_path / "water.parquet", index=False)
    monkeypatch.setattr(selection, "CLEAN_DIR", tmp_path)

    wide = selection.load_wide("water")

    assert list(wide.columns) == ["a", "b"]
    assert wide["a"].tolist() == [2, 3]
