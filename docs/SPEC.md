# Culture Journal: Specification

> Working title. Status: **draft v0.2**, 2026-12-08.
> Companion file: [`BACKLOG.md`](./BACKLOG.md) (epics and tickets).
> The user interface is in **French**. Code, docs and commit messages are in **English**.

## 1. Overview

A personal cultural journal, "Letterboxd for everything". The user records what they read, saw or listened to (books, theatre, concerts, museums, films, podcasts, opera) with a date, a rating out of 5, a description, quotes and photos, and finds everything again on a monthly calendar.

Principles:

- **Local first.** v1 must be fully usable on a laptop (`docker compose up`) before anything is deployed to AWS.
- **Server-rendered Python.** One FastAPI application serves HTML (Jinja2 + HTMX). No JavaScript framework, no separate front-end project.
- **Business logic lives in a service layer**, never in route handlers, so that a JSON API or a native client can be added later without a rewrite.
- **Everything as code.** Infrastructure with Terraform, deployments with GitHub Actions, no manual changes in the AWS console (except account bootstrap).
- **Heavy automated testing** from the first ticket.
- **Start small.** v1 covers two categories (books, theatre).

Single user for now (the author), but every row belongs to a user and authentication is real (Cognito) once deployed. Social features are explicitly out of scope.

## 2. Scope by version

| Version | Content |
|---|---|
| **v1** | Books and theatre. Works (with internal autocomplete) and entries. Date or date range, rating 0.5 to 5 (optional), description, favourite flag, free tags, companions (reusable, several per entry), place, reading status for books. Monthly calendar. French UI, i18n-ready. Runs locally, then deployed to dev and prod on AWS with CI/CD. |
| **v2** | Photos (max 5 per entry). Quotes. Other categories (concert, museum, film, podcast, opera). Year view, chronological list, statistics. Search and filters (category, rating, tag, free text in descriptions and quotes). JSON export. Letterboxd CSV import. First external data sources. Optional JSON API. |
| **Later** | Installable PWA polish, Play Store (via Trusted Web Activity), English UI, duplicate handling and typo tolerance in autocomplete, social features. Offline mode is excluded. |

## 3. Key decisions

| Topic | Decision | Notes |
|---|---|---|
| Language / runtime | Python 3.13 (or latest stable 3.x), managed with **uv** | |
| Web framework | **FastAPI** | HTML routes in v1; JSON API optional later |
| Templates / interactivity | **Jinja2 + HTMX**, small amounts of vanilla JS | No SPA, no Node-based build |
| CSS | **Tailwind CSS** via the standalone CLI | No Node toolchain needed |
| ORM / migrations | **SQLAlchemy 2.0** (sync) + **Alembic**, driver **psycopg 3** | Sync is enough for server-rendered pages |
| Database | **PostgreSQL** (RDS on AWS, Docker locally) | Extensions: `unaccent`; `pg_trgm` in v2 |
| Validation | **Pydantic** v2 (form models and settings via `pydantic-settings`) | |
| Auth | **Amazon Cognito** hosted UI, OIDC code flow handled by the backend, session cookie | Local dev uses a fixed dev user (section 8) |
| i18n | **Babel + gettext**, Jinja2 `i18n` extension | French only for now, catalogues ready for English |
| Hosting | **ECS Fargate** behind an **ALB**, fronted by **CloudFront** | No custom domain for now (section 12) |
| Infrastructure | **Terraform** | Remote state in S3 |
| CI/CD | **GitHub Actions**, AWS access via OIDC | No long-lived AWS keys |
| Environments | local (Docker Compose), **dev** and **prod** (AWS) | Same Terraform modules, different variables |
| Tests | pytest, httpx, Playwright (Python), coverage gate | Section 10 |
| Repo | **Monorepo** on GitHub, tickets in GitHub Projects | |
| Region | `eu-west-3` (Paris) | To confirm (section 15) |

## 4. Architecture

### 4.1 Application layers

