.PHONY: dev test lint format format-check migrate seed worker scheduler \
        compose-up compose-down logs up down \
        coverage docker-build compose-config

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	uv run pytest tests/

coverage:
	uv run pytest tests/ --cov=app --cov-report=term-missing

lint:
	uv run ruff check .

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

migrate:
	uv run alembic upgrade head

seed:
	uv run python -m scripts.seed

worker:
	uv run python -m app.workers.main

scheduler:
	uv run python -m app.scheduler.main

compose-up:
	docker compose up -d

compose-down:
	docker compose down

compose-config:
	docker compose config

docker-build:
	docker build -t reliableflow:local .

logs:
	docker compose logs -f

# backward-compatible aliases
up: compose-up
down: compose-down
