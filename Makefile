.PHONY: install test

install:
	uv tool install --force --reinstall .

test:
	uv run python -m unittest discover -s tests