```
HTTP request
  -> routers/        (FastAPI handlers: parse input, call a service, render a template)
  -> services/       (business rules, transactions; no HTTP, no HTML)
  -> repositories/   (SQLAlchemy queries; thin)
  -> models/         (SQLAlchemy entities)
templates/           (Jinja2: pages/, partials/, components/)
static/              (htmx.js vendored, app.js, compiled CSS, icons, manifest)
locales/             (gettext catalogues)
```

Rules:

- A router never contains business logic or SQL.
- A service takes a `user_id` explicitly and every query is filtered by it (see isolation tests, section 10).
- Services return plain objects (dataclasses or Pydantic models), not HTTP responses, so a future JSON router can reuse them.

### 4.2 HTMX conventions

- Every page has a **full-page** template and, where useful, **partial** templates for fragments (calendar grid, autocomplete list, form errors).
- A helper `render(request, template, context)` returns the full page for normal requests and only the fragment when the `HX-Request` header is present. Responses that depend on that header send `Vary: HX-Request`.
- Navigation that changes the URL (month navigation, search) uses `hx-push-url` so that the back button and bookmarks work.
- Validation errors return **422** with the re-rendered form fragment. HTMX does not swap 4xx responses by default, so `app.js` registers an `htmx:beforeSwap` handler that allows swapping on 422.
- All non-GET requests carry a CSRF token (section 13), set once through `hx-headers` on `<body>`.
- Keep JavaScript minimal and local (vendored `htmx.min.js`, no CDN). Strict CSP (`script-src 'self'`) means no inline scripts and no `eval`; prefer vanilla JS, or the Alpine.js CSP build if a component really needs it.

### 4.3 AWS topology

```mermaid
flowchart LR
  U[Browser or installed PWA] -->|HTTPS| CF[CloudFront<br/>xxxx.cloudfront.net]
  CF -->|/static/*: cached<br/>everything else: no cache<br/>+ secret origin header| ALB[ALB :80<br/>only reachable from CloudFront]
  ALB --> ECS[ECS Fargate<br/>FastAPI + Jinja2 + HTMX]
  ECS --> RDS[(RDS PostgreSQL<br/>private subnets)]
  U -->|login redirect| COG[Cognito hosted UI]
  ECS -->|token exchange| COG
  ECR[ECR] --> ECS
  SM[Secrets Manager] --> ECS
  ECS --> CW[CloudWatch Logs]
```

Details in section 12.

