# Academic records and self-study preparation

A self-study can start before all records exist. Its report uses reviewed course
files, datasets, evidence, metrics, surveys and improvement records maintained
throughout the academic year. Creating a self-study is not a prerequisite for
maintaining these records.

## Daily work

1. Open **My work → Academic records** and choose the faculty/program, year and
   semester. Reopening the same combination returns the same workspace.
2. Create/edit records through the retained course forms and structured modules.
   Upload evidence there; the normal private-storage, scan and checksum rules apply.
3. Submit a completed record for independent review. A reviewer approves the current
   version or returns it with an explanation. Editing creates a new revision and
   clears current approval; earlier approved revisions remain part of the history.
4. Generate a course document or complete package without creating a self-study.
   Exports appear under **Record exports** and use a frozen record snapshot.

Membership roles remain scoped to faculty/program. Record assignment does not
grant access. My work filters courses by creator/assignee and study assignments by
current user. Reviewers need a separate authorized author to maintain records;
reviewing one's own authored record is blocked even for staff accounts.

## Preparing a study

1. Create a faculty or program study and choose its reporting period. The second
   step confirms the configured framework/template defaults. Authorized staff
   configure these under **Django admin → Records → Study setup policies**.
2. Open **Preparation checklist**, choose a relevant source period and select a
   reviewed record version. Source years may differ from the study's cycle.
   The same course or evidence code from distinct periods stays distinct in the
   study and in its binary backup; dependent datasets keep the exact source IDs.
3. Complete missing records using the checklist link and return to the same study.
   Selecting a course/dataset also resolves its reviewed supporting dependencies.
4. Evaluate standards, cite evidence against requirements, complete sections,
   assign owners, resolve readiness findings and use the existing study review.
5. When a newer shared source is approved, choose its update explicitly. This
   changes the study revision and requires fresh study review. Older snapshots
   and previously exported files retain their exact content.

The latest reviewed version remains selectable while the original has a newer
unreviewed draft. Selected study projections are read-only: edit the shared
original, obtain review and explicitly update selection. Independent record
approval and final study approval are separate decisions.

Institutional studies use only the compatible faculty self-study template.
Program specifications follow the supplied reference sections and qualification
descriptions fill the supplied DOCX layouts. Exports select exactly one program
record and reporting period. Annual program reports remain identified working
layouts. Academic acceptance is required; source originals remain unchanged.
See [ACADEMIC_IMPORT.md](ACADEMIC_IMPORT.md) for previewing CSV/JSON batches into
this workflow as drafts.

## Define and confirm the required academic inventory

Open **Preparation checklist → Required academic records → Configure collection
plan**. An author lists the record types, optional dataset kinds, exact codes,
minimum reviewed counts and exact academic years/semesters. A rule may apply to a
particular source program and framework standard. Counts and required codes are
checked separately for every specified period. Labels and rationale are authored
academic content and retain their entered language.

A different authorized reviewer confirms the academic basis for the plan. Editing
the plan creates an immutable numbered version, removes current confirmation and
returns the study to draft. Confirmation itself also advances the study revision.
New studies cannot pass readiness or approved-only export checks without a
confirmed plan and its complete inventory. Earlier studies keep their original
readiness behavior until they explicitly adopt a collection plan; the checklist
shows the missing-plan warning. The application supplies no invented official
inventory, and confirmation is an academic decision rather than an accreditation
claim. Plan identity, rules and confirmation are included in new study snapshots.

Coverage counts only selected, reviewed records in the exact source scope and
period. Courses must pass specification validation; evidence and academic source
files must still be accepted, available, in date and unchanged. A newer draft of
the shared original does not alter an already reviewed study selection. Rejected,
unreviewed, missing and wrong-period records do not satisfy collection requirements.
A legacy record without source-period or review metadata should first be promoted
to shared records and reviewed. Restored studies require a fresh plan confirmation;
imported source plans are retained in backup provenance rather than trusted.

## Compare and remove selections

Use **Selected record versions → Compare reviewed versions** to review field
changes before explicitly selecting a newer reviewed source. Comparisons show up
to 200 changed fields; consult the original record for the complete content.

