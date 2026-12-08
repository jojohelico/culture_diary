# Culture Journal: Backlog

Companion to [`SPEC.md`](./SPEC.md). Epics and tickets are written so they can be turned into GitHub issues (one issue per ticket, one label per epic).

**Sizes:** S ≈ 2 to 3 h, M ≈ 4 to 6 h, L ≈ 8 to 12 h.
**Suggested labels:** `epic:E0` … `epic:E4`, `area:backend`, `area:frontend`, `area:infra`, `size:S|M|L`, `v1`.

**Definition of done (every ticket):** acceptance criteria met; tests added (an isolation test for every new route); CI green; user-facing strings go through gettext; docs/ADR updated if a decision changed.

## Milestones

| Milestone | Tickets | Estimate |
|---|---|---|
| **First usable slice** (local) | E0, T1.1 to T1.5, T1.7, T2.1 to T2.3 | ≈ 65 to 70 h |
| **J1: v1 complete, local** | E0, E1, E2 | ≈ 100 h |
| **J2: running on AWS (dev)** | E3 | ≈ 50 h |
| **J3: prod and hardening** | E4 | ≈ 15 h |

Total v1 ≈ 165 h, so about 4 to 8 months at 5 to 10 h per week.

Suggested order: E0, then E1 and E2 interleaved (backend ticket, then its screen), then E3, then E4. T3.1 (AWS account, MFA, budget alert) can be done any time, for example in a week when coding energy is low.

---

## E0 · Foundations

### T0.1 Create the repository and structure
Size: S · Area: repo

- [x] GitHub repository with `backend/`, `infra/`, `docs/`; `SPEC.md` and `BACKLOG.md` in `docs/`
- [x] README: what the project is, how to run it locally, branch and commit conventions
- [x] GitHub Project (columns: Backlog, Ready, In progress, Done) and one issue per ticket of this file
- [x] `.gitignore`, `.editorconfig`; secret scanning enabled; `main` protected (PR required)

### T0.2 FastAPI skeleton and local environment
Size: M · Area: backend · Depends on: T0.1
- [x] `backend/` project managed with uv (`pyproject.toml`, lock file), Python 3.13
- [x] `GET /health` returns 200 without touching the database
- [x] Settings via `pydantic-settings` (`APP_ENV`, `DATABASE_URL`, `AUTH_MODE`, `SESSION_SECRET`, `BASE_URL`)
- [x] `docker-compose.yml` runs the app (with reload) and PostgreSQL; `make up` starts everything
- [x] Alembic initialised; `make migrate` applies migrations
- [x] Dockerfile builds a small production image (non-root user)

### T0.3 Quality tooling
Size: S · Area: backend · Depends on: T0.2
- [x] `ruff` (lint + format), `mypy` (strict on `app/`), `djlint` for templates, `pre-commit` hooks
- [x] `pytest` with coverage; one example test passes; threshold set to 85 % (not yet failing the build while the codebase is tiny)
- [x] `make lint`, `make test`, `make fmt`

### T0.4 UI foundation: Jinja2, HTMX, Tailwind, i18n
Size: M · Area: frontend · Depends on: T0.2
- [ ] Base layout template with navigation (bottom bar on mobile, top bar on desktop), flash messages, empty/error components
- [ ] HTMX vendored in `static/`; `render()` helper returns full page or fragment depending on `HX-Request`, with `Vary: HX-Request`
- [ ] `app.js` allows swapping 422 responses
- [ ] Tailwind built with the standalone CLI (`make css`, watch mode in compose); compiled CSS served from `/static`
- [ ] Babel/gettext configured, `fr` catalogue, `make i18n-extract` and `make i18n-compile`; a test fails if a template contains a hard-coded string flagged by a simple lint rule or a missing translation key
- [ ] Security headers middleware (CSP, `X-Content-Type-Options`, `Referrer-Policy`, `frame-ancestors`)

### T0.5 Continuous integration
Size: M · Area: infra · Depends on: T0.3
- [ ] Single `ci.yml` with change detection (`backend/**`, `infra/**`) and an always-running `ci-gate` job
- [ ] Backend jobs: lint, types, template lint, tests with a PostgreSQL service container, coverage upload, Docker build
- [ ] Only `ci-gate` is a required check on `main`
- [ ] A PR touching only `docs/` passes without running backend jobs

