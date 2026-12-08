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

### Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every pull request and on pushes to `main` and `develop`:

| Job | Runs when | Does |
|---|---|---|
| Hygiene and secret scan | always | pre-commit file checks, gitleaks on the whole tree |
| Backend lint and types | `backend/**` changed | `uv lock --check`, `make lint` |
| Backend tests | `backend/**` changed | `make test` against a PostgreSQL service, coverage summary and `coverage.xml` artifact |
| Docker image build | `backend/**` changed | builds the production image (not pushed) |
| `ci-gate` | always | fails if any job that ran failed; the only required check on `main` and `develop` |

Integration tests (`backend/tests/integration/`) create and drop a throwaway database on the server given by `TEST_DATABASE_URL`, or locally the one in `DATABASE_URL`. Without a reachable server they are skipped locally and fail in CI.

Actions are pinned to commit SHAs (version in a comment). Update them by hand: replace the SHA with the commit of the new release tag.

### Front end

- Templates: `backend/app/templates/` (`pages/`, `partials/`, `components/`). Render with `render(request, "pages/x.html", ctx, fragment="partials/y.html")`: htmx requests get the fragment, others the full page.
- CSS: Tailwind v4 standalone CLI, no Node. Source `backend/assets/app.css`, output `backend/app/static/css/app.css` (git-ignored). `make up` runs a watcher; `make css` builds once. The CLI is downloaded on first use and verified against pinned SHA-256 hashes (`backend/scripts/tailwind.py`).
- JavaScript: htmx is vendored in `static/vendor/` (do not edit); our code goes in `static/js/app.js`. The CSP forbids inline scripts and styles.

### Translations

Every user-facing string goes through gettext: `{{ _("Add an entry") }}` in templates, `_("...")` from `app.i18n` in Python. Source strings are English; the UI is French.

```bash
make i18n-extract   # collect new strings into backend/app/locales/fr/LC_MESSAGES/messages.po
# translate the new msgstr entries in that file
make i18n-compile   # optional locally: the app reads the .po directly when APP_ENV=local
```

Tests fail if a template contains visible text outside `_()`, or if a string has no French translation.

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