**Remove this selection → Unselect record** archives the current study projection
without deleting original records, file bytes, revision histories or snapshots.
The study returns to draft and coverage is recalculated. Removal is refused while
requirement citations, academic datasets, course attachments or action impact
references depend on that projection. Remove those references/selections first.
Reselecting a previously removed source reactivates the same projection identity.

## Register generated documents as evidence

In **Publishing & backup** or **Record exports**, use **Save as evidence** on a
completed export. Registration is idempotent and stays within the export's study
or record workspace. It validates the saved artifact checksum and normal upload
limits, creates a private pending-scan evidence version and retains the export ID,
source snapshot ID/hash/revision, original source approval state and artifact hash.
These details appear under **Generated document provenance**. Source approval is
not copied into evidence approval: scanning and independent review are still
required. Study backups cannot be registered as evidence.

**My work** now includes authored/assigned records, permitted independent review
requests, overdue owned improvement actions and study deadlines. These are in-app
work lists; external email/SMS delivery is not configured.

## Preserve and reuse legacy study records

Schema migrations leave all existing records attached to their original study.
There is no automatic mass conversion or approval carry-over. A legacy promotion
copies a selected record and required dependencies into a same-faculty/program/year
workspace, preserving binary bytes, original records, snapshots and provenance.
Copies are reusable drafts and need independent review again. Repeating the same
import is idempotent. Identity collisions fail without overwriting either record.

Use **Academic records → Reuse existing study records**. Choose the course's
original semester. Existing shared projections should be opened through their
original record rather than imported again.

For a controlled CLI promotion, first take a database/private-storage backup and
replace the placeholders below with the actual IDs and an authorized username:

```sh
# Preview only: the transaction rolls back, including dependencies.
.venv/bin/python manage.py migrate_study_records \
  --workspace WORKSPACE_UUID --study STUDY_UUID --user USERNAME \
  --resource courses --record COURSE_UUID

# Apply the exact same selection as reusable drafts.
.venv/bin/python manage.py migrate_study_records \
  --workspace WORKSPACE_UUID --study STUDY_UUID --user USERNAME \
  --resource courses --record COURSE_UUID --apply
```

Load the intended database environment before these management commands. In Compose,
use `docker compose exec api python manage.py migrate_study_records ...` instead.
Repeat `--record` or `--resource` as needed. With neither option, all study records
are attempted in one transaction; a mixed-semester course set will fail, so promote
those courses separately into the appropriate semester workspaces. Any failure
rolls back the entire selected batch. A migration preview is not a backup.

## Verification boundary

Automated checks cover ownership, independent review, stale revisions, source
pinning, private export access and non-destructive promotion. The user performs
browser/responsive checks in [MANUAL_ACCEPTANCE.md](MANUAL_ACCEPTANCE.md). The
university still approves source editions, coverage, data quality and final reports.

## Repeat the collection API verification without a browser

Use a separate local PostgreSQL database and port; do not point the synthetic
journey at the native development database or an institutional study. Substitute
an authorized local PostgreSQL role for `LOCAL_DB_USER`:

```sh
createdb -U LOCAL_DB_USER galala_collection_http_check
DATABASE_URL=postgresql://LOCAL_DB_USER@127.0.0.1:5432/galala_collection_http_check \
  MEDIA_ROOT="$PWD/var/verification/collection-http-media" \
  CELERY_BROKER_URL=memory:// \
  CSRF_TRUSTED_ORIGINS=http://127.0.0.1:18081 \
  .venv/bin/python scripts/dev_server.py --port 18081

# In another terminal, from the repository root:
.venv/bin/python scripts/verify_collection_workflow.py
```

The private `.env` supplies the explicitly configured bootstrap administrator.
The journey creates clearly synthetic users and data in that isolated database
and writes `var/verification/collection-workflow.json`. Stop only that verification
server and drop only `galala_collection_http_check` after reviewing the result.
The in-memory broker is intentional here: this check validates collection API
behavior and does not qualify scanning, asynchronous document delivery or PDF
conversion. Real-worker checks still require the complete Compose environment.
