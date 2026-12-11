.PHONY: check data evaluate explore compare diagnose drift leak report serve demo site

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run pytest -q

data:
	uv run python -m time_flies.download
	uv run python -m time_flies.ingest

evaluate:
	uv run python -m time_flies.evaluate

compare:
	uv run python -m time_flies.compare

diagnose:
	uv run python -m time_flies.diagnose

drift:
	uv run python -m time_flies.evaluate_drift

leak:
	uv run python -m time_flies.evaluate_leak

explore:
	uv run python -m time_flies.explore

report:
	uv run python -m time_flies.report

serve:
	uv run python -m time_flies.app

demo: data report serve

site:
	uv run python -m time_flies.export
