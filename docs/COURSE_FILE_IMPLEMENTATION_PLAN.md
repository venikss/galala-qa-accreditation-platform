# Course file implementation plan

Prepared and implemented 24 October 2026. Status: engineering implementation and
automated regression verification complete; browser and academic acceptance pending.

The current closure evidence is [Course file implementation and recheck](COURSE_FILE_RECHECK.md).
All 34 original engineering findings are fixed and covered by normal regression
tests. The final automated run passed **282 backend tests plus 7 subtests**
and **219 frontend tests**; build, localization and generated schema checks passed.
Local real-service qualification passed with actual scanning, extraction, queued
exports, collection/selection, bounded read load and populated backup/restore checks.
University integration and production operations remain out of scope.

User correction: retain the exact screen names **Weekly Schedule** and
**Semester Schedule**. Their descriptions clarify teaching content versus timetable;
neither screen is renamed by this implementation.

## Outcome and scope

Make a course file a guided, versioned academic workflow from an official course
offering through specification approval, semester evidence, examination preparation,
results, complete-file review and self-study selection.

This plan covers all 34 findings in [the course-file audit](COURSE_FILE_AUDIT.md)
and the six additional requirements: course information sources, PLO/CLO intake,
schedule definitions, dynamic assessments, outcome matrices and examination
blueprints/history. The audit is a historical reproduction baseline. The implementation described below
is delivered; its verified results and remaining academic decisions are distinguished
in the recheck report. Configurable engineering support does not establish academic
approval of a source, policy, template or university process.

In scope: backend, frontend, additive migrations, local document extraction,
existing templates, English/Arabic interface coverage, automated verification and
an acceptance checklist for the user. University integrations, SSO, deployment and
production operations remain deferred. No browser automation is authorized for
this work; the user performs browser acceptance.

## Preserve these foundations

- Keep Django/DRF as a modular monolith, PostgreSQL, React/TypeScript/Vite,
  TanStack Query, existing private storage/scanning, Celery/RabbitMQ and
  LibreOffice document conversion. No framework rewrite or microservice split.
- Extend existing CourseDefinition, CourseRecord, AcademicDataset,
  RecordRevision, RecordReview, evidence versions, template/source versions,
  record snapshots and study selection mechanisms rather than creating a second
  academic-record system.
- Keep incomplete drafts saveable, independent reviewers, revision-checked
  updates, private evidence and immutable historical outputs.
- Keep specification previews available before end-of-semester results exist.
- Preserve supplied template originals. Output adaptations need explicit template
  versions and academic acceptance; a source filename is not proof of approval.
- Course records exist independently of self-study. Studies select exact reviewed
  revisions and do not receive silent changes from edited source records.

## Target user journey

```mermaid
flowchart TD
    Q["QA/program staff: register official sources"] --> R["Verify extracted catalog and PLOs; independently review"]
    R --> O["Coordinator: create offering, assign author/reviewer and deadlines"]
    O --> S["Instructor: prepare specification, CLOs, teaching plan and assessments"]
    S --> SR{"Specification review"}
    SR -->|"Return with comments"| S
    SR -->|"Approve exact version"| D["Delivery: maintain timetable and evidence"]
    D --> X["Before each exam: prepare and review its blueprint"]
    X --> E["End of semester: results, feedback and improvement actions"]
    E --> C["Run complete-file checklist"]
    C --> FR{"Complete-file review"}
    FR -->|"Return with comments"| E
    FR -->|"Approve exact version"| P["Freeze final package and generate documents"]
    P --> ST["Study team selects the reviewed course revision"]
    P --> A["Later correction: new amendment draft"]
    A --> C
```

The diagram is the usual sequence, not a date-based editing lock. Instructors can
prepare later-stage drafts early. Specification changes in an amendment return
through specification review before complete-file approval. Changes to results or
attachments do not silently rewrite the previously approved specification.

## Responsibility and policy

