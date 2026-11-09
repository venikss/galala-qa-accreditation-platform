# Local demonstration data from LATEST FILES

For fresh clones, start with [Portable demo setup](DEMO_SETUP.md). The seven role
accounts and starter records are created by local startup. The larger populated
scenario and IDs described below refer to the prepared local database; they are
not a database snapshot included by Git. Use `setup_local.py --no-demo` for an
initially empty installation before running the full academic seed.

Updated 25 October 2026. Open **http://localhost:8080/home** and sign in. The
faculty self-study is now populated and exported. The presentation update did
not reset the application; it preserved revision histories, source documents,
templates, administrator credentials and existing passwords.

## Faculty self-study and downloads

Open [Faculty self-study publishing](http://localhost:8080/studies/949b3f35-7aa5-413c-8265-d340061b77ab/publishing)
to download the latest completed DOCX, PDF or ZIP. Earlier failed jobs remain in
history. The same generated files are available locally:

- `output/faculty-self-study/Galala_Faculty_Self_Study_2026_2027.docx`
- `output/faculty-self-study/Galala_Faculty_Self_Study_2026_2027.pdf`
- `output/faculty-self-study/Galala_Faculty_Self_Study_2026_2027.zip`

The report covers all 12 institutional standards, including postgraduate studies,
54 indicator responses and 151 requirement-to-evidence links. Its 104 reviewed
academic datasets comprise a faculty profile, four team records, eight student
cohorts, 84 faculty member records and seven facilities/resources records. Six
KPIs, four assigned improvement actions, three survey summaries and 13 scanned
evidence files support the demonstration. The report includes introductory
sections, comparative tables, judgments, narratives, strengths, weaknesses,
improvement plans, an evidence index and an approval record.

The supplied faculty template excludes postgraduate Standard 11. A separately
identified application-derived full-scope variant supports this full study;
the supplied original and its exclusion rules remain unchanged. The derived
variant requires academic-owner acceptance before official use.

## Course and program records

- All ten documents in `LATEST FILES` are retained as safe text extracts with
  original paths and SHA256 hashes. Supplied originals are unchanged.
- Seven programs and 479 source curriculum rows are represented. The selectable
  catalog contains 477 entries: GIT code `E1` has two conflicting titles, so those
  ambiguous rows remain in the source report and are excluded from selection.
- There are 31 independent course offerings: four current workflow scenarios per
  program and three historical AIE/MAT114 offerings for 2023/2024–2025/2026.
- Seven program studies select a reviewed complete course file. Their collection
  plans intentionally require one course each for workflow demonstration; this
  does not claim complete program-accreditation coverage.
- Coursework results, owned improvement actions, confidential examinations and
  independent demonstration reviews are available. The previous-three-offerings
  archive and generated course PDF/ZIP can be inspected in AIE/MAT114.

## Clean presentation and data provenance

Visible `TEST` prefixes have been removed from current seeded titles, accounts,
outcomes, records and newly generated reports. Program demonstration outcomes
use `P1`–`P4`. Immutable earlier revisions, audit entries and exports retain their
original labels; use the latest completed exports for the clean presentation.

Course codes, titles, program names and available curriculum fields originate in
the supplied latest qualification documents. Teaching content, PLOs/CLOs,
assessments, grades, faculty names, headcounts, finances, postgraduate activity,
surveys, research totals and review decisions are **fictional demonstration
data**. No real student records are included. The faculty example models 2,100
undergraduates and 60 postgraduate students, not verified university enrollment.
Removing a visible prefix does not turn these examples into official facts.

Simulation provenance is recorded in the seed manifest, faculty snapshot and ZIP
manifest, and the DOCX document properties. Reference/NARS source candidates are
not verified program-specific PLOs. Demonstration approvals exercise the software
workflow and do not constitute university or accreditation approval.

## Accounts and useful starting points

Your configured administrator login is unchanged. Demonstration usernames are:

| Username | Purpose |
| --- | --- |
| `qa.coordinator` | Coordinate faculty/program quality work |
| `course.author` | Prepare assigned course files |
| `qa.reviewer` | Independently review submitted work |
| `qa.viewer` | Inspect accessible work without editing |

Passwords are unchanged and stored only in the private ignored file
`var/seed/demo-credentials.txt`. Notification email remains disabled for seed
users and the administrator during local testing.

1. Use **My work** for assignments, returned work and the review queue.
2. Open **Academic records → Course files**, then select program and period.
3. Edit a returned file as author; review a submitted specification as reviewer.
4. Open the complete AIE/MAT114 file for mappings, results and historical exams.
5. Open the faculty study and its **Publishing** page for the complete example.

`var/seed/latest-demo-report.json` contains current IDs and record links.
`var/seed/faculty-demo-report.json` records faculty counts, artifact hashes and
download endpoints. `var/seed/presentation-migration.json` checkpoints the
additive cleanup. See [Faculty export recheck](FACULTY_SELF_STUDY_RECHECK.md)
for verification and the download fixes. No browser was opened.

## Refreshing exports without a reset

This creates a new approved demonstration snapshot and regenerates its exports
through the normal application services. It preserves existing course data:

```sh
.venv/bin/python scripts/prepare_faculty_demo.py --exports-only
```

## Repeating the full local reset

**This deletes local application data, non-administrator accounts, private media
and project database backups.** Do not run it to refresh downloads or when you
want to retain manual edits. It is restricted to the local Docker development
database and `/app/media`, and never runs during normal startup.

```sh
.venv/bin/python scripts/build_catalogs.py --latest-only
docker compose build api converter worker scheduler
GALALA_SEED_ROLE_DEMO=0 .venv/bin/python scripts/reset_and_seed_local_demo.py --confirm-local-reset
```

The reset imports the base scenarios and then runs the clean presentation/full
faculty preparation. The separate disposable base-seed rehearsal remains:

```sh
.venv/bin/python scripts/build_catalogs.py --latest-only --output var/seed/latest-catalog.json
.venv/bin/python scripts/verify_stack.py --seed-latest-demo
```

That rehearsal tests the base seed rather than the added full faculty population;
its temporary credentials and reports are replaced by the ordinary reset run.
