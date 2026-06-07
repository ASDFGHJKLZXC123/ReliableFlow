.PHONY: dev test lint format migrate seed worker scheduler compose-up compose-down logs up down

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	uv run pytest tests/

lint:
	uv run ruff check .

format:
	uv run ruff format .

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

logs:
	docker compose logs -f

# legacy aliases
up: compose-up
down: compose-down
