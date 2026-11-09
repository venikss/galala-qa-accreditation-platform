# Demo accounts for a fresh local installation

A fresh local setup creates seven non-administrator demo accounts and synthetic
starter records. The seed code is in Git. Every installation creates its own
PostgreSQL records and random passwords; a pull does not copy another computer's
database, uploads or credentials.

## First startup

From the repository root, with Docker Desktop running:

```sh
python3 scripts/setup_local.py --admin galala-admin
docker compose up --build -d
python3 scripts/demo_accounts.py
```

Open **http://localhost:8080**. Demo usernames and generated passwords are saved to
**`var/demo/demo-accounts.md`**. The bootstrap administrator login is in `.env`.
Both files are private and excluded from Git. Use separate private browser windows
to test different roles.

| Username | Role and demonstration |
| --- | --- |
| `demo.qc.head` | Reviewer on every current faculty |
| `demo.cs.qm` | Faculty administrator on the demo college |
| `demo.ais.pd` | Program administrator on the demo program |
| `demo.doctor.a` | Author assigned to DEMO101 |
| `demo.doctor.b` | Author assigned to DEMO102 |
| `demo.ext.reviewer` | Viewer on the demo college |
| `demo.std.owner` | Author assigned to the first standard in the demo study |

Starter data consists of two demo colleges, two programs, three course drafts,
one faculty study, course reviewer assignments and a standard-owner assignment.
Open **Academic records** to inspect the assigned courses, or **Studies** and
choose **DEMO standard ownership training**. IDs differ between installations.
No academic approvals, accepted evidence scans or completed reports are fabricated
by this starter seed. Course drafts need content and reviewed sources before
stage submission.

## Restarts and updates

`setup_local.py` enables `GALALA_SEED_ROLE_DEMO=1` in a new local `.env`. API startup
runs migrations, imports source catalogs/templates, then creates the demo if it
is missing. Restarts preserve existing passwords, edited roles, assignments and
academic records. The generated login manifest persists in the private-media
Docker volume; the export command can be run again after rebuilding containers.
If a password is changed through the application, use that new password: the
original seed manifest is not a password recovery service.

Existing `.env` files are preserved. To enable the starter seed on an existing
development installation, set `GALALA_SEED_ROLE_DEMO=1` alongside
`DJANGO_DEBUG=1`, then run `docker compose up --build -d`. Existing demo accounts
are not reset. If those accounts were created before the persistent manifest was
introduced, retain their existing local login file or use administrator password
assistance; hashes cannot be converted back into passwords.

## Empty setup or the larger academic demonstration

For an empty development installation, use:

```sh
python3 scripts/setup_local.py --admin galala-admin --no-demo
docker compose up --build -d
```

The full populated academic demonstration described in
[Local demonstration data](LOCAL_TEST_DATA.md) is a separate seed workflow. Its
scripts and source documents are available in Git, but the completed local
PostgreSQL/media snapshot and generated exports are not. It requires an initially
empty application; disable the starter role demo while creating it. Do not run a
reset command against data you want to keep.

Automatic role-demo creation is disabled unless explicitly enabled. It requires
`DJANGO_DEBUG=1`; keep `GALALA_SEED_ROLE_DEMO=0` outside local development. No shared
or fixed demo password is included in source control.
