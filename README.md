# Galala University quality assurance platform

A local-first platform for faculty and program accreditation, evidence management,
course files, and the self-study report (**الدراسة الذاتية**).

The application now uses a Django/DRF backend with durable database records and
session authentication. The earlier FastAPI course generators are retained behind
an authenticated compatibility adapter. The React application saves academic records and study data
through the API; existing browser drafts remain available for explicit migration.

## Start locally

Docker Desktop must be running. Nothing in these commands publishes the project
or connects to university servers.

```sh
# On another computer, first clone the private source repository:
gh repo clone venikss/galala-qa-accreditation-platform
cd galala-qa-accreditation-platform

# Only on a fresh checkout without .env:
python3 scripts/setup_local.py --admin galala-admin

# Build and start the complete local platform:
docker compose up --build -d

docker compose ps

# Export this installation's generated demo logins:
python3 scripts/demo_accounts.py
```

Manually open **http://localhost:8080**. The initial administrator username and
random password are in the private `.env` file. The setup script preserves an
existing `.env`; it does not replace credentials. Change the initial password
through **My account → Change password** after signing in (Django admin also supports `/admin/password_change/`). Do not share or commit `.env`.

The repository includes application source, migrations, tests, dependency locks,
Docker configuration, source templates, qualification/reference documents, seed
scripts and the implementation/workflow PDF guides. Installed dependencies,
local secrets, database/media contents, generated demonstration exports, temporary
verification files and the local student-grades PDF stay outside Git. A fresh
clone creates its own local accounts and data; it does not copy this Mac's login
credentials or database. Fresh local setup automatically creates seven role-demo
accounts, two demo colleges, two programs, three course drafts and one standard-owner
study. Run `python3 scripts/demo_accounts.py` to save the generated logins to
`var/demo/demo-accounts.md`. See [Demo setup](docs/DEMO_SETUP.md) for restart behavior,
existing installations and the empty-setup option. The larger populated academic
demonstration is a separate workflow in [Local demonstration data](docs/LOCAL_TEST_DATA.md).

`seed_platform` registers the supplied catalogs and templates. With the local
demo flag enabled, startup separately creates clearly labelled synthetic starter
records; it does not create official institutional findings. Create
organization records and user memberships through **Organization**. Start with
**My work → Academic records** to maintain semester records, or **Studies → Create
study** to start preparation and collect missing records from its checklist. Use the faculty profile that excludes postgraduate studies when using the
supplied faculty self-study template; standard numbering remains unchanged.

## Architecture

- **Frontend:** React, TypeScript, Vite, Tailwind, React Router, TanStack Query,
  React Hook Form, and Zod. Feature folders are under `frontend/src/features`.
- **Backend:** Django 5.2 LTS and Django REST Framework, organized as a modular
  monolith under `backend/apps`. The API is `/api/v1/`.
- **Database:** PostgreSQL 17 in Compose. SQLite is an explicit development/test
  option, not the production database.
- **Jobs:** Celery and RabbitMQ, with durable job records, retry/recovery,
  cancellation, and separate scanning/document queues.
- **Files:** private persistent storage through Django's storage API. Public
  media serving is disabled. This local setup uses a Docker volume.
- **Documents:** the existing six course generators, source-hashed template
  registry, editable Arabic DOCX reports, and an isolated LibreOffice worker.
- **Upload scanning:** ClamAV; files stay unavailable until accepted. Scanner
  failures never count as acceptance.
- **Local ingress:** Nginx, same-origin sessions/CSRF, security headers and bounded
  request sizes. The published port binds to localhost.

See [architecture](docs/ARCHITECTURE.md), [implementation status](docs/IMPLEMENTATION_STATUS.md)
and the [manual acceptance checklist](docs/MANUAL_ACCEPTANCE.md).
The [record workflow and migration runbook](docs/RECORD_WORKFLOW.md) explains source
review, configured study defaults and preserving existing study records.
Interface translation conventions and checks are in [localization](docs/LOCALIZATION.md).

## Implemented workflows

- Independent academic-period workspaces, reusable records, reviewed source versions
  and explicit study selections; both records-first and study-first entry points.
- Faculty/program scopes, users, memberships, studies, and assignments.
- Versioned framework/template sources and justified applicability decisions.
- Narratives, immutable revision history, evidence versions and reusable citations.
- Independently reviewed non-applicability waivers and server-computed readiness.
- Versioned, independently confirmed collection requirements for exact record codes,
  source periods and reviewed counts; safe unselection and source revision comparisons.
