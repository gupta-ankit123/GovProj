.DEFAULT_GOAL := help
VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help venv install acquire bronze transform site run test lint clean metabase-up metabase-down

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

venv: ## Create the virtual environment
	python3 -m venv $(VENV)

install: venv ## Install the package (with dbt + dev extras)
	$(PIP) install -U pip
	$(PIP) install -e ".[transform,dev]"

acquire: ## Download/refresh source data into the bronze landing area
	$(PY) -m govproj.cli acquire

bronze: ## Load landed files into the DuckDB lakehouse (bronze)
	$(PY) -m govproj.cli load-bronze

transform: ## Run dbt silver + gold models and tests
	$(PY) -m govproj.cli transform

site: ## Generate the static public website
	$(PY) -m govproj.cli generate-site

run: ## Full pipeline: acquire -> bronze -> transform -> site
	$(PY) -m govproj.cli run-all

test: ## Run the pytest suite
	$(PY) -m pytest

lint: ## Lint with ruff
	$(VENV)/bin/ruff check src tests

metabase-up: ## Start Metabase (optional, needs Docker)
	docker compose up -d metabase

metabase-down: ## Stop Metabase
	docker compose down

clean: ## Remove generated artifacts (lakehouse, dbt target, site, raw data)
	rm -rf warehouse/*.duckdb warehouse/*.wal dbt/target dbt/logs site/output data/raw data/archive