### 4.4 Repository layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py            # pydantic-settings
│   │   ├── auth/                # dev auth, Cognito OIDC, session, CSRF
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── routers/
│   │   ├── templates/
│   │   ├── static/
│   │   ├── locales/
│   │   └── cli.py               # admin commands (claim-user, seed...)
│   ├── migrations/              # Alembic
│   ├── tests/                   # unit/, integration/, e2e/
│   ├── pyproject.toml
│   └── Dockerfile
├── infra/
│   ├── modules/                 # network, database, cognito, app, cdn
│   └── envs/{dev,prod}/
├── docs/                        # this spec, backlog, ADRs, diagrams
├── docker-compose.yml           # app + postgres for local dev
├── Makefile                     # make up, test, lint, migrate, css...
└── .github/workflows/
```

## 5. Data model

Two levels: a **work** (the book, the play) is created once; an **entry** is each time the user lived it (read the book, saw a performance). This is what allows re-reading and re-watching.

Conventions: UUID primary keys, `created_at` and `updated_at` (timestamptz) on every table, every table except `user` carries `user_id` (FK, `ON DELETE CASCADE`).

### Tables

**`user`**
`id`, `cognito_sub` (unique, nullable until first Cognito login), `email` (nullable), `created_at`.

**`work`** (parent; SQLAlchemy joined-table inheritance, discriminator `category`)
`id`, `user_id`, `category`, `title` (required), `cover_url`, `source` (default `manual`), `external_id`, `raw_payload` (JSONB, for imports), timestamps.
`category` is a fixed list: `book`, `play`, `concert`, `museum`, `film`, `podcast`, `opera`. Only `book` and `play` are enabled in v1; the others are added in v2 without schema changes to `work`.

**`work_book`** (child, v1)
`work_id` (PK and FK), `author`, `publisher`, `publication_year`, `page_count`, `isbn`.

**`work_play`** (child, v1)
`work_id` (PK and FK), `author`, `director`, `company`.
The venue and city are on the **entry**, because they change with every performance.

**`entry`**
`id`, `user_id`, `work_id`, `date_start` (date, nullable only for "to read"), `date_end` (date, nullable: empty means a single day), `rating_half_points` (smallint 1 to 10, nullable: 1 = half a star, 10 = five stars), `description` (text), `is_favorite` (bool, default false), `place` (text, venue or location), `reading_status` (books only: `to_read`, `reading`, `read`, `abandoned`).

Constraints:
- `date_end >= date_start` when both are set.
- `date_start IS NOT NULL OR reading_status = 'to_read'`.
- `rating_half_points BETWEEN 1 AND 10`.
- `reading_status` is required for entries on a book and forbidden otherwise (enforced in the service, since it depends on another table).

Ratings are stored as integers (half points) to avoid floating point issues. Display converts to stars.

**`tag`**: `id`, `user_id`, `name`; unique on `(user_id, lower(name))`.
**`entry_tag`**: `entry_id`, `tag_id` (composite PK).
**`companion`**: `id`, `user_id`, `name`; unique on `(user_id, lower(name))`.
**`entry_companion`**: `entry_id`, `companion_id` (composite PK).

Deleting an entry never deletes its tags or companions.

### Indexes

- `entry (user_id, date_start)` for the calendar.
- `entry (user_id, work_id)` for the work page.
- `work (user_id, category, lower(unaccent(title)))` for autocomplete.

`unaccent` is wrapped in an immutable SQL function so it can be indexed (migration ticket).

### v2 tables (design only)

`quote` (`id`, `user_id`, `entry_id`, `work_id`, `text`, `page`), `photo` (`id`, `user_id`, `entry_id`, `s3_key`, `thumbnail_key`, `width`, `height`, `position`).

## 6. Functional specification (v1)

### 6.1 Entries

An entry is created from a **work** and a **date** (or date range). Fields: work, date start, optional date end, rating (half-star steps, optional), description (plain text, line breaks preserved, no rich formatting), favourite flag, place (free text), tags, companions, reading status (books).

- Creating an entry for a work that does not exist yet creates the work **inline** (see 6.2).
- A work can have many entries; the work page lists them chronologically.
- Deleting a work is refused (409) while it still has entries.
- "To read" entries have no date, do not appear on the calendar, and are listed on the work and in a simple "to read" list.

### 6.2 Works and autocomplete

- In the entry form, the user picks a **category** first (book or play), then types in the work field.
- HTMX sends `GET /works/search?category=&q=` on each keystroke (debounced 250 ms); the server returns a list of up to 10 suggestions.
- Matching is case- and accent-insensitive on title **and** author, prefix matches ranked first, then substring matches.
- If nothing matches (or the user wants a new one), a "Create « … »" option reveals the category-specific fields (book: author, publisher, year, pages, ISBN; play: author, director, company) inline in the same form.
- Duplicate detection and typo tolerance are **not** in v1.
- The search is behind a small `WorkSource` interface (`search(query, category) -> list[WorkSuggestion]`) with one implementation, `InternalWorkSource` (the user's own database). External sources plug in behind the same interface in v2 (section 14).

### 6.3 Tags and companions

Both use the same "tag input" component: the user types, the server suggests existing names, pressing Enter or comma adds a chip; unknown names are created on submit (get-or-create, case-insensitive). Several per entry. Companions are people's names, reusable across entries.

### 6.4 Calendar

- Monthly grid, weeks starting on Monday, French labels, `?month=YYYY-MM` (defaults to the current month).
- Each day shows one coloured dot per category present and the titles of up to 3 entries, then "+N". Several entries on one day are all reachable.
- An entry with a date range appears on **every day** of its range. Query: `date_start <= month_end AND coalesce(date_end, date_start) >= month_start`.
- Clicking a day loads a side panel (HTMX) with that day's entries; from it the user can add an entry for that date.
- Previous/next month and "today" buttons swap the grid via HTMX and update the URL.
- Dates are plain `date` values (no time zones).

### 6.5 Reading status

`to_read` → `reading` → `read` or `abandoned`. A book entry with `reading` or `read` has a start date; a finished book may have an end date. No separate progress tracking.

## 7. HTTP routes (v1)

All routes require a session except `/health` and `/auth/*`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Redirect to `/calendar` |
| GET | `/calendar?month=YYYY-MM` | Calendar page (partial grid when `HX-Request`) |
| GET | `/calendar/day/{YYYY-MM-DD}` | Day panel fragment |
| GET | `/entries/new?category=&work_id=&date=` | New entry form |
| POST | `/entries` | Create entry (creates the work inline if needed) |
| GET | `/entries/{id}` | Entry detail |
| GET | `/entries/{id}/edit` | Edit form |
| PUT | `/entries/{id}` | Update (`hx-put`) |
| DELETE | `/entries/{id}` | Delete (`hx-delete`, with confirmation) |
| GET | `/works/search?category=&q=` | Autocomplete fragment |
| GET | `/works/{id}` | Work page with its entries |
| GET | `/works/{id}/edit` | Edit work |
| PUT | `/works/{id}` | Update work |
| DELETE | `/works/{id}` | Delete work (409 if entries exist) |
| GET | `/tags/suggest?q=`, `/companions/suggest?q=` | Tag input suggestions |
| GET | `/auth/login`, `/auth/callback` | Start login, finish login |
| POST | `/auth/logout` | End session |
| GET | `/health` | Liveness for ALB and CI (no auth, no DB) |

Error responses carry a stable code (`error.code`) and the message is translated at render time.

## 8. Authentication

Two modes, selected by `AUTH_MODE`:

- **`dev`** (local only): a fixed user is created at startup and every request is authenticated as that user. The app **refuses to start** if `AUTH_MODE=dev` and `APP_ENV != local` (covered by a test).
- **`cognito`** (dev and prod on AWS): OIDC authorization code flow with PKCE against the Cognito **hosted UI**, handled by the backend.

Cognito flow:

1. `GET /auth/login` generates `state`, `nonce` and a PKCE verifier (kept in a short-lived signed cookie) and redirects to the Cognito authorize endpoint.
2. `GET /auth/callback` checks `state`, exchanges the code at the token endpoint, validates the ID token (signature through the JWKS, `iss`, `aud`, `exp`, `nonce`), upserts the user by `sub`, and sets the session cookie.
3. The session is a **signed cookie** (`HttpOnly`, `Secure`, `SameSite=Lax`) holding the user id and expiry (14 days). Refresh tokens are not used in v1: when the session expires the user is redirected to Cognito, which silently signs them in if its own session is still alive.
4. `POST /auth/logout` clears the cookie and redirects to Cognito's logout endpoint.

The Cognito user pool uses email + password with email verification, no self-service sign-up if the app stays single-user (decision in section 15). Social login (Google, Apple) can be added later in Cognito without code changes beyond configuration.

**Claiming local data.** Data entered locally belongs to the fixed dev user. After the first Cognito login in an environment, a CLI command (`python -m app.cli claim-user --email ...`) attaches the real `cognito_sub` to the existing user row that holds the local data, so nothing has to be re-entered.

## 9. Front-end conventions

- **Mobile first**, responsive from phone to desktop. Navigation: bottom bar on small screens (Calendar, Add, Account), top bar on large screens.
- No design is imposed. Starting point: neutral background, one accent colour, one colour per category on the calendar dots, system font stack, generous tap targets (min 44 px), visible focus states, WCAG AA contrast. A dark theme is optional later.
- Rating input: half-star selector built with radio inputs and CSS (works without JavaScript, keyboard accessible).
- Components live in `templates/components/` (macros): `field`, `star_rating`, `tag_input`, `category_dot`, `empty_state`.
- States: every list and page has an empty, loading (HTMX `htmx-indicator`) and error state.
- **i18n**: no hard-coded user-facing string. Use `{{ _("...") }}` in templates and `gettext` in Python; dates and numbers formatted with Babel for the active locale. Category names are technical keys translated at display time. Errors carry codes, not sentences.
- A web app manifest and icons make the site installable on Android from Chrome. (Verify the current install criteria when doing the ticket.)

## 10. Testing strategy

"Lots of tests" is a requirement, not a nice-to-have.

- **Unit tests** (pytest): services and pure functions (calendar range logic, rating conversion, search ranking).
- **Integration tests**: FastAPI `TestClient`/httpx against a **real PostgreSQL** (Docker Compose locally, a `services: postgres` container in CI). Each test runs in a transaction rolled back at the end, or on a fresh schema.
- **HTML assertions**: parse responses with `selectolax` or `BeautifulSoup`; assert on structure (`data-testid` attributes), not on brittle text.
- **HTMX behaviour**: test both the full-page and the `HX-Request` fragment response of each route.
- **Isolation tests**: a dedicated suite proves that user A can never read, update or delete user B's works, entries, tags or companions, on every route. This suite is mandatory for every new route.
- **End-to-end**: a few Playwright (Python) scenarios (login in dev mode, create a book and an entry, see it on the calendar, autocomplete picks the book next time). Run against the dev deployment after each deploy.
- **Static checks**: `ruff` (lint and format), `mypy`, `pre-commit`, `terraform fmt/validate`, and a template linter (`djlint`).
- **Coverage gate**: 85 % on `backend/app`, failing the CI below that.

## 11. Environments and CI/CD

| Environment | Where | Auth | Deployed by |
|---|---|---|---|
| local | Docker Compose | `dev` | `make up` |
| dev | AWS | Cognito | automatically on every merge to `main` |
| prod | AWS | Cognito | manually, on a version tag, with approval (GitHub Environments) |

**CI** (`.github/workflows/ci.yml`): a **single workflow** with change detection (for example `dorny/paths-filter`) so that backend jobs run when `backend/**` changes and infra jobs when `infra/**` changes. A final `ci-gate` job always runs and succeeds only if the jobs that were needed succeeded; **only `ci-gate` is marked as a required check** on `main`. (Separate workflows with `paths:` filters would leave required checks "pending" forever when skipped, which blocks PRs.)

Pull request jobs: lint, types, tests with coverage, template lint, Docker build, `terraform fmt/validate/plan` (plan posted as a PR comment).

**CD** (`deploy.yml`):

1. Build the Docker image, tag with the commit SHA, push to ECR.
2. Run Alembic migrations as a **one-off ECS task** using the new image (never at container start, to avoid races between tasks).
3. Update the ECS service to the new task definition and wait for it to be stable.
4. Run the Playwright smoke scenario against the environment URL.

Rollback = redeploy the previous image tag. Migrations must be backward compatible with the previous version (expand then contract).

GitHub authenticates to AWS with **OIDC** and a role per environment (least privilege).

## 12. AWS infrastructure

Everything is Terraform: `infra/modules/{network,database,cognito,app,cdn}` and `infra/envs/{dev,prod}`. State in a versioned, encrypted S3 bucket with state locking.

| Component | Service | Notes |
|---|---|---|
| Network | VPC, 2 AZs, public and private subnets | **No NAT gateway** (cost) |
| App | ECS Fargate service, ECR repository | Tasks in **public** subnets with a public IP (needed to reach ECR, Cognito, Secrets Manager); security group allows inbound only from the ALB. Start with 0.25 vCPU / 512 MB, 1 task |
| Load balancer | ALB, HTTP :80 listener | Inbound limited to the **CloudFront origin-facing managed prefix list**, and a listener rule requires a secret header (`X-Origin-Verify`) set by CloudFront; any other request gets a 403 |
| Edge | CloudFront distribution | Default behaviour: caching disabled, forwards cookies, query strings and headers except `Host`. `/static/*`: cached (hashed filenames). Viewer protocol: HTTPS only (default `*.cloudfront.net` certificate) |
| Database | RDS PostgreSQL (e.g. `db.t4g.micro`, gp3, single-AZ to start) | Private subnets, encrypted (KMS), automated backups 7 days, deletion protection in prod. Multi-AZ is a later toggle |
| Auth | Cognito user pool, app client, hosted UI domain prefix | Callback and logout URLs point to the CloudFront URL. Terraform wires them automatically |
| Secrets/config | Secrets Manager (DB password, session secret, origin header), SSM Parameter Store (non-secret config) | Injected into the task definition |
| Observability | CloudWatch Logs (JSON logs), alarms on ALB 5xx and unhealthy targets, AWS Budgets alert | Budget alert is created on day 1 |
| Identity | IAM roles: task execution role, task role, one GitHub OIDC role per environment | Least privilege |

Dependency order avoids cycles: ALB → CloudFront → (Cognito callbacks, task definition `BASE_URL`) → ECS service → ALB target group.

**No custom domain.** The app lives at the generated `https://xxxx.cloudfront.net` URL. Known limitation: the CloudFront → ALB hop is HTTP (an ALB certificate requires a domain). It stays inside AWS and is locked down by the prefix list and secret header; it becomes HTTPS when a domain and an ACM certificate are added. If the CloudFront distribution is destroyed and recreated, the URL changes (Terraform updates Cognito automatically).

**Cost** (rough order of magnitude, verify in the AWS Pricing Calculator): ALB, a small Fargate task, a micro RDS instance and public IPv4 addresses come to roughly 40 to 50 EUR per month **per environment running full time**. The dev environment can be destroyed with `terraform destroy` when not in use. Check the current AWS Free Tier terms for new accounts before relying on them.

**Learning map** (Associate-level AWS certification): VPC and security groups, IAM, ECS/Fargate and ECR, ALB, CloudFront, RDS (backups, encryption, Multi-AZ), Cognito, Secrets Manager/KMS, CloudWatch, Budgets, S3 (state, later photos), Lambda (later thumbnails).

## 13. Security and privacy

- HTTPS for all viewer traffic; cookies `HttpOnly`, `Secure`, `SameSite=Lax`.
- **CSRF**: because auth is cookie-based, every non-GET request must include a CSRF token (double-submit or synchronizer token) sent by HTMX through `hx-headers`; requests without it get 403.
- Jinja2 autoescape on (never `|safe` on user content). Descriptions are plain text; line breaks are rendered with `white-space: pre-line` or a safe filter.
- Security headers: CSP (`default-src 'self'`), `X-Content-Type-Options`, `Referrer-Policy`, `Frame-Options`/`frame-ancestors 'none'`.
- Input validation with Pydantic on every form; SQL only through SQLAlchemy with bound parameters.
- Secrets never in the repository; `.env` for local only and git-ignored; secret scanning enabled on GitHub.
- RDS and S3 encrypted at rest; RDS in private subnets, never public.
- Backups: RDS automated daily snapshots, 7-day retention, **restore tested once** on dev (ticket T4.3). Locally, a `make db-dump` target.
- This is an intimate journal: v2 adds a full JSON export. Account deletion is only needed if the app is opened to other people.

## 14. Later versions: design notes

**Photos (v2).** At most 5 per entry, 10 MB max on upload. A small JS module resizes the photo client-side (about 1600 px on the long side, WebP or JPEG, 300 to 500 KB) before upload. The server issues a **presigned S3 URL**; the browser uploads directly; the bucket stays private and images are served through presigned GET URLs or CloudFront. A Lambda triggered by the S3 event creates a 400 px thumbnail used by the calendar and lists. The `photo` table keeps keys and dimensions only.

**Quotes (v2).** In the description editor, selecting text and pressing "Make quote" wraps the passage in a marker (for example `==passage==`). The passage is displayed in italics. On save, the service extracts the marked passages into the `quote` table (linked to the entry and the work). "All quotes of a book" becomes a query on `work_id`. This avoids storing character offsets that drift when the text is edited.

**External sources (v2).** A `WorkSource` interface (`search`, `fetch`) with one class per provider (Open Library, TMDB, ... not chosen yet). Each class retrieves the **raw** provider payload and transforms it into a common `WorkSuggestion`. When the user picks an external result, it is **copied** into `work` (title, cover, category-specific fields), keeping `source`, `external_id` and the raw payload in `raw_payload` so it can be re-transformed or re-synced later without calling the API again. In the autocomplete, internal results come first, external ones after, clearly labelled.

**Letterboxd import (v2).** The user uploads the CSV export from Letterboxd. The backend creates films and entries (date, rating, review, tags). Letterboxd rates 0.5 to 5 like this app, so no conversion. Matching with existing films on title and year. (Check the current export format when starting.)

**Statistics (v2).** Plain SQL aggregates: entries per category, average rating, books read per year, busiest month. No separate pipeline.

**JSON API (optional, v2+).** Thin routers under `/api/v1` over the same services, if a native client or integrations are wanted.

**Play Store (later).** Package the PWA with a Trusted Web Activity. This requires a verified domain (Digital Asset Links), so it implies buying a domain at that point.

## 15. Open questions

| # | Question | Recommendation |
|---|---|---|
| 1 | AWS region | `eu-west-3` (Paris): data in France, low latency |
| 2 | One or two AWS accounts | One account, two environments separated by Terraform; Organizations later |
| 3 | Cognito sign-up | Disable self-service sign-up while single-user; create the user by hand |
| 4 | Tailwind via standalone CLI vs Node | Standalone CLI, to keep the repo Python-only |
| 5 | Small JS: vanilla vs Alpine.js (CSP build) | Vanilla for the tag input and star rating; revisit if it grows |
| 6 | Session storage: signed cookie vs server-side table | Signed cookie for v1 |
| 7 | Coverage threshold | 85 %, adjust after the first epics |

## 16. Risks

- **Schedule**: about 165 h for v1 (section 17), so 4 to 8 months at 5 to 10 h per week. The local milestone is the main de-risking step.
- **AWS cost** after the free period: budget alert on day 1, destroy dev when idle.
- **Three things learned at once** (AWS, Terraform, HTMX): move in milestones and deploy early to dev.
- **HTMX components**: the tag input and the calendar side panel are the trickiest UI parts; prototype them first.
- **CloudFront → ALB over HTTP** until a domain exists (mitigated, see section 12).
- **Cognito hosted UI** can only be lightly customised; accepted for v1.

## 17. Estimates

Sizes: **S** ≈ 2 to 3 h, **M** ≈ 4 to 6 h, **L** ≈ 8 to 12 h. These include some learning time and should be recalibrated after the first epic.

| Milestone | Content | Estimate |
|---|---|---|
| **First usable slice** | E0, T1.1 to T1.5, T1.7, T2.1 to T2.3: create a book or play with an entry and see it on the calendar, locally | ≈ 65 to 70 h |
| **J1: v1 complete locally** | E0, E1, E2 | ≈ 100 h |
| **J2: running on AWS (dev)** | E3 | ≈ 50 h |
| **J3: prod and hardening** | E4 | ≈ 15 h |
| **Total v1** | | ≈ 165 h |

## 18. Working agreements

- Trunk-based: short-lived branches, small PRs, squash merge, conventional commit messages.
- A ticket is done when: acceptance criteria are met, tests are added (including an isolation test for any new route), CI is green, new strings go through gettext, and docs or ADRs are updated if a decision changed.
- Record non-obvious decisions as short ADRs in `docs/adr/`.
- No business logic in routers; no SQL outside repositories.
- Never commit secrets; never enable `AUTH_MODE=dev` outside local.