---

## E1 · Backend core (v1)

### T1.1 Data model and migrations
Size: M · Area: backend · Depends on: T0.2
- [ ] Tables `user`, `work`, `work_book`, `work_play`, `entry`, `tag`, `entry_tag`, `companion`, `entry_companion` created through Alembic
- [ ] `work` uses joined-table inheritance with `category` as discriminator (`book`, `play` enabled; full category list defined)
- [ ] Constraints from the spec: `date_end >= date_start`; `date_start` required unless `reading_status = 'to_read'`; `rating_half_points` between 1 and 10; unique `(user_id, lower(name))` on tags and companions
- [ ] `unaccent` extension and an immutable wrapper function; indexes from the spec
- [ ] Migration upgrade and downgrade tested; model tests for each constraint

### T1.2 Authentication abstraction with dev mode
Size: S · Area: backend · Depends on: T1.1
- [ ] `current_user` dependency used by every protected route
- [ ] `AUTH_MODE=dev` creates and uses a fixed dev user
- [ ] The app refuses to start when `AUTH_MODE=dev` and `APP_ENV != local` (tested)
- [ ] Unauthenticated requests to protected routes return 401 or redirect to `/auth/login` depending on mode

### T1.3 Works: service, repository and forms
Size: M · Area: backend · Depends on: T1.1, T1.2
- [ ] Create a book (title, author, publisher, year, pages, ISBN) and a play (title, author, director, company)
- [ ] Update a work; delete refused with 409 while entries exist
- [ ] All queries filtered by `user_id`
- [ ] Pydantic form models validate lengths, year range, ISBN format (lenient)

### T1.4 Search and autocomplete
Size: S · Area: backend · Depends on: T1.3
- [ ] `WorkSource` interface and `InternalWorkSource`
- [ ] `GET /works/search?category=&q=`: case- and accent-insensitive on title and author, prefix matches first, max 10 results
- [ ] Returns an HTML fragment of suggestions (`data-testid` on each item)
- [ ] Index is used (checked with `EXPLAIN` in a test on a seeded dataset)

### T1.5 Entries: service and forms
Size: M · Area: backend · Depends on: T1.3
- [ ] Create an entry on an existing work or create the work inline in the same request
- [ ] Fields: date start, optional date end, rating (half stars, optional), description, favourite, place, reading status
- [ ] Reading status required for books, forbidden for plays; `to_read` allowed without a date
- [ ] Update and delete; deleting an entry keeps its tags and companions
- [ ] Rating conversion helpers (stars ↔ half points) unit-tested

### T1.6 Tags and companions
Size: M · Area: backend · Depends on: T1.5
- [ ] Get-or-create by name (case-insensitive) when saving an entry; several per entry
- [ ] `GET /tags/suggest?q=` and `GET /companions/suggest?q=` return fragments
- [ ] Unique per user; removing a tag from an entry does not delete the tag

### T1.7 Calendar query
Size: S · Area: backend · Depends on: T1.5
- [ ] Service returns entries grouped by day for a month
- [ ] An entry with a date range appears on every day of the range
- [ ] "To read" entries are excluded
- [ ] Months that start or end mid-range are handled (entry spanning two months appears in both)

### T1.8 Isolation and integration test suite
Size: M · Area: backend · Depends on: T1.3 to T1.7
- [ ] A parametrised suite proves user A cannot read, update or delete user B's works, entries, tags, companions on every route
- [ ] Integration tests run against real PostgreSQL in CI
- [ ] Coverage gate is now enforced at 85 %

---

## E2 · User interface (v1)

### T2.1 Layout and navigation
Size: M · Area: frontend · Depends on: T0.4, T1.2
- [ ] Authenticated shell with nav (Calendar, Add, Account), page titles, language attribute
- [ ] Accent colour, category colours, typography chosen and documented in `docs/design.md`
- [ ] Keyboard navigation and focus states checked; contrast meets WCAG AA

