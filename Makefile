.PHONY: up down logs pgadmin migrate seed run analytics test lint clean

up:
	docker compose up -d
	@echo "Waiting for Postgres..."
	@sleep 3
	@$(MAKE) migrate
	@$(MAKE) seed

down:
	docker compose down

logs:
	docker compose logs -f

pgadmin:
	docker compose --profile tools up -d pgadmin
	@echo "pgAdmin -> http://localhost:$${PGADMIN_PORT:-5050}  (admin@admin.com / admin)"

migrate:
	uv run python -m pipeline.db.migrate

seed:
	uv run python -m scripts.seed_dim_date
	uv run python -m scripts.seed_dim_currency

run:
	uv run python -m pipeline.main

analytics:
	docker compose exec postgres psql -U $${POSTGRES_USER:-pipeline} -d $${POSTGRES_DB:-mini_data_pipeline} -f /docs/analytics_queries.sql

test:
	uv run --extra dev pytest

lint:
	uv run --extra dev ruff check .
	uv run --extra dev ruff format --check .
	uv run --extra dev mypy pipeline/

clean:
	docker compose down -v
	rm -rf .pytest_cache .mypy_cache .ruff_cache __pycache__