- Completed document exports can become quarantined evidence with snapshot/hash
  provenance; My work includes record assignments, reviews and overdue actions.
- Structured profiles, teams, student/staff/resource data, program specifications,
  qualification descriptions, annual program reports, curriculum mappings and
  assessment observations; bounded CSV/JSON preview and atomic draft intake.
- Reviewed, versioned attainment calculations with cohort/period/method separation;
  stale courses, unreviewed observations and invalid sources are excluded.
- KPI observations and server-calculated percentage formulas; survey summaries.
- Improvement actions with a separate independent verification of measured impact.
- Multiple saved course files, retained editors/SIS preview, private supporting
  attachments, all six course documents and the 13-folder course ZIP.
- Submission, independent approval, frozen snapshots and draft/approved exports.
- Scoped dossiers, evidence registers, artifact checksums, complete binary study
  backups and restoration into a new draft with fresh identifiers and scans.

The supplied originals remain unchanged. The new self-study/review reports follow
source-derived structure and rules. Program specifications follow the supplied
PDF reference sections; seven qualification layouts fill the retained DOCX files.
Annual program reports remain an identified **working layout** until an official
editable source is supplied. All layouts require academic acceptance. The framework filename alone
is not proof that its standards are the current official edition.

## Development and checks

The optional [UI/UX toolkit](docs/UI_UX_TOOLKIT.md) includes installed design skills,
Storybook component previews at `http://localhost:6006`, Arabic/RTL examples,
and Playwright/axe accessibility checks.
The [UI simplification report](docs/UI_UX_IMPLEMENTATION_2026-11-09.md) records
the implemented navigation and responsive fixes; shared patterns are documented
in [the design system](docs/DESIGN_SYSTEM.md).
Role configuration, ownership restrictions and the six account flows are documented
in [role access and flows](docs/ROLE_ACCESS_FLOWS_2026-11-09.md).

Use Python 3.13+ and Node 24. Compose is the complete runtime; native development
is useful for editing but needs a reachable broker/scanner and LibreOffice for
full document behavior.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock -r requirements-dev.txt
.venv/bin/python scripts/normalize_templates.py
.venv/bin/python scripts/prepare_assets.py
cd frontend
npm ci
cd ..

# API with .env loaded; prepares the local development database:
.venv/bin/python scripts/dev_server.py

# In another terminal:
cd frontend
npm run dev
```

The Vite development frontend is `http://localhost:5173`; it proxies API requests
to `127.0.0.1:8000`. `--eager` on the development server is an explicit debugging
option; it does not replace the real worker/scanner and cannot supply LibreOffice.

```sh
.venv/bin/python -m pytest
DATABASE_ENGINE=sqlite .venv/bin/python manage.py check
DATABASE_ENGINE=sqlite .venv/bin/python manage.py makemigrations --check --dry-run
DATABASE_ENGINE=sqlite .venv/bin/python scripts/check_api_schema.py
.venv/bin/pip-audit -r requirements.lock --progress-spinner off
cd frontend
npm test
npm run build
npm audit
npm run api:types
```

Tests include scope/CSRF checks, stale-write conflicts, approval separation,
malware quarantine, missing/tampered files, scoped exports, job cancellation,
backup restoration, actual PDF page-marker parsing and academic calculations.
The headless integration scripts are documented in the status file. They do not
open a browser. Browser acceptance remains a manual step.

## Operations and boundaries

```sh
docker compose logs --tail=100 api worker converter scheduler clamav
docker compose exec api python manage.py recover_exports
docker compose stop
```

`docker compose stop` retains volumes. Do not use `down -v` to stop the platform:
that removes the database and private files. A study ZIP protects one study;
a system backup must cover PostgreSQL and private storage together. See
[operations](docs/OPERATIONS.md).

University SSO, the production domain/TLS, hosting, backup destinations and an
institutional pilot sign-off need university configuration and acceptance. The
current setup is local development. It has not been deployed, subjected to an
independent penetration test, or approved as an official accreditation submission.

Account administration, recovery, scoped notifications, local email and automatic report contents are documented in [ACCOUNTS_NOTIFICATIONS.md](docs/ACCOUNTS_NOTIFICATIONS.md).

For plain-language journeys by role, see [User workflows](docs/USER_WORKFLOWS.md) and the [visual PDF guide](output/pdf/Galala_QA_User_Workflows.pdf).
