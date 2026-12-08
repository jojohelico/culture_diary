.DEFAULT_GOAL := help
COMPOSE := docker compose
BACKEND := cd backend &&

.PHONY: help up up-db stop down build logs ps migrate revision downgrade psql test lint fmt hooks pre-commit

help: ## List targets
	@uv run --project backend python -c "import re; [print(f'  {m[1]:<12} {m[2]}') for m in re.finditer(r'^([a-zA-Z_-]+):.*?## (.*)$$', open('Makefile').read(), re.M)]"

up: ## Start app (with reload) and PostgreSQL
	$(COMPOSE) up -d --build
	@echo App: http://localhost:8000 - health /health, API docs /docs

up-db: ## Start only PostgreSQL (e.g. for DBeaver or running the app on the host)
	$(COMPOSE) up -d db

stop: ## Stop containers without removing them (restart with make up)
	$(COMPOSE) stop

down: ## Remove containers and network (keeps the database volume)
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
	$(COMPOSE) exec db psql

test: ## Run the test suite with coverage (fails below 85 %)
	$(BACKEND) uv run pytest

# Recipes must work in both sh (Git Bash) and cmd (PowerShell): no shell-specific syntax.
# djlint exits with an error when there are no templates yet (until T0.4), hence the Python guard.
lint: ## Lint and type-check without changing files
	$(BACKEND) uv run ruff check
	$(BACKEND) uv run ruff format --check
	$(BACKEND) uv run mypy
	$(BACKEND) uv run python -c "import pathlib,subprocess,sys; sys.exit(subprocess.call(['djlint','app/templates','--lint']) if any(pathlib.Path('app/templates').rglob('*.html')) else print('djlint: no templates yet'))"

fmt: ## Auto-fix lint issues and format code
	$(BACKEND) uv run ruff check --fix
	$(BACKEND) uv run ruff format

hooks: ## Install the git pre-commit hooks (once per clone)
	$(BACKEND) uv run pre-commit install

pre-commit: ## Run every pre-commit hook on all files
	$(BACKEND) uv run pre-commit run --all-files
