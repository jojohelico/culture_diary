# Culture Diary: notes for Claude

Read `docs/SPEC.md` (architecture, decisions) and `docs/BACKLOG.md` (tickets) before starting a ticket.

## Project
- Monorepo: `backend/` (uv project, FastAPI + Jinja2 + HTMX), `infra/` (Terraform), `docs/`.
- Run Python commands from `backend/` with `uv run ...` (e.g. `uv run pytest`, `uv run ruff check`, `uv run mypy`).
- Before saying work is ready to commit, run `make lint`, `make test` and `make pre-commit` from the repo root; all must pass.
- Makefile recipes must work in both `sh` (Git Bash) and `cmd` (make from PowerShell): no grep/awk, no single-quote quoting, no comments inside recipes.
- UI strings go through gettext with English msgids (`{{ _("...") }}`, `app.i18n._`); after adding strings run `make i18n-extract` and fill the French `msgstr` in `backend/app/locales/fr/LC_MESSAGES/messages.po`. Code, comments, docs and commits are English.

## Front-end rules
- HTML routes return `render(request, page, ctx, fragment=...)` from `app.templating`; never build HTML in Python.
- Strict CSP: no inline `<script>`, no `style=""`, no `hx-on`/`js:` expressions, no CDN assets. JS goes in `static/js/app.js`.
- Never edit files in `static/vendor/` (verified third-party downloads); upgrading means a new verified download.
- Tailwind classes only in templates/`app.js` (the only scanned sources); theme tokens live in `backend/assets/app.css`.
- Interactive elements: visible focus styles, min 44px tap targets, `data-testid` on things tests assert on.

## Architecture rules
- Routers parse input, call a service, render a template. No business logic or SQL in routers.
- Services take `user_id` explicitly; every query filters by it. Services return plain objects, never HTTP responses.
- SQL only in `repositories/`, through SQLAlchemy with bound parameters.
- Every new route needs tests, including a user-isolation test.

## Safety
- Never read, print, edit or copy `.env` or any secret file (tfstate, keys, cloud credentials). `.env.example` is fine. A hook in `.claude/hooks/block_secrets.py` enforces this; do not try to work around it. If a step needs a secret, ask the user to do it.
- Never put real secrets in code, tests, fixtures or `.env.example`.
- Never commit, push, or create/rename/delete branches or worktrees: the user does all of that. Suggest the commands instead (the hook blocks them anyway).
- Ask before any `terraform apply/destroy`, any `aws` command, or anything touching AWS resources.
- `AUTH_MODE=dev` is for local only.

## CI
- One workflow, `.github/workflows/ci.yml`; `ci-gate` is the only required check. A new job must be added to `ci-gate`'s `needs`.
- Third-party actions are pinned to a full commit SHA with the version in a comment; never use a bare tag.
- Tests that need PostgreSQL go in `backend/tests/integration/` and use the `database_url` fixture (throwaway database).

## Git
- Trunk-based on `main` (the user makes branches and commits): short-lived branches, conventional commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`).
