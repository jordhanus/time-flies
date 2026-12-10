from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
METER_TYPES = ("electricity", "water")
DOCS_DIR = DATA_DIR.parent / "docs"