### T2.2 Calendar page
Size: L · Area: frontend · Depends on: T1.7, T2.1
- [ ] Monthly grid, Monday first, French labels, `?month=YYYY-MM`
- [ ] Coloured dot per category and up to 3 titles per day, then "+N"
- [ ] Date-range entries visible on each day of the range
- [ ] Previous, next and "today" buttons swap the grid with HTMX and update the URL (`hx-push-url`)
- [ ] Clicking a day opens a side panel (bottom sheet on mobile) listing that day's entries with an "Add" shortcut prefilled with the date
- [ ] Prototype checked on a phone-sized viewport first

### T2.3 Entry form with work autocomplete
Size: L · Area: frontend · Depends on: T1.4, T1.5, T2.1
- [ ] Category selector (book, play) swaps the category-specific fields
- [ ] Work field with debounced autocomplete; selecting a suggestion fills the form
- [ ] "Create « … »" reveals inline fields to create a new work in the same submit
- [ ] Date (or start and end), half-star rating component (works without JS), description, favourite, place
- [ ] Reading status select for books
- [ ] Validation errors re-render the form with field-level messages (422 swap)
- [ ] Playwright scenario: create a book, add an entry, see it on the calendar, then pick the same book from autocomplete next time

### T2.4 Tag and companion inputs
Size: M · Area: frontend · Depends on: T1.6, T2.3
- [ ] Shared "tag input" component: suggestions while typing, Enter or comma adds a chip, chips removable, several values
- [ ] Used for both tags and companions with their own suggestion endpoints
- [ ] Works with the keyboard and screen readers (labelled, announced additions)

### T2.5 Work page
Size: M · Area: frontend · Depends on: T1.3, T2.1
- [ ] Shows the work's details and the list of all its entries (chronological), average rating
- [ ] "Add an entry" prefilled with this work
- [ ] Edit and delete the work (delete explains why it is refused when entries exist)

### T2.6 Entry detail, edit, delete
Size: M · Area: frontend · Depends on: T2.3
- [ ] Entry detail page with all fields
- [ ] Edit reuses the entry form; delete asks for confirmation
- [ ] A simple "to read" list for books

### T2.7 Responsive polish, states and manifest
Size: M · Area: frontend · Depends on: T2.2 to T2.6
- [ ] Layout checked from 360 px phones to wide desktops
- [ ] Empty, loading and error states on every page and fragment
- [ ] Web app manifest and icons so the site can be installed from Chrome on Android (verify current install criteria)
- [ ] Custom 404 and 500 pages

> After E2 you have **J1**: the complete v1 running locally.

---

## E3 · AWS (dev) with Terraform

### T3.1 Prepare the AWS account
Size: S · Area: infra
- [ ] MFA on the root user; an admin IAM Identity Center or IAM user for daily work (not root)
- [ ] AWS Budgets alert configured (and cost alerts by email)
- [ ] Region chosen and written in the README; AWS CLI profile documented

### T3.2 Terraform bootstrap
Size: M · Area: infra · Depends on: T3.1
- [ ] State bucket (S3, versioned, encrypted, locking) created by a small bootstrap
- [ ] Layout `infra/modules/*` and `infra/envs/{dev,prod}`; `terraform plan` works from the laptop
- [ ] `terraform fmt` and `validate` in CI (T0.5)

### T3.3 Network
Size: M · Area: infra · Depends on: T3.2
- [ ] VPC with public and private subnets in two AZs, no NAT gateway
- [ ] Security groups for ALB, app and database (database accepts only the app group)
- [ ] Module reused by dev and prod

### T3.4 Database (RDS PostgreSQL)
Size: M · Area: infra · Depends on: T3.3
- [ ] Instance in private subnets, encrypted, automated backups kept 7 days
- [ ] Master password generated and stored in Secrets Manager
- [ ] Not reachable from the Internet (verified)

### T3.5 App on ECS Fargate behind an ALB
Size: L · Area: infra · Depends on: T3.3, T3.4
- [ ] ECR repository; image pushed manually once to validate
- [ ] ECS cluster, task definition (secrets and config injected), service with 1 task in public subnets (public IP, inbound only from the ALB group)
- [ ] ALB with HTTP :80 listener, target group on `/health`
- [ ] ALB inbound limited to the CloudFront prefix list; listener rule requires the `X-Origin-Verify` secret header
- [ ] Logs in CloudWatch; least-privilege task and execution roles

