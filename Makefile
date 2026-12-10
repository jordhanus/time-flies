.PHONY: check data evaluate

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run pytest -q

data:
	uv run python -m time_flies.download
	uv run python -m time_flies.ingest

evaluate:
	uv run python -m time_flies.evaluate
