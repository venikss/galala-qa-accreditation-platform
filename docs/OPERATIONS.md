# Local operations and later deployment

## Services and credentials

`compose.yaml` is the local application topology. PostgreSQL, RabbitMQ and ClamAV
are private to the Compose network. Only Nginx publishes a localhost port.
The API container applies migrations and idempotently registers catalogs/templates
before Gunicorn starts. Workers wait for API health. Celery beat recovers durable
pending jobs and evidence scans. RabbitMQ 4 control/event queues are exclusive.

The bootstrap administrator is created only when both environment variables are
set and the username does not already exist. Subsequent starts do not reset its
password. Remove bootstrap credentials from the runtime environment after initial
setup if desired; manage passwords through Django's password-change flow.

Do not expose the local `DJANGO_DEBUG=1` configuration publicly. A deployment
needs the real host/origin list, TLS and secure cookies, production secrets,
resource limits, monitoring, retention rules and tested backup storage. The
Railway file is legacy metadata; a single web container is not the complete system.

## Health and recovery

```sh
docker compose ps
docker compose logs --tail=100 api worker converter scheduler clamav
docker compose exec api python manage.py check
docker compose exec api python manage.py recover_exports
```

`/api/v1/health/` checks the database connection and required generated course
templates. It does not certify that a worker is consuming queues. Check worker
logs and a real queued export/scanned upload when validating the full platform.
Scanner errors retain quarantined files; after five automatic attempts an author
can request a rescan in the evidence library. Missing or tampered bytes block
readiness, download or publication as appropriate.

Queued/running exports can be cancelled. Worker output is published only if its
lease still belongs to that running job. An interrupted conversion can complete
its bounded processing after cancellation; its artifact is discarded. Recovery
requeues expired leases, while completed/cancelled jobs stay terminal.

## Study backup versus system backup

A **study-backup ZIP** contains one frozen study and its evidence binaries. Restore
creates a new draft, assigns new identifiers, reconnects citations and course/
dataset references, rescans binaries and clears inherited approvals, impact
verification and nonbaseline applicability exclusions. Imported provenance remains
available for review. It does not restore user accounts or grant memberships.

A metadata JSON contains no evidence binaries. Metadata import is intentionally
limited; academic datasets with versioned sources require the full ZIP restore.

A **system backup** needs PostgreSQL plus private files together. The following
script pauses this project's application services for consistency, leaves the
infrastructure running, and restarts the services that were running beforehand:

```sh
.venv/bin/python scripts/backup_local.py /private/path/galala-backup-YYYYMMDD --stop-app
```

The destination must be new. It contains `database.dump`, `private-media.tar.gz`
and a SHA-256 manifest, with restrictive filesystem permissions. It is not
encrypted: protect the destination and use encrypted off-machine backup storage
when real records are introduced. `.env` and infrastructure secrets need a
separate protected recovery process. No backup destination is configured remotely.

Rehearse restoration into a **new isolated Compose project**, never over the only
copy of live data. Validate both manifest checksums; provision matching database
and application versions; restore the dump using `pg_restore`; restore media
into that project's private volume as UID/GID 10001; apply migrations and start
services. Reconcile row/file counts, checksums, permissions, scanned downloads and
an approved export before accepting recovery. The disposable rehearsal below verifies local recovery. Production recovery
objectives, off-machine custody and an institutional retention schedule still
require university decisions.

## Fonts and document acceptance

The DOCX styles request Times New Roman. The Linux converter bundles Noto and
Liberation fonts, not proprietary Microsoft fonts. The current synthetic PDFs
use fallback fonts (including Noto Arabic). Install university-approved licensed
fonts in the document-worker image before requiring exact typography. Verify
native Word rendering and PDF page counts after that change.

The generated faculty report enforces A4, 12 pt body text, 1.5 line spacing, a
100-page total limit and the supplied per-standard narrative budgets. Budget
validation uses actual rendered PDF destinations, including Writer's encoded
bookmark names; missing markers fail closed. These checks verify pagination,
not academic adequacy or pixel-identical source-template reproduction.

Program specifications use an editable layout aligned to the eight sections of
the supplied PDF references. Qualification descriptions fill seven retained DOCX
layouts, changing only their document XML while retaining package assets/styles.
Both require academic acceptance. The annual program report remains an explicitly
identified working layout because an official editable report source was not
supplied. The self-study contents list is static and needs final editorial QA.


## Repeat isolated engineering qualification

Rebuild the images first. These commands operate locally and never open a browser:

```sh
docker compose build api converter worker scheduler
docker compose up -d
.venv/bin/python scripts/verify_stack.py
.venv/bin/python scripts/rehearse_restore.py /private/path/galala-backup-YYYYMMDD
```

`verify_stack.py` requires this project's healthy Compose infrastructure and local
bootstrap credentials in `.env`. It creates a new database, broker vhost, media
volume and API on **127.0.0.1:18080**, runs records/collection/intake/export/restore
HTTP journeys with real workers, measures a bounded read load, takes a consistent
synthetic backup and rehearses its recovery. It removes its temporary containers,
volume, database and broker vhost. Main records/media stay untouched. If port
18080 is occupied it fails rather than repurposing an existing server.

`rehearse_restore.py` accepts a known private system backup directory and verifies
its inventory/checksums before restoring to uniquely named disposable resources.
No ports are published; no existing database/volume is overwritten. It checks
migrations, evidence/artifact hashes, both kinds of snapshot identity and nonroot
storage writes. Its default report is `var/verification/restore-drill.json`.
Use backups from the matching application generation and retain the matching
image/lock versions as part of the protected recovery kit.

To repeat document conversion checks with the converter image and a writable
verification folder:

```sh
docker run --rm --network galala-qa_default --entrypoint python \
  -e DATABASE_ENGINE=sqlite -e DJANGO_SECRET_KEY=synthetic-verification-only \
  -e VERIFY_CLAMAV_HOST=clamav \
  -v "$PWD/var/verification:/app/var/verification" \
  galala-qa-converter scripts/verify_documents.py

docker run --rm --entrypoint python \
  -e DATABASE_ENGINE=sqlite -e DJANGO_SECRET_KEY=synthetic-verification-only \
  -v "$PWD/var/verification:/app/var/verification" \
  galala-qa-converter scripts/verify_program_documents.py --stress
```

The first command includes course forms when `synthetic_course.json` exists in
the verification directory; use the explicitly synthetic sample. Converted page
images can be checked headlessly with Poppler. These checks do not claim native
Word acceptance. See [ACADEMIC_IMPORT.md](ACADEMIC_IMPORT.md) for intake limits and
[PILOT_RUNBOOK.md](PILOT_RUNBOOK.md) for the real-user handoff.