### T3.6 CloudFront in front of the ALB
Size: M · Area: infra · Depends on: T3.5
- [ ] Distribution with the ALB as origin, secret origin header added
- [ ] Default behaviour: no caching, cookies and query strings forwarded, `Host` not forwarded
- [ ] `/static/*` behaviour cached; static filenames hashed
- [ ] The app works at `https://xxxx.cloudfront.net` including cookies and HTMX requests
- [ ] Direct requests to the ALB URL are refused (403)
- [ ] `BASE_URL` of the app set from the distribution domain

### T3.7 Cognito and login
Size: L · Area: backend + infra · Depends on: T3.6, T1.2
- [ ] User pool (email + password, email verification), app client, hosted UI domain prefix; callback and logout URLs wired to the CloudFront URL by Terraform; self-service sign-up disabled
- [ ] `/auth/login`, `/auth/callback`, `/auth/logout` implement the code flow with PKCE, state and nonce; ID token validated (JWKS, `iss`, `aud`, `exp`, `nonce`)
- [ ] Signed session cookie (`HttpOnly`, `Secure`, `SameSite=Lax`, 14 days)
- [ ] CSRF protection on every non-GET request (token via `hx-headers`); tests for missing and invalid tokens
- [ ] Unit tests with mocked token endpoint and a forged-token test; a manual login on dev works end to end

### T3.8 Continuous deployment to dev
Size: M · Area: infra · Depends on: T3.5, T0.5
- [ ] GitHub OIDC role (least privilege), no AWS keys stored in GitHub
- [ ] On merge to `main`: build image, push to ECR, run Alembic as a one-off ECS task, update the service, wait for stability
- [ ] Failed migration stops the deployment before the service is updated
- [ ] Rollback procedure documented (redeploy previous tag)

### T3.9 Move local data to the cloud user
Size: S · Area: backend · Depends on: T3.7
- [ ] `python -m app.cli claim-user --email ...` attaches the Cognito `sub` to the user row holding local data
- [ ] Documented procedure: `make db-dump` locally, restore to the target database, run the command
- [ ] Tested on a seeded database

> After E3 you have **J2**: the app runs on AWS (dev).

---

## E4 · Production and hardening

### T4.1 Production environment
Size: M · Area: infra · Depends on: T3.8
- [ ] Same modules with production variables, separate resources from dev
- [ ] Deletion protection on the database; backups 7 days
- [ ] Deployment on a version tag with manual approval (GitHub Environments)

### T4.2 End-to-end tests against the deployed app
Size: M · Area: backend · Depends on: T3.8, T2.3
- [ ] Playwright scenario runs after every deployment to dev and fails the pipeline if it breaks
- [ ] Uses a dedicated test user; cleans up its data

### T4.3 Backups, alerts and restore test
Size: S · Area: infra · Depends on: T3.4
- [ ] A snapshot is restored into a temporary instance on dev and verified, then removed
- [ ] CloudWatch alarms for ALB 5xx and unhealthy targets, with email notification
- [ ] Budget alert verified

### T4.4 Documentation
Size: S · Area: docs · Depends on: T4.1
- [ ] README: local setup, tests, deployment, rollback, how to run the CLI
- [ ] Architecture diagram updated; ADRs for the main decisions (HTMX, Cognito flow, no domain, no NAT)

> After E4 you have **J3**: v1 in production.

---

## Later epics (to detail before starting)

| Epic | Content | Version |
|---|---|---|
| E5 · Photos | Client-side resize, presigned S3 upload, thumbnails through Lambda, gallery in the entry, max 5 per entry | v2 |
| E6 · Quotes | Select text to mark a quote, extraction into `quote`, "all quotes of a work" page | v2 |
| E7 · New categories | Concert, museum, film, podcast, opera: one child table and one form section each | v2 |
| E8 · Views and statistics | Year view, chronological list, annual statistics | v2 |
| E9 · Search and filters | Category, rating, tag, free text in descriptions and quotes (PostgreSQL full-text or `pg_trgm`) | v2 |
| E10 · External sources | `WorkSource` providers, raw payload transformation, copy into the database | v2 |
| E11 · Export and import | Full JSON export; Letterboxd CSV import | v2 |
| E12 · JSON API | Thin `/api/v1` routers over the existing services | optional |
| E13 · PWA and Play Store | Trusted Web Activity packaging (needs a domain) | later |
| E14 · English UI | `en` catalogue, language switch | later |
