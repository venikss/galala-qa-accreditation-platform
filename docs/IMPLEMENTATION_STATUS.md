# Implementation and verification status

Updated 25 October 2026. This is an implemented local platform, with deployment
deferred. No browser was opened. Synthetic qualification results below are
engineering evidence; they are not university acceptance or accreditation claims.

The current local application contains a [LATEST FILES demonstration dataset](LOCAL_TEST_DATA.md)
with seven programs, 31 independent course offerings, seven reviewed study
selections and eight self-studies. The faculty example now includes 12 standards,
54 indicator responses, 151 evidence links and 104 reviewed academic datasets.
Its DOCX/PDF/ZIP exports work with a full-scope template variant. Visible TEST
prefixes were removed from current seed records; simulated provenance remains in
metadata and documentation, and earlier histories remain intact. See the
[faculty export recheck](FACULTY_SELF_STUDY_RECHECK.md). Administrator credentials
are unchanged.

The [program self-study export recheck](PROGRAM_SELF_STUDY_RECHECK.md) fixes raw
catalog/policy objects in exported reports and verifies all 477 seeded catalog
courses. The BDI DOCX/PDF/ZIP example was regenerated with readable course tables.

## Current course-file implementation and recheck

The [course-file recheck](COURSE_FILE_RECHECK.md) supersedes the historical
[34-finding audit](COURSE_FILE_AUDIT.md). All 34 original engineering findings are
closed by implementation changes and normal passing regressions. The six expanded
course requirements and staged specification/complete-file workflow are implemented;
**Weekly Schedule** and **Semester Schedule** retain their names.

The latest automated verification passed **295 backend tests plus 7 subtests**
and **220 frontend tests**, including faculty and program export follow-ups. Build, English/Arabic localization and schema/type checks
passed. Browser usability, real university policy/template acceptance and academic
approval remain pending. Local real-service qualification also passed, including
actual scanning and extraction, approved PDF/ZIP exports, self-study selection,
bounded read load and populated backup/restore verification. Evidence is linked in
the recheck report. University integration and production operations remain out of scope.

## Implemented

| Area | Implementation |
| --- | --- |
| Foundation | Django/DRF modular apps, PostgreSQL, React/TypeScript feature routes, generated OpenAPI contract/types, local Docker services |
| Access | Session/CSRF authentication, scoped memberships, account/profile management, superuser-controlled administrator grants, deactivation/session invalidation, current-password change and private single-use recovery |
| Notifications | Scoped inbox/read state, assignment/review/export events, bilingual private email outbox, bounded retries, configurable deduplicated deadline reminders and current-access delivery checks |
| Evidence | Private file/version records, bounded validation, real ClamAV quarantine/retry, pinned citations, checksums and generated-document provenance |
| Records | Independent faculty/program/year/semester workspaces, assignments/deadlines, immutable revisions, submit/return/review, independent reviewers and stale-write protection |
| Study preparation | Records-first or study-first flow, exact collection inventory by code/type/period/count, independent confirmation, readiness, explicit reviewed-version selection, comparison/update and safe unselection |
| Academic data | Profiles, teams, student/graduate aggregates, staffing/development, resources/safety, program specifications, qualification descriptions and annual reports |
| Intake | Bounded UTF-8 CSV/JSON preview and atomic create-only commit, row errors, duplicate/scope validation, one-hour author-bound previews, idempotent receipts, drafts and revision/audit history |
| Outcomes | Reviewed PLO definitions, curriculum mappings and criterion-based attainment; period/cohort/method/threshold separation; no inference of unique-student results from grades |
| Evaluation | Versioned KPIs, source/denominator validation, stakeholder surveys with limitations, owned improvement actions and independent impact verification |
| Review | Narratives, section/course/dataset history, feedback, applicability/waivers, review/approval workflow, readiness and immutable approved snapshots |
| Documents | Six retained course generators and course ZIP; self-study/review/evidence register/dossiers; editable eight-section program specifications aligned to three supplied PDF references; seven retained qualification DOCX layouts filled from validated records with explicit NQF applicability; exact program record/period selection; bilingual eleven-section annual working report; linked automatic contents with rendered PDF page numbers and cached Word fields |
| Publishing | Durable queued exports, real LibreOffice conversion, cancellation/recovery, checksummed manifests, source hashes pinned to snapshots, export-to-evidence registration requiring fresh scanning/review |
| Recovery | Legacy promotion, complete binary study backup/restore with remapping/fresh review, private consistent system backup and disposable system-restore rehearsal |
| Delivery | Nonroot API/converter, Compose, Nginx headers, dependency locks, CI checks, operations, intake guide and pilot/manual acceptance runbooks |

## Historical platform verification before the course-file recheck

The results below describe the earlier platform qualification. Use the linked
course-file recheck above for the current implementation and automated counts.

- **191 backend tests and 7 template subtests passed** in a writable disposable
  Python 3.13 container against PostgreSQL 17 using the runtime dependency lock.
  Final document-format adjustments also passed the focused academic
  intake/document suite against local PostgreSQL. Earlier full local Python 3.14
  checks passed against both SQLite and PostgreSQL. Starlette 1.x's `httpx2` test
  dependency is now explicit in `requirements-dev.txt`.