Job descriptions below map to capabilities within existing scoped roles. They do
not require creating a new global role for every university job title.

| Activity | Responsible user | Review or control |
| --- | --- | --- |
| Register catalog/program documents and academic policies | Authorized faculty/program QA staff | Independent academic reviewer |
| Create offering, assign/reassign author and reviewer, set deadlines | Authorized coordinator/program administrator | Membership eligibility and audit event |
| Prepare course specification and semester content | Assigned instructor/coordinator, permitted contributors | Independent reviewer |
| Prepare blueprint and attach examination material | Authorized instructor/examination contributor | Examination review with restricted access |
| Complete results and improvement actions | Responsible instructor | Complete-file review |
| Generate final package | Authorized course user | Approved immutable revision and evidence checks |
| Select course into self-study | Authorized study team member | Existing scope and revision-selection rules |
| Read reviewed content | Eligible viewer | Read-only interface and server authorization |

Before policy-dependent validation is enabled, record these choices with an
academic owner, source and version. Engineering can continue on independent tasks.

| Decision | Proposed behavior until academically confirmed |
| --- | --- |
| Authors edit assigned courses only, or all writable courses in their membership scope? | Preserve current membership-based authorization; assignment indicates responsibility. Do not silently restrict existing access. |
| CLO/PLO structure and permitted multiple mappings | Model multiple links; enable required mapping rules per approved program policy. |
| Teaching weeks, credits and contact/self-study hour definitions | Retain the current template profile for legacy courses; do not apply it universally to new programs. |
| Assessment distribution, raw marks, rounding and examination categories | Versioned policy per program/course type; preserve 10/40/50 only where the existing profile applies. |
| Mandatory evidence and valid N/A cases | Versioned checklist by course type; never equate thirteen folders with thirteen mandatory uploads. |
| Blueprint cognitive framework, distribution, review authority and required fields | Require a policy reference; no invented universal cognitive percentages. |
| History: three academic years or three offered semesters? | Design support for both; proposed default is last three offerings, pending owner confirmation. |
| Results populations, failures, withdrawals, absences and feedback denominators | Store explicit definitions; require consistent counts and handle not-delivered/zero-enrollment cases. |
| Metadata-only changes versus academic amendments | Separate assignment/task audit from academic content revisions; policy determines approval impact. |
| Exam confidentiality and permission to reuse historical material | Restricted by default for confidential exam material; retain current scoped access until explicit examination capabilities are added. |

## Data and API design

Use relational identities and references for data that must be linked or queried;
retain a versioned course payload for form content and immutable snapshots. Final
model names can follow repository conventions. Avoid maintaining competing mutable
copies in the database, catalog JSON and editor state.

| Concept | Implementation direction |
| --- | --- |
| Official course catalog | Extend CourseDefinition with reviewed catalog editions/entries and program/curriculum associations. A faculty course code can have different program placements without being duplicated as unrelated master courses. |
| Official program outcomes | Use reviewed program-specification AcademicDataset revisions as the authority. Pin exact revision, program, effective period and source evidence. Keep qualification/reference-standard outcomes distinct from PLOs. |
| Course offering | Retain CourseRecord in RecordWorkspace. Make canonical identity and scope authoritative; associate the exact catalog entry, program-specification revision, policy and template versions. Keep planned curriculum semester distinct from actual offering semester. |
| Outcomes and mappings | Stable CLO IDs plus separate many-to-many PLO links. Reuse/extend curriculum_mapping records; do not independently maintain the same links in two mutable structures. Include explicit source revision in references. |
| Topics and schedules | Stable topic IDs and week placement; separate Semester Schedule timetable entries from Weekly Schedule teaching content. Retain custom title overrides explicitly. |
| Assessment activity | Stable ID, name, category, timing, raw maximum marks, course weight and CLO links. Refer to it from reports, matrices and blueprints. |
| Examination and blueprint | Examination instance linked to offering/activity, with date/type, exact blueprint revision, topic/CLO/question coverage, marks, cognitive classification and linked private evidence. |
| Reviews | Course-specific stage decisions and immutable approved snapshots, using existing revision/audit infrastructure. Do not change unrelated record review semantics globally. |
| Intake preview | Evidence-version source, parser/schema version, extraction proposals, source locations, warnings, explicit corrections, expiry and idempotent commit receipt. Existing CSV/JSON intake remains available. |

