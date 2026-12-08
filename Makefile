.DEFAULT_GOAL := help
COMPOSE := docker compose
BACKEND := cd backend &&

.PHONY: help up down build logs ps migrate revision downgrade psql test

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

up: ## Start app (with reload) and PostgreSQL
	$(COMPOSE) up -d --build
	@echo "App: http://localhost:8000  (health: /health, API docs: /docs)"

down: ## Stop containers (keeps the database volume)
	$(COMPOSE) down

build: ## Rebuild the app image
	$(COMPOSE) build app

logs: ## Follow app logs
	$(COMPOSE) logs -f app

ps: ## Show container status
	$(COMPOSE) ps

migrate: ## Apply all migrations
	$(COMPOSE) run --rm app alembic upgrade head

revision: ## Autogenerate a migration: make revision m="add work table"
	@test -n "$(m)" || (echo 'Usage: make revision m="message"' && exit 1)
	$(COMPOSE) run --rm app alembic revision --autogenerate -m "$(m)"

downgrade: ## Roll back one migration
	$(COMPOSE) run --rm app alembic downgrade -1

psql: ## Open a psql shell on the local database
	$(COMPOSE) exec db psql -U culture -d culture

test: ## Run the test suite
	$(BACKEND) uv run pytest