- **64 frontend tests passed**. TypeScript/Vite production build, English/Arabic
  localization coverage and warning-free OpenAPI consistency checks passed.
- Python runtime-lock and npm audits reported **no known dependency
  vulnerabilities** at the time of this run. This does not certify absence of
  application vulnerabilities or replace independent security testing.
- Fresh isolated HTTP session/CSRF journeys passed against PostgreSQL, RabbitMQ,
  ClamAV and real Celery/LibreOffice workers. They cover records before studies,
  returned feedback and independent review, dependency remapping, source-version
  pin/update, exact collection confirmation, missing codes, unselection/reselection,
  atomic academic import, selected-record program PDFs, generated evidence scanning
  and provenance, scoped packages, binary study restore and private-path denial.
- The load check completed **200 requests at concurrency 8**, with **zero errors**
  and **61 ms p95** in the isolated local runtime. It is a small read-load check,
  not a university-scale capacity certification.
- A populated synthetic system backup restored into a new private Docker network,
  database and media volume. Full-flow recovery preserved **5 evidence versions, 8 artifacts, 7 study snapshots
  and 2 record snapshots**. The final focused product run preserved its **1 evidence
  version, 3 artifacts and 3 study snapshots**. Recorded bytes/identities/hashes
  matched in both runs.
  Migrations/system checks passed and storage remained writable as UID 10001.
  The main application's backup also passed an isolated migration/permission drill.
- Real conversion passed for four self-study/review variants and all six course
  documents, with institutional narrative/page-budget validation. All six final self-study/review/annual
  DOCX contents maps matched actual PDF destinations; both annual language layouts
  were rendered and inspected page by page. Real ClamAV
  accepted clean content and rejected the harmless EICAR test signature in memory.
- Seven qualification layouts, three specification references and the annual
  working report generated DOCX/PDF successfully. Original source hashes and all
  untouched qualification ZIP parts remain unchanged. Page images were reviewed;
  inherited matrix clipping/split headers and cover subtitle fitting were corrected
  in generated copies. Synthetic long-table cases include **60 courses and 20
  outcomes**, with every course code retained in extracted PDF text. Sampled stress
  pages were inspected; final Word/font acceptance still belongs to the university.
- Docker images were rebuilt and the local Compose schema/catalog registration
  updated after a private backup under `var/backups/before-accounts-notifications-20261024`.
  Native development migrations/catalogs were also updated after a private SQLite
  backup. The local app on `http://localhost:8080`, Django admin access, built
  JavaScript, security headers and all ten new source references passed HTTP checks.
  Synthetic verification uses separate databases, broker vhosts and media volumes;
  its temporary resources are removed. No synthetic university facts are seeded
  into the main database.

Verification results are written under `var/verification`: `record-workflow.json`,
`collection-workflow.json`, `program-intake-workflow.json`, `api-verification.json`,
`accounts-notifications.json`, `loadcheck.json`, `restore-drill-product.json`, `verification.json` and
`program-documents/verification.json` and `contents-verification.json`. These are local test records, not release
certificates. Current commands are in [OPERATIONS.md](OPERATIONS.md).

The account/notification flow additionally passed actual queued delivery to a
private local mailbox, CSRF recovery, single-use reset, session invalidation,
superuser-only administrator changes, scoped inbox hiding and reminder
idempotency. Automatic contents resolved 21 entries in the institutional
self-study and 11 in each annual report language against actual rendered PDF
bookmarks. See [ACCOUNTS_NOTIFICATIONS.md](ACCOUNTS_NOTIFICATIONS.md).

University integrations and production operations are explicitly deferred by the
user. Local development support remains included.

## Remaining acceptance and external work

| Remaining item | What is needed |
| --- | --- |
| Browser/manual acceptance | User-run navigation, keyboard/accessibility, responsive layouts, file inputs, sessions, two-tab conflicts and English/Arabic/RTL checks in [MANUAL_ACCEPTANCE.md](MANUAL_ACCEPTANCE.md) |
| Academic decisions and pilot | Real faculty/program inventory, framework applicability, periods, exclusions, source evidence, attainment methodology and signed pilot results; follow [PILOT_RUNBOOK.md](PILOT_RUNBOOK.md) |
| Official documents | Accept the generated qualification/specification layouts in native Word/PDF; supply/approve an official editable annual program report template. None was found among supplied sources. PDF reference covers say 2025 although filenames contain 2026; provenance preserves this distinction |
| Typography and final editing | University-approved licensed fonts if exact Times New Roman is required, representative long-narrative contents pagination in native Word and academic review of translated framework wording |
| Institution-scale qualification | Representative read/write/large-file/export load, independent security testing, agreed recovery objectives, encrypted off-machine backup custody and an institutional retention/legal-hold policy |
| External integrations | Actual university SIS contract/data mapping, SSO identity provider and optional external mail delivery; the private local email workflow is implemented. Current intake is an explicit local file workflow and attainment consumes reviewed aggregates |
| Deployment, later | Hosting, TLS/domain/origins, secure production settings/secrets, monitoring destinations, storage/backup infrastructure and operating ownership |

The original PDF implementation plan remains at
`output/pdf/Galala_QA_Self_Study_Implementation_Plan.pdf`. It has not been silently
replaced. This file records the current implementation and its practical limits.