Backend services own authorization, validation, reference checks and transitions.
The UI uses generated API contracts and displays returned field-level errors.
Replace separately maintained readiness rules with server-authoritative validation
results and matching frontend feedback, tested against shared validation fixtures.

Proposed API capabilities: approved-source lookup, compatible course setup,
eligible assignees, assignment, safe source comparison/update, extraction
preview/commit, validation by milestone, stage submit/review/return, examination
history and snapshot export. Choose route names during contract design. All
mutations recheck scope and expected revision; import commits recheck source hashes
and access, and retries must not duplicate records.

Validation results should include a stable code, severity, milestone, field path,
affected document and actionable message. Distinguish saveable incomplete drafts,
blocking contradictions, warnings and approved N/A explanations.

## Delivery phases

### Phase 0 — Baseline, policies and migration contracts

**Deliverables**

- Record the current audit/test baseline without relabeling expected failures as
  fixes. Inventory real payload/schema variants and existing approved snapshots
  using read-only inspection; never use private records as test fixtures.
- Create the policy decision register above and a template compatibility table.
- Specify payload version 2, source provenance, stable identifiers, review-stage
  contracts and compatibility adapters before changing shared state.
- Define a migration report for identity conflicts, ambiguous outcomes, invalid
  totals and missing provenance. Uncertain data is flagged, not guessed.

**Exit:** Work items, policy ownership and schema transitions are documented;
legacy fixtures cover source ambiguity, existing reviews and selected study copies.

### Phase 1 — Protect edits, uploads and permissions

**Dependencies:** Phase 0 baseline. **Audit:** CF-02, 03, 19, 20, 23–26, 30.

**Backend:** Retain revision checks; make attachment changes course-specific and
idempotent. Ensure a save or attachment callback carries its initiating record ID
and expected revision. Exports must check registered evidence and scan state
against the exact frozen package, not only trust the button state.

**Frontend:** Save/preserve dirty content before switching courses; add reload/close
protection and scoped recoverable drafts. Clear recovery caches on logout and
offer recovery only after current-user authorization. Replace destructive Reset
with a confirmed recoverable action for saved records. Validate JSON schema/version
and show replacement differences before import. Show per-file upload/scan outcomes,
commit successful attachments and retry failed items only. Remove files by stable
reference ID. Gate forms, create/import controls and autosave by write permission.

**Acceptance:** Switching within the autosave window loses no work; an upload
started in A cannot attach to B; partial failure preserves successful attachments;
removal affects only the selected file; invalid JSON cannot replace a course;
pending uploads/scans cannot be silently omitted from a final package; readers
cannot initiate edits through the UI or bypass server checks.

### Phase 2 — Authoritative sources, offering setup and assignment

**Dependencies:** Phases 0–1. **Audit:** CF-01, 04, 21, 22, 31–33. **Requirements:** 1–2.

**Backend:** Introduce reviewed catalog versions and pins to reviewed program
specifications. Expose approved compatible source choices, actual offering context
and eligible assignees. Normalize academic-period representation. Prevent outer
and payload identities diverging. Keep source changes explicit and revision-checked.
Use scope/effective-period validation rather than always choosing the latest source.

**Frontend:** Replace bundled catalog authority with API-backed selection. Create a
setup flow: program/period → catalog course → approved source/template/policy →
author/reviewer/deadlines. Show source title, edition, approval and provenance.
Keep official master fields read-only for instructors with a correction-request
path. Preserve valid offering values when source fields are empty. Display real
faculty/program/year/semester and author on every course overview.

