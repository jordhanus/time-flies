"""Fetch the source CSVs. They are Git LFS objects, so we use GitHub's media host."""

from urllib.request import urlretrieve

from time_flies.config import METER_TYPES, RAW_DIR

BASE_URL = (
    "https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/data"
)
FILES = ["metadata/metadata.csv", "weather/weather.csv"] + [
    f"meters/raw/{meter}.csv" for meter in METER_TYPES
]


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for path in FILES:
        target = RAW_DIR / path.rsplit("/", 1)[-1]
        if target.exists():
            print(f"have {target.name}")
            continue
        partial = target.with_suffix(".part")
        urlretrieve(f"{BASE_URL}/{path}", partial)
        partial.rename(target)
        print(f"downloaded {target.name}")


if __name__ == "__main__":
    main()
