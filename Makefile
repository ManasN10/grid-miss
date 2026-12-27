SHELL := /bin/bash
-include .env
export
DUCKDB_PATH := $(abspath $(or $(DUCKDB_PATH),data/gridmiss.duckdb))
AIRFLOW_PORT ?= 20180
DEMO_PORT ?= 20100
COMPOSE_PROJECT_NAME ?= grid-miss
START ?= 2019-01
PY := uv run --frozen python
COMPOSE := docker compose -f docker/compose.yaml $(if $(wildcard docker/compose.local.yaml),-f docker/compose.local.yaml)

.PHONY: setup verify lint test sample demo refresh backfill airflow-up airflow-down rerun-check weather parity release-check clean-data

setup: ## Install everything, and the repo's git hooks if there are any to install
	uv sync --frozen

lint:
	uv run --frozen ruff format --check .
	uv run --frozen ruff check .
	uv run --frozen mypy

test:
	uv run --frozen pytest -q

sample: ## The whole pipeline on three bundled weeks, no network
	$(PY) -m gridmiss sample

verify: lint test sample
	$(PY) scripts/check_page.py data/sample/site
	@echo "verify: all passed"

demo: sample
	@echo "Open http://localhost:$(DEMO_PORT) (Ctrl-C to stop)"
	$(PY) -m http.server $(DEMO_PORT) -d data/sample/site

refresh: ## Pull the last 10 days again, rebuild, publish
	$(PY) -m gridmiss refresh

airflow-up:
	mkdir -p data logs
	AIRFLOW_UID=$$(id -u) $(COMPOSE) up -d --build --wait

airflow-down:
	$(COMPOSE) down

backfill: airflow-up ## One Airflow run from START to today
	$(COMPOSE) exec -T scheduler airflow dags reserialize
	$(COMPOSE) exec -T scheduler airflow dags trigger eia_daily --conf '{"start": "$(START)"}'
	$(COMPOSE) exec -T scheduler airflow dags unpause eia_daily

rerun-check: ## Load DATE again and compare row counts and column sums
	$(PY) scripts/rerun_check.py $(DATE)

weather: ## Re-estimate the weather result
	$(PY) -m gridmiss weather-model

parity: ## Build on DuckDB and Snowflake and compare the marts
	uv run --frozen --group snowflake python scripts/parity.py

release-check:
	bash scripts/release_check.sh

clean-data: ## Show what is there, then ask before deleting it
	@du -sh data/* 2>/dev/null || echo "nothing to delete"
	@read -p "Delete everything in data/? [y/N] " a && [ "$$a" = y ] && rm -rf data/* || echo "kept"