**Acceptance:** One verified source can serve many offerings; a different program
cannot be selected; opening a screen never changes source wording; changing a
catalog edition shows differences and dependency impact; assignment does not grant
membership; duplicate offerings are detected under the chosen offering identity.

### Phase 3 — Reviewed document intake and unified CLO/PLO links

**Dependencies:** Phase 2 source contracts. **Audit:** CF-15, 21. **Requirements:** 1–2.

**Backend:** Add bounded PDF/DOCX extraction adapters to the existing intake/evidence
pipeline. Parse only accepted, scanned sources in background jobs with limits on
file size, pages, archive expansion and processing duration. Disable external
resource fetching. Support supplied text-based program/course formats first;
scanned/unsupported files show manual-entry guidance rather than empty success.
OCR, if introduced, remains a proposal requiring human confirmation. No external
AI service or document transmission is required.

Keep extraction proposals separate from records. Capture page/table/paragraph
locations where available, raw wording, uncertain fields, parser version and source
hash. User confirms corrections before commit; normal independent approval still
applies. Prevent duplicate commits and reject changed/expired source previews.

Create one CLO registry and multiple explicit PLO links using existing academic
mapping infrastructure. Preserve original codes and wording. Validate uniqueness,
program ownership, source revisions and references; compare changes before applying.

**Frontend:** QA uploads and verifies a program source once per edition. Instructors
select it, then manually enter CLOs or preview extraction from a course
specification. Show original versus proposed values and unresolved fields.

**Acceptance:** Extraction never grants approval; unsupported scans do not erase
data; source revisions remain pinned after catalog updates; a CLO can have multiple
approved-policy links without duplicate definitions; all outcome views use the same
records; source/course replacement is explicit and recoverable.

### Phase 4 — Teaching plan, timetable and dynamic assessments

**Dependencies:** Phase 2 policies and Phase 3 stable CLO interfaces. **Audit:**
CF-08, 13, 14, 16. **Requirements:** 3–4.

**Schedule:** Keep the name Weekly Schedule. Support manual
topics, activities, CLO links and hours; derive totals from defined components.
Use approved configurable week counts and explain contact versus independent-study
hours. Keep Semester Schedule as the separate timetable for day/time/room/section/instructor,
with optional supporting attachment. Any academic calendar is labeled separately.
Optional file intake uses preview/commit; it never creates a competing schedule.

**Assessments:** Add/edit/archive activities with stable IDs, category and custom
label. Require text for Other. Separate raw maximum marks from course weighting;
define rounding and assessment-group policy. Update all report, matrix and blueprint
consumers rather than replacing only the assessment screen. Show referenced items
before removal and require explicit remapping/archival.

**Acceptance:** A 50-mark project can carry 20% weight correctly; each value is
finite and within its permitted range; weights reconcile to the applicable policy;
negative components cannot cancel into valid totals; topic edits propagate while
intentional overrides remain; invalid hour/credit values block relevant milestones.

### Phase 5 — Clear matrices, coverage and actionable readiness

**Dependencies:** Phases 3–4. **Audit:** CF-05, 07, 17, 18, 34. **Requirement:** 5.

Provide Topic–CLO, CLO–PLO and Assessment–CLO views, with a clearly labeled
Topic–PLO projection where required. Preserve explicit mappings where the official
template calls for them; do not silently replace them with derived facts. Avoid
confusing program outcomes with national standards or qualification outcomes.

Validate each mapping row against actual topics/CLOs/activities. Show untaught,
unassessed, unnamed and stale references as separate actionable issues. Distinguish
coverage from attainment. Provide a milestone checklist with required, optional,
N/A and unresolved items, linked to exact fields. Add meaningful row/column control
labels, keyboard navigation, required semantics and bilingual interface copy.

