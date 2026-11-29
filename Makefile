PYTHON ?= python3

.PHONY: install lint test migrate api worker docker-up docker-down

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	ruff check crawler api workers migrations tests

test:
	$(PYTHON) -m unittest discover -s tests

migrate:
	DATABASE_URL=$${DATABASE_URL:-sqlite:///./phase2.db} alembic upgrade head

api:
	uvicorn api.main:app --reload --host 127.0.0.1 --port 8000

worker:
	$(PYTHON) -m workers.runner

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down