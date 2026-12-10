import pandas as pd

from time_flies.ingest import to_buildings, to_long, to_weather
from time_flies.store import join_weather


def test_join_keeps_every_reading_even_without_weather():
    stamps = ["2016-01-01 00:00", "2016-01-01 01:00", "2016-01-01 02:00"]
    readings = to_long(pd.DataFrame({"timestamp": stamps, "A_x": [1.0, 2.0, 3.0]}), "water")
    buildings = to_buildings(
        pd.DataFrame(
            {
                "building_id": ["A_x"],
                "site_id": ["A"],
                "primaryspaceusage": ["Office"],
                "sqm": [100.0],
                "timezone": ["US/Eastern"],
            }
        )
    )
    weather = to_weather(
        pd.DataFrame(
            {"timestamp": [stamps[0], stamps[2]], "site_id": "A", "airTemperature": [5.0, 7.0]}
        )
    )
    joined = join_weather(readings, buildings, weather)
    assert len(joined) == 3
    assert joined["temperature"].isna().tolist() == [False, True, False]
