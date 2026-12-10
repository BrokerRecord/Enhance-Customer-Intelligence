
PY ?= python
DBT_DIR := dbt

.PHONY: help install sample pipeline pipeline-spark test test-integration lint dbt-build dbt-docs up down reset logs

help:  ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

install:  ## Install the pipeline, PySpark, dbt and dev tools in the current venv
	$(PY) -m pip install -e ".[dev,spark,dbt]"

sample:  ## Regenerate data/sample/online_retail_sample.csv
	$(PY) scripts/generate_sample_data.py

pipeline:  ## Ingest + clean (pandas) + load the sample into the local warehouse
	$(PY) -m customer_intelligence all --source sample --engine pandas

pipeline-spark:  ## Same, with the PySpark cleaning step
	$(PY) -m customer_intelligence all --source sample --engine spark

test:  ## Unit tests (pandas, PySpark parity, DAG if Airflow is installed)
	$(PY) -m pytest -m "not integration"

test-integration:  ## Loader tests against Postgres (needs `make up` first)
	WAREHOUSE_HOST=localhost $(PY) -m pytest -m integration

lint:  ## Ruff
	ruff check src tests scripts airflow

dbt-build:  ## Run dbt models + tests against the local warehouse
	cd $(DBT_DIR) && dbt build --profiles-dir .

dbt-docs:  ## Generate and serve dbt docs on http://localhost:8081
	cd $(DBT_DIR) && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir . --port 8081

up:  ## Start Postgres + Airflow (builds the image the first time)
	test -f .env || cp .env.example .env
	docker compose up -d --build

down:  ## Stop the containers (data is kept)
	docker compose down

reset:  ## Stop and delete all data volumes
	docker compose down -v

logs:  ## Follow the Airflow scheduler logs
	docker compose logs -f airflow-scheduler
