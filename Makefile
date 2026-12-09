.PHONY: setup install test

setup:
	uv sync --locked
	uv run --locked pre-commit install

install:
	uv tool install --force --reinstall .

test:
	uv run python -m unittest discover -s tests