**Acceptance:** Blank topics cannot satisfy coverage checks; a mapping cannot point
to a deleted outcome; one valid CLO is not scored against thirteen compulsory slots;
readiness and server validation agree; derived relationships are visibly identified;
generated matrices use the same outcome meanings as the editor.

### Phase 6 — Examination blueprints and historical archive

**Dependencies:** Phases 3–5 and examination policy. **Audit:** CF-09.
**Requirement:** 6.

Create an examination instance for a particular offering and assessment activity.
Give its blueprint explicit topic/CLO references, question/subquestion identifiers,
marks, question format and cognitive classification. Keep cognitive level distinct
from question format. Derive examination totals from the selected activity rather
than fixed 10/40 constants. Preview coverage, duration and policy mismatches.

Support manual entry, uploading an original blueprint, optional structured import,
generated DOCX/PDF download and retrieval of authorized originals. Label an uploaded
attachment separately from validated structured blueprint data; attachment alone
cannot satisfy required alignment checks. Retain reviewed versions and examination
papers, model answers and rubrics through private evidence links.

Build history by canonical course and authorized program offering, ordered by
actual period—not filename. Support both last-N-offerings and academic-year filters,
including courses not offered every semester. Display gaps and fewer-than-three
histories honestly. Apply separate capabilities for current confidential exams,
historical exams and answer keys on both listing and download. Copying historical
material creates a new draft and does not inherit approval or release access.

**Acceptance:** Blank required marks block blueprint submission; all question marks
reconcile to the exam maximum and chosen weighting; no orphan topic/CLO references;
cognitive checks use the selected policy; unauthorized users cannot discover or
download restricted papers/keys; import and export preserve stable associations.

### Phase 7 — Reports, staged review and course overview

**Dependencies:** Phases 2–6. **Audit:** CF-06, 10–12, 17–18.

Implement explicit draft/submitted/returned/approved decisions for specification
and complete file, plus examination review. Each approval identifies exact content,
source/policy versions, reviewer and time. Specification approval covers a defined
planning snapshot; end-of-semester edits do not retroactively change it. Academic
planning changes require a new specification review. Complete-file approval checks
its required specification/exam approvals and exact evidence versions.

Expose stage-specific submit/review actions; require independent review and return
feedback. Add section comments, resolution state, revision comparison and role-based
queues. Keep assignment changes in task history unless an explicit policy says
otherwise. Do not implement misleading single Reviewed badges.

Reconcile results with explicit population definitions, nonnegative integer counts
and appropriate grade buckets. Show Not recorded instead of an invented failure
rate. Support not-delivered/zero-enrollment exceptions with reviewed rationale.
Preview grade-file imports with course/period confirmation and source evidence.
Connect improvement actions to existing owned tasks and future-offering follow-up.

Reorganize navigation around Overview, Planning, Delivery & evidence, Examinations,
Results & improvement, Review & package. Reuse existing form components under these
groups. Show owner, reviewer, deadlines, current stage, save status and next action;
filter My work by program/period/assignee/stage/overdue. Reuse notifications with
actionable links and deduplication. No automatic approval from a calendar date.

**Acceptance:** Specification approval remains possible before results; it cannot
be labeled complete-file approval; impossible counts block reporting; no-data reports
show undefined rates; returned work has clear corrections; a prior author cannot
review their own content; later edits cannot alter an approved historical snapshot.

### Phase 8 — Trusted packages and self-study handoff

**Dependencies:** Phases 1–7. **Audit:** CF-26–29.

Separate Preview draft from Generate approved package. Show the exact offering,
stage, revision, template, sources and included evidence before generation. Draft
outputs clearly identify their status. Approved output requires complete-file
approval and snapshot-consistent evidence checks. Handle terminal cancellation,
failure, retry and navigation through the existing durable queue. Timeout links
must point to the correct record-workspace export list.

Adapt generators for dynamic outcomes, weeks and activities through explicit
template renderers. When a selected legacy layout cannot represent the content,
show a compatibility error or an academically accepted overflow layout—never
truncate content. Preserve original templates and prior generated packages.

