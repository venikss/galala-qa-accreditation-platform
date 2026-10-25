# Course file implementation and recheck

Updated 24 October 2026. This report distinguishes engineering implementation
from browser and academic acceptance. No browser was opened.

Subsequent local-data reset: at the user's request, the old application records,
private media, sessions and database backups were removed and replaced with the
[LATEST FILES test seed](LOCAL_TEST_DATA.md). The earlier two-record inventory
below is historical; it is not the current local dataset. The new seed preserves
curriculum facts while outcomes, teaching, results and decisions are simulated.
On 25 October the current seed presentation was cleaned to remove visible TEST
prefixes, preserving earlier histories and simulation metadata. The faculty study
was populated and its downloads fixed; see the [faculty export recheck](FACULTY_SELF_STUDY_RECHECK.md).
See `var/seed/latest-demo-report.json` for current record links.

## Implemented workflow

**Weekly Schedule** and **Semester Schedule** retain their names. Weekly Schedule
contains teaching topics/hours; Semester Schedule contains session times/rooms.

| Plan area | Implemented result | Verification evidence |
| --- | --- | --- |
| Baseline and migration | Additive records/academic migrations, versioned payload compatibility, stable identifiers, read-only reconciliation command; uncertain source provenance remains unresolved | Migration checks, legacy fixtures and migration-inventory tests |
| Edit/upload safety | Save-before-switch, continued edits during save, session recovery/download, logout clearing, confirmed JSON replacement, protected saved Reset, initiating-course upload identity, per-file retry and stable removal | Course context, output, scan and audit regressions |
| Sources and responsibility | Reviewed catalog/program/policy editions, QA source authority, effective scope/period, canonical offering identity, assignee/reviewer/deadline task version, independent reviewer eligibility and explicit source changes | Course lifecycle/API tests and frontend source/assignment tests |
| Document intake | Private accepted evidence, bounded local PDF/DOCX parsing, durable extraction/retry, original passages/locations, verified proposals, hash-bound idempotent draft commit; real course-template CLO extraction distinguishes PO columns | Intake tests, real-template parser regression and private-scan workflow |
| Outcomes | Multiple explicit PLO links, pinned official wording, unique CLO codes and stable references across matrices/examinations/report | Shared validation fixtures and reorder/removal/replacement regressions |
| Schedules/assessments | Manual schedules, optional verified import, configurable approved weeks/credit/hour limits, dynamic activities, Other descriptions, independent raw maximum marks/course weights and policy totals | Component/domain/API validation and generated document checks |
| Matrices/readiness | Explicit Topic–CLO and CLO–PLO relationships, labeled derived program coverage, coverage gaps, per-row validation, required/optional/N/A distinctions and field/row navigation | Course screen/audit/domain tests; shared UI/API fixtures |
| Examinations/history | Assessment-specific questions/marks/formats/cognitive levels, original uploads/downloads, structured proposal import, previous offerings/year filters, independent exam review and confidential-content access checks | Lifecycle, permission, history, parser and blueprint regressions |
| Results/improvements | Population/grade reconciliation, undefined rates for missing results, non-delivery rationale, grade-file provenance and links to existing owned improvement actions | Report, shared-fixture, lifecycle and snapshot/restore tests |
| Review | Separate specification and complete-file decisions, applicable examination approvals, return feedback, section comments, content-hashed approvals and operational metadata separation | PostgreSQL lifecycle transitions, immutable-snapshot and independence tests |
| Overview and work queues | Lifecycle navigation, exact-course correction links, next actions, readable revision comparison and program/period/assignee/stage/overdue course filters; explicit-stage review queue | Course overview/filter/diff component tests and reviewer-summary API regressions |
| Publishing/handoff | Visible draft/approved status, exact package manifest and evidence versions, cancellation/queue recovery, source/action provenance, scope-aware study selection/comparison/explicit upgrade | Export, collection, selection, backup/restore and worker checks |
| English/Arabic/accessibility | Localized interface copy, read-only editor, required semantics, keyboard source selection and labeled matrix fields | Localization checker, component tests and user acceptance checklist |

This extends the existing Django/DRF, PostgreSQL, React/TypeScript, Celery,
private-evidence and LibreOffice architecture. It does not replace university
systems, deploy a production service or silently approve supplied documents.

## Original audit closure

All 34 original findings have implementation changes and normal regression tests.
The historical [audit](COURSE_FILE_AUDIT.md) retains its original reproduction
details; expected-failure decorators/helpers have been removed after fixing cases.

