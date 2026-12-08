# Culture Diary

A personal cultural journal ("Letterboxd for everything"): record the books you read and the plays you see, with dates, ratings, notes and companions, and find everything again on a monthly calendar.

- Specification: [docs/SPEC.md](docs/SPEC.md)
- Backlog: [docs/BACKLOG.md](docs/BACKLOG.md)
- Decisions: [docs/adr/](docs/adr/)

Stack: Python 3.13, FastAPI, Jinja2 + HTMX, SQLAlchemy 2 + Alembic, PostgreSQL, Terraform on AWS. The UI is in French; code, docs and commits are in English.

## Repository layout

```
backend/   FastAPI app (uv project): app/, tests/
infra/     Terraform modules and environments (dev, prod)
docs/      Spec, backlog, ADRs
```

## Local setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
cp .env.example .env      # then edit values; .env is git-ignored
cd backend
uv sync                   # creates backend/.venv and installs dependencies
uv run pytest
```

Docker Compose, the Makefile and the `/health` endpoint arrive with ticket T0.2.

## Conventions

- Trunk-based: short-lived branches off `main`, small PRs, squash merge.
- Conventional commit messages (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).
- No business logic in routers, no SQL outside repositories (see spec section 4).
- Never commit secrets. `AUTH_MODE=dev` is for local only.