Update study selection/readiness to distinguish specification evidence from a
complete course file. A study requesting a complete file must select a fully
reviewed revision. Keep existing selected copies and historical study snapshots
unchanged; surface legacy approval limitations for explicit review. Include stage
and source provenance in new snapshots, manifests, backup and restore remapping.

**Acceptance:** Final packages match the approved revision; pending/rejected files
are explicit blockers; cancelled jobs stop polling; standalone exports have valid
destinations; study selections cannot silently advance; new outcome/exam/source
references survive restore without inherited destination approvals.

### Phase 9 — Integrated verification and academic acceptance

**Dependencies:** All prior phases; focused checks also run at every phase.

- Promote each repaired audit expectation to a normal passing regression. All 34
  findings require explicit closure evidence; do not simply remove expected-failure
  markers or weaken assertions.
- Exercise PostgreSQL API workflows with synthetic sources and offerings:
  QA source intake → assignment → specification return/resubmit/approval →
  blueprint review → evidence → report → complete-file approval → export →
  study selection → amendment and explicit update.
- Cover author/reviewer/viewer/admin permissions, cross-program denial, confidential
  exam access, stale writes, concurrent callbacks, upload failures and broker/worker
  retries. Never run concurrent suites against the same disposable test database.
- Verify additive migration/idempotency, legacy payload adapters, all reference
  remapping, frozen snapshots and rollback fixtures. Import the supplied source
  documents as candidates only, never as automatically approved academic facts.
- Run frontend components, backend validators/services, schema/type generation,
  build and localization checks. Test shared validation fixtures for equivalence.
- Generate representative DOCX/PDF/ZIP artifacts, including long tables and RTL;
  inspect rendered pages and manifests. Cover supplied templates and new layout
  compatibility. Do not infer pagination quality from a successful conversion.
- Extend [manual acceptance](MANUAL_ACCEPTANCE.md) for the user: desktop/mobile
  layout, keyboard use, Arabic/English, imports, permissions, review flow and real
  template acceptance. No agent browser opening. Record these gates separately
  from headless automated checks.

**Exit:** Automated checks pass with no remaining CF expected failures; migration
fixtures preserve historical content; artifacts have verified provenance. Mark
browser/academic acceptance pending until the user and academic owners complete it.

## Migration and compatibility sequence

1. Add schema/version fields and compatibility readers before switching writers.
2. Produce a dry-run reconciliation report for legacy records and references.
3. Assign stable IDs deterministically and retain legacy-to-new reference maps.
   Do not merge duplicate CLO codes automatically or guess ambiguous mappings.
4. Convert existing fixed assessment rows into activities preserving their values,
   labels and source keys. Keep invalid legacy values visible with correction tasks.
5. Pin actual known source editions. Mark missing provenance unresolved; a bundled
   catalog or the newest file must not be assumed to be an approved historical source.
6. Preserve original record revisions, selected study copies and artifacts byte for
   byte. New compatibility projections are explicitly labeled and auditable.
7. Map existing generic course approvals only to their demonstrable specification
   review scope. Never manufacture complete-file or examination approval.
8. Enable new editing per migrated course/schema version, with one authoritative
   writer. Retain legacy readers until snapshot/restore/export compatibility passes.
9. On rollback, preserve new drafts for reconciliation; do not drop new data or
   restore an old writer that would silently discard new fields.

Existing offering uniqueness is workspace + course code. Multiple sections or
cross-listed offerings need an explicit identity design before changing that
constraint; timetable sections alone do not justify duplicating the course record.

## Traceability and work order