| Findings | Resolution area |
| --- | --- |
| CF-01, CF-31, CF-32, CF-33 | Canonical period/course/faculty/program identity and actual editor context |
| CF-02, CF-03, CF-04 | Read-only permissions and coordinator-controlled assignment |
| CF-05, CF-07 | Accessible labels/required state and actionable field navigation |
| CF-06, CF-10, CF-11, CF-12 | Report labels, populations, grade reconciliation and undefined rates |
| CF-08, CF-15, CF-21, CF-22 | Stable links, unique outcomes, explicit source updates and preserved offering values |
| CF-09, CF-13, CF-14, CF-16, CF-34 | Per-value/per-row validation, blueprint totals and shared policy rules |
| CF-17, CF-18 | Mandatory readiness distinct from optional template slots |
| CF-19, CF-20, CF-25 | Safe imports, durable navigation and saved-record reset protection |
| CF-23, CF-24, CF-26, CF-30 | Correct upload associations, partial results, snapshot blockers and reference removal |
| CF-27, CF-28, CF-29 | Terminal cancellation, correct queue handoff and approved-versus-draft output |

Additional issues found during recheck were fixed: PostgreSQL nullable row locks;
edits arriving during save-before-switch; confidential examination exposure through
history/evidence/exports/snapshots; nonboolean confidentiality flags; policy pins
without copied policy data; specification-only study selections presented as full
files; source/grade provenance affecting the wrong milestone; CLO row-number
rebinding after replacement; and floating source-template tables overlapping
generated content. Final integration also fixed equivalent academic-year matching
in collection rules, stage submissions missing from My work review queues,
correction links opening the wrong active course, and decorative fallback/empty
paragraphs creating an unwanted trailing PDF page. Source updates now show current
and proposed values, policy rule changes and PLO mappings requiring reconciliation
before explicit confirmation.

## Verification results

The machine-readable result is [course-file-recheck.json](../var/verification/course-file-recheck.json).
It records the final automated counts and local-service checks rather than
copying historical implementation totals into the current result.

### Template compatibility

| Output | Compatibility behavior | Current evidence |
| --- | --- | --- |
| Course Specification | Existing template retained; outcomes, weeks and assessment rows expand without fixed-slot truncation | Synthetic 14-outcome, 16-week DOCX/PDF |
| Course Report | Existing template retained; dynamic assessment rows, population checks and linked improvement actions | DOCX/PDF content and result regressions |
| Course Content Matrix | Explicit topic–CLO and derived PLO coverage; existing explicit reference-standard mappings retained separately | Two-page synthetic PDF and reference tests |
| Teaching and Learning Matrix | Dynamic topic/outcome rows and repeated table headers | Three-page synthetic PDF and row-preservation checks |
| Assessment Matrix | Dynamic outcome rows and existing assessment-format columns | Five-page synthetic PDF and outcome/format checks |
| Exam Blueprint | Structured examination renderer preserves question marks, topic/CLO links and cognitive levels; legacy renderer remains readable | Two-question 50-mark synthetic PDF and legacy fixtures |
| Semester Schedule | Optional manual timetable document included when sessions exist | Generator and package regression tests |

These are compatibility implementations, not academic endorsement of an output
edition. Supplied originals remain untouched. The inherited portrait specification
and report layouts span several pages; final Word/PDF pagination and official
format acceptance remain with academic owners.

- Backend tests use a separate PostgreSQL test database and synthetic records.
- Frontend tests use jsdom; they do not certify browser layout or screen-reader behavior.
- Shared validation fixtures run on both UI and API validators.
- Django/schema/migration checks, generated API types, TypeScript/Vite build and
  localization coverage are checked separately.
- [Synthetic document verification](../var/verification/course-v2/report.json)
  records all six course DOCX/PDF outputs, content checks, hashes and page counts.
  Expanded outcome/week rows and examination question/cognitive content are retained.
- [Arabic sample verification](../var/verification/course-v2-arabic/report.json)
  covers the same six layouts with Arabic course/outcome/topic text. All 47 pages
  across both sample sets were rendered and visually inspected; academic format
  approval remains pending.
- Local real-service verification uses disposable databases, queue namespaces and
  media; it never uses actual university records as test fixtures.

## Data and academic acceptance

Existing revisions, study selections and generated packages are preserved. New
explicit stage submissions require reviewed official sources. A legacy generic
review remains specification-only and cannot be promoted into complete-file
approval by relabeling it. The read-only inventory command is:

```sh
python manage.py audit_course_migration
```

It reports identity conflicts, missing source provenance, duplicate identifiers,
invalid planning content and legacy review scope; it does not guess or rewrite
academic facts. Backup restore removes destination approvals and remaps relevant
references. Academic staff must register and review the institution's actual
catalog, program specification and policy editions before using them authoritatively.
Source corrections use the Academic Data link and existing section comments;
there is no separate correction-request queue.

The read-only local inventory found two existing course records with missing
catalog/program provenance and planning corrections to resolve. They were
preserved; no source editions or academic values were inferred. The inventory is
saved in `var/verification/local-course-migration-inventory.json`.

User/browser checks remain in [MANUAL_ACCEPTANCE.md](MANUAL_ACCEPTANCE.md), including
mobile layout, keyboard/screen-reader use, real source imports, confidential exam
access and final Word/PDF template acceptance. Academic owners confirm assessment
rules, cognitive requirements, evidence applicability, student population meanings
and official document editions. OCR is not an implemented promise; unsupported
scanned formats retain a manual-entry route with explicit extraction warnings.

University integration and production operations remain deferred as requested.
