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

Requires Docker, [uv](https://docs.astral.sh/uv/), Python 3.13 and GNU make (on Windows: `winget install ezwinports.make`, or run the `docker compose` commands from the [Makefile](Makefile) directly).

```bash
cp .env.example .env      # then edit values; .env is git-ignored
make up                   # app (hot reload) + PostgreSQL in Docker
make migrate              # apply database migrations
```

The app runs at http://localhost:8000 (`/health`, API docs at `/docs`). Run `make help` for every target.

Tests and tools run on the host:

```bash
cd backend
uv sync                   # creates backend/.venv
uv run pytest
```

### Quality checks

```bash
make hooks        # once per clone: install the git pre-commit hook
make lint         # ruff, ruff format --check, mypy (strict), djlint
make fmt          # auto-fix and format
make test         # pytest with coverage (fails below 85 %)
make pre-commit   # every hook on every file
```

The pre-commit hook runs on each `git commit`: file hygiene (LF line endings, trailing whitespace), secret scanning (gitleaks, private keys), ruff, mypy and djlint. It also refuses commits made directly on `main`. Python tools run through `uv`, so `uv` must be on the PATH of whatever runs git (restart VS Code after installing uv).

### Configuration

Settings come from environment variables (and the repo-root `.env` when running on the host). All are required; the app refuses to start without them.

| Variable | Values |
|---|---|
| `APP_ENV` | `local`, `dev`, `prod` |
| `AUTH_MODE` | `dev` (only allowed with `APP_ENV=local`), `cognito` |
| `DATABASE_URL` | `postgresql+psycopg://user:pass@host:5432/db` |
| `SESSION_SECRET` | random, at least 32 characters outside local |
| `BASE_URL` | public URL of the app |

## Conventions

- Trunk-based: short-lived branches off `main`, small PRs, squash merge.
- Conventional commit messages (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).
- No business logic in routers, no SQL outside repositories (see spec section 4).
- Never commit secrets. `AUTH_MODE=dev` is for local only.