| Phase | Findings or user requirements closed |
| --- | --- |
| 1: safety | CF-02, CF-03, CF-19, CF-20, CF-23, CF-24, CF-25, CF-26, CF-30 |
| 2: sources/setup | CF-01, CF-04, CF-21, CF-22, CF-31, CF-32, CF-33; requirements 1–2 |
| 3: intake/outcomes | CF-15, CF-21; requirements 1–2 |
| 4: schedules/assessment | CF-08, CF-13, CF-14, CF-16; requirements 3–4 |
| 5: matrices/readiness | CF-05, CF-07, CF-17, CF-18, CF-34; requirement 5 |
| 6: examinations/history | CF-09; requirement 6 |
| 7: reporting/review | CF-06, CF-10, CF-11, CF-12; lifecycle and ownership enhancements |
| 8: package/handoff | CF-26, CF-27, CF-28, CF-29; finalization and self-study integration |
| 9: acceptance | Regression closure, migration checks, artifacts and user acceptance |

Recommended delivery checkpoints:

1. **Safe existing editor:** Phases 0–1; usable existing workflow without known
   destructive behavior. This does not imply the other audit findings are fixed.
2. **Consistent planning:** Phases 2–5; approved source selection, assignment,
   reviewed intake, flexible teaching/assessment entry and coherent mappings.
3. **Complete academic lifecycle:** Phases 6–8; examinations/history, correct
   reporting, staged review and trustworthy final packages.
4. **Accepted course workflow:** Phase 9 plus recorded user/academic acceptance.

Use deliverable-based checkpoints rather than a committed calendar before the
policy choices, document-format coverage and migration inventory are known. Size
backend, frontend, document and verification tasks after Phase 0; include review
and correction time in estimates. Source intake and examination redesign are
substantial features, not small screen edits.

## Primary implementation locations

| Area | Existing files/modules to extend |
| --- | --- |
| Offering/catalog/reference models | backend/apps/records/models.py; backend/apps/academics/models.py; backend/apps/frameworks/models.py |
| APIs, authorization and contracts | backend/api/serializers.py; backend/api/permissions.py; backend/api/views.py; backend/apps/records/serializers.py and views.py |
| Intake and academic validation | backend/apps/records/intake.py; backend/apps/academics/datasets.py; backend/models/course_data.py; backend/generators/common.py |
| Review, snapshots and study links | backend/apps/records/revisions.py; exports.py; selections.py; linking.py; collection.py |
| Course setup and overview | frontend/src/features/course-files/CourseFiles.tsx; frontend/src/features/records; frontend/src/features/academic-data |
| Editor persistence and attachments | frontend/src/context/CourseDataContext.tsx; SupportingDocumentsContext.tsx |
| Screens and relationships | frontend/src/pages/CourseInfoPage.tsx; CLOsPage.tsx; SchedulePage.tsx; AssessmentPage.tsx; matrix pages; BlueprintPage.tsx; course report/supporting/generate pages |
| Shared validation and contracts | frontend/src/types/course.ts; frontend/src/utils/catalogs.ts; derive.ts; outcomes.ts; validation.ts; frontend/src/shared/api |
| Documents | backend/generators; backend/documents; template version rules; scripts/build_catalogs.py as legacy/bootstrap extraction, not runtime authority |
| Verification | frontend/src/tests/course-*-audit.test.tsx; backend/apps/records/test_course_workflow_audit.py; academic document/intake tests; scripts/verify_record_workflow.py; docs/MANUAL_ACCEPTANCE.md |

## Definition of done

- All 34 audited cases are repaired and have normal passing regression checks.
- Each of the six user requirement groups has demonstrated acceptance evidence.
- Official data has traceable ownership, approval and pinned source editions.
- Dynamic records have stable references, safe edits and consistent UI/API rules.
- Specification, examination and complete-file approvals have explicit meanings.
- Approved packages and selected self-study versions remain immutable.
- Legacy records and templates are preserved, with unresolved migration cases visible.
- English/Arabic, accessibility, rendered documents and role journeys have separate
  recorded verification results. User browser/academic checks are not marked passed
  by automated component tests.
- University integration and production readiness are reported as deferred, not
  silently included in completion of this local implementation plan.
