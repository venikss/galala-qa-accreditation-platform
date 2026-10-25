# Course file screens and workflow audit

Historical baseline recorded 24 October 2026, before the course-file implementation.
**All 34 original engineering findings are now fixed and covered by normal regression
tests.** See [Course file implementation and recheck](COURSE_FILE_RECHECK.md) for the
current status and evidence. Browser and academic acceptance remain pending; no
browser was opened. University integration and production operations remain out of
scope. The reproduction descriptions and failing counts below are preserved as
historical evidence, not current open defects.

## Historical audit result

The basic course editing and record-review model is useful, but the workflow is not ready to be described as complete. The previous 64 frontend tests all passed because they did not cover these scenarios. This audit identifies **34 distinct findings** across **45 failing desired-behavior checks**. Findings include functional bugs, validation gaps, accessibility problems and missing/unclear workflow controls. They are not all security vulnerabilities.

| Check | Original baseline result |
| --- | --- |
| Existing frontend baseline | 64 passed |
| New frontend audit in strict mode | 44 passed; 37 failed as reproduced findings |
| Full frontend suite with documented expected failures | 108 conventional passes; 37 known expected failures; no unexpected failures |
| New backend audit in strict mode | 8 passed; 8 reproduced failures |
| Related backend tests against PostgreSQL | 63 passed; 8 documented expected failures |
| TypeScript/Vite build and localization coverage | Passed |

At the original baseline, expected-failure tests were deliberately marked strict (`it.fails` / `pytest.mark.xfail(strict=True)`) so CI remained explicit about known defects. These markers have since been removed after the repairs; they are not present as a substitute for passing regressions. **An expected failure is an unfixed case, not evidence that the desired behavior works.** Turning on `COURSE_AUDIT_STRICT=1` runs these as normal failing tests. A repaired case must be promoted to a normal test.

## What makes sense and should be kept

- Academic records can be maintained before any self-study exists. Course offerings are separated by faculty/program, academic year and semester.
- The course editor shares one state across its twelve sections. Identity, credits, assessment timing/marks, teaching topics, CLO selections and derived report values generally connect correctly.
- Specification generation does not require an end-of-semester report. Keeping those stages separate is sensible; the approval labels should reflect the distinction.
- Drafts can be saved while incomplete. Missing required content should block the appropriate submission/export, not destroy the draft.
- Record review is independent: authoring, submission, return-with-feedback, correction and review are distinct actions. Backend access checks still reject viewer edits and cross-program access.
- Revision checks reject stale writes. Failed saves leave the text visible in the current tab, and a late save response for course A does not replace an opened course B.
- Export generation saves changed content before queuing a job and does not queue if that save fails.
- Reviewed records can be selected into a study without silently changing previous approved study copies. Direct editing of selected study copies is refused.
- Supporting files use private versioned evidence and scanning. Retain that model, while fixing how the editor tracks upload identity and status.

## Coverage by screen

Every listed screen was rendered in both English and Arabic in jsdom. This checks component execution, headings and navigation, not visual layout in an actual browser.

| Screen | Additional behavior exercised |
| --- | --- |
| Course file list / creation | Record-only creation in existing tests; viewer controls, author-assignment absence, server assignee eligibility and workspace handoff |
| Course Information | Identity edits, computed credits, academic-year selection, required semantics, read-only behavior and catalog overwrite |
| Course Learning Outcomes | Manual code editing, catalog outcome text sync, accessible selectors, duplicate codes and downstream references |
| Weekly Schedule | Topic propagation, assessed-topic drift, hour bounds and matrix relationships |
| Assessment Methods | Percentage-to-mark/report updates, totals and negative component checks |
| Learning Resources | Reference editing and specification readiness |
| Course Matrix | Outcome toggle, schedule linkage and mappings under unnamed topics |
| Teaching Matrix | Custom method header, method toggles, CLO selections and unnamed topics |
| Assessment Matrix | Selected topic, CLO/value toggles, source-title drift and orphaned mappings |
| Written Exam Blueprint | Mark editing, M/F totals, blank totals and orphaned mappings |
| Course Report | Derived totals, CLO measurement toggles, grade labels/reconciliation and impossible populations |
| Supporting Documents | Folder add/remove, pending-to-accepted behavior in existing tests, cross-course uploads, partial batches and wrong-index removal |
| Generate Documents | Per-document validation in existing tests, save-before-export, failed-save block, reset, in-flight upload, cancellation, timeout destination and reviewed-only UI absence |
| Editor navigation/context | All twelve section links, previous/next, workspace return, faculty label, autosave and course switching |

## Complete finding list

Priority reflects effect on the course workflow. “High” here means risk of lost work, wrong associations, misleading academic output or invalid approval; it does not assert an external exploit.

### CF-01 Academic year shows blank for valid saved values

**Medium priority · UI bug.** A workspace year such as 2026–2027 is absent from the slash-formatted, four-year dropdown. A historical year can also disappear.
**Edit:** Use the offering’s saved year as the authoritative value; include it even when outside the suggested list. Canonicalize periods consistently.

### CF-02 Viewers see Create course file

**Medium priority · Permission UX.** The record screen displays creation controls even when its scope has write=false. The server correctly rejects the attempt.
**Edit:** Hide or disable create/import/assignment actions for readers and reviewers; explain read-only access.

### CF-03 Read-only courses open editable forms

**Medium priority · Permission UX.** A course with write=false still exposes editable fields. The shared autosave service has no permission guard; the server rejects writes.
**Edit:** Open a real read-only view. Check write permission in the editor and save service; do not invite edits that cannot be saved.

### CF-04 No course-author assignment control

**Medium priority · Missing control.** The backend supports eligible assigned_to users, but Course files offers no assignment selector or clear assigned-author display.
**Edit:** Add an assigned-author selector for the intended coordinator role, show responsibility, and require an existing eligible membership.

### CF-05 CLO and matrix controls lack useful accessible names

**Medium priority · Accessibility.** CLO selectors have no associated label or aria-label. The same table-cell-only pattern is present on schedule/matrix/blueprint controls.
**Edit:** Name controls with their row and column, such as Week 2 topic or Topic 3 / C1 / MCQ. Test keyboard and screen-reader use separately.

### CF-06 Grades show internal names

**Low priority · Label bug.** Course Report displays APLUS, BPLUS and similar keys instead of A+, B+ and the familiar grade labels used elsewhere.
**Edit:** Reuse one grade-label formatter across the form, charts, exports and translations.

### CF-07 Required fields are only visually marked

**Medium priority · Accessibility.** The identity form adds an asterisk but does not expose required or aria-required on the input.
**Edit:** Expose required state and connect validation messages to their controls. Keep incomplete draft saving available.

### CF-08 Assessment topic titles become stale

**High priority · Data integrity.** Renaming a schedule topic or selecting another source week leaves the old auto-filled assessment title; the blueprint inherits it. Both changes were reproduced.
**Edit:** Store a separate explicit custom-title override. Otherwise derive the title from the selected week; update linked matrices and blueprint together.

### CF-09 An empty-mark blueprint can be considered ready

**High priority · Validation.** Entering a lecture count with a CLO but no M/F marks bypasses the totals checks. Both frontend and backend accept this case.
**Edit:** Validate required exam totals even when marks are blank. Distinguish an unused topic from a partially completed blueprint.

### CF-10 Impossible student totals can reach report generation

**High priority · Validation.** Completed can exceed started, passed can exceed completed, and feedback can exceed the cohort. Some cases only raise warnings; backend document validation does not reject them.
**Edit:** Apply integer, nonnegative, population-bound and reconciliation rules before report submission and export, with explicit count definitions.

### CF-11 Grade reconciliation uses the wrong total

**Medium priority · Calculation warning.** All displayed grade buckets are passing grades, but the warning compares their sum against completed students. Eight passing grades with ten completed students and two failures triggers a false warning.
**Edit:** Reconcile these buckets with Students Passed, or introduce an explicit failure bucket and reconcile the expanded distribution with completed students.

### CF-12 A blank report claims 100% failure

**Medium priority · Calculation display.** The computed failure percentage becomes 100 when no students have completed and no results have been entered.
**Edit:** Show Not recorded or an undefined rate until the denominator is valid; do not present an invented failure rate.

### CF-13 Negative assessments can cancel to a valid total

**High priority · Validation.** A -10% method plus 60% coursework still meets 10/40/50 totals and passes specification validation on frontend and backend.
**Edit:** Validate each percentage independently before checking totals: finite, numeric and within 0–100.

### CF-14 Credit validation disagrees with saving/export readiness

**Medium priority · Validation mismatch.** A negative component can show a field error while generation is marked ready. Decimal credits have no frontend error but are rejected by the API’s integer validator.
**Edit:** Share the same allowed range and integer/decimal policy across UI/API. Feed blocking field errors into readiness while preserving draft recovery.

### CF-15 Duplicate CLO codes are accepted

**High priority · Validation.** Two outcomes can have the same code and different text; neither frontend nor backend specification validation blocks the ambiguity.
**Edit:** Require unique nonblank CLO codes and clear code/text pairs; keep stable outcome identifiers for dependent mappings.

### CF-16 Schedule limits do not block invalid output

**High priority · Validation.** A 50-hour week raises a frontend error but does not block ready-to-generate status; backend document validation also accepts it.
**Edit:** Validate each numeric schedule field, bounds and totals on the server and connect errors to submission/export readiness.

### CF-17 Identity can show 100% while required fields are missing

**Medium priority · Misleading status.** The completion calculation checks six fields, while generation requires additional fields such as coordinator, course type and level.
**Edit:** Derive mandatory readiness from the same rules used for review/export, and show the missing items.

### CF-18 One valid CLO shows only 1/13 completion

**Medium priority · Confusing workflow.** The specification can be valid with one CLO, while the completion indicator reports roughly 8% because it divides by all thirteen template slots.
**Edit:** Separate required readiness from optional slot usage. Do not imply that all available CLO rows must be filled.

### CF-19 Unrelated JSON silently becomes an empty course

**High priority · Import safety.** The import loader accepts an unrelated JSON object and normalizes it into defaults. The Generate screen replaces the active course with the result.
**Edit:** Validate a recognizable versioned course schema, preview changes and rejected fields, and confirm replacement of an existing course before saving.

### CF-20 Switching courses can drop unsaved edits

**High priority · Data loss.** Edit course A and open B before the 900 ms autosave: A is replaced without being saved or retained as a draft.
**Edit:** Block the switch until saving completes or offer Save / Keep draft / Discard. Add dirty-tab close/reload protection and recovery.

### CF-21 Visiting CLOs can rewrite saved source wording

**High priority · Unintended mutation.** The catalog synchronization replaces existing PO text with the latest static catalog text. In a saved editor, the normal autosave can persist this unrequested change and clear approval.
**Edit:** Pin the source edition and text to the offering. Offer an explicit compare/update action; opening a screen must not silently edit academic content.

### CF-22 Catalog selection can erase the offering semester

**Medium priority · Destructive selection.** Selecting a catalog record with no semester replaces an already entered semester with an empty string. Other missing catalog properties follow the same overwrite pattern.
**Edit:** Keep offering-specific values unless the source supplies an authoritative replacement. Preview identity changes instead of blindly replacing them.

### CF-23 An upload can finish into the wrong course

**High priority · Wrong record association.** Start an upload in A, open B, then let the upload finish. Its reference is added to B. The test uses the same workspace, so normal scope checks would not distinguish the wrong association.
**Edit:** Bind uploads to the initiating course ID and revision. Finish against that record or retain a recoverable pending result; never write through the newly active editor.

### CF-24 A partly failed upload batch loses successful references

**Medium priority · Partial-operation handling.** If file one is registered and file two fails, the UI attaches neither reference. The first file remains in the evidence library rather than in the course; retrying can create duplicates.
**Edit:** Commit each successful reference, show per-file outcomes and retry only failed files, or use an explicit atomic upload transaction.

### CF-25 Reset overwrites a saved course without confirmation

**High priority · Data loss.** Reset clears the active course immediately. The autosave then PATCHes the blank payload into the existing saved course; there is no confirmation.
**Edit:** Remove this action from saved records or replace it with a confirmed, recoverable amendment/reset. Treat legacy local-draft reset separately.

### CF-26 Generate All can run before uploads finish

**High priority · Incomplete output.** The export request can start while a supporting upload is still in progress. The new file is not in the snapshot yet and can be omitted from that package.
**Edit:** Wait for upload completion, saved references and accepted scans. Show blockers before generating the snapshot; never silently omit an in-flight attachment.

### CF-27 Cancelled exports keep polling

**Low priority · Job state.** The generator recognizes failed/succeeded only; a cancelled job is polled thirty times instead of being treated as terminal.
**Edit:** Stop on cancellation, show its reason/status, and offer retry where permitted.

### CF-28 A standalone export timeout points to a study screen

**Medium priority · Wrong handoff.** After the polling limit, the message directs users to study Publishing & backup even though the course may have no study.
**Edit:** Link directly to /records/exports?workspace=... for standalone courses and to the correct study route for study-owned records.

### CF-29 The course generator always requests draft exports

**Medium priority · Missing finalization control.** The saved-course Generate screen always sends approved_only=false and exposes no reviewed-only choice. The backend has an approved-only course-export capability.
**Edit:** Offer clearly separated Preview draft and Generate reviewed version actions. Label the resulting approval status and revision.

### CF-30 Removing a visible file can remove another reference

**High priority · Wrong file removal.** Pending/rejected files are filtered out of the displayed file list. Remove uses the visible index against the unfiltered reference list, so it can remove a hidden pending file and leave the chosen accepted file attached.
**Edit:** Render all references with their scan states and remove by stable version/reference ID. Allow removal and retry of pending/rejected entries.

### CF-31 A course can be approved under the wrong year

**High priority · Period integrity.** The API accepts a payload academic year different from its workspace and the independent reviewer can still approve it. This makes source-period selection and document identity disagree.
**Edit:** Make offering scope authoritative. Normalize year formats, validate scope/period consistency at submission and review, and require an explicit new offering for a different period.

### CF-32 List identity and document identity can disagree

**High priority · Identity integrity.** The outer course_code and payload course_info.course_code can be different after an accepted API update. Different screens/documents can identify the same record differently.
**Edit:** Use one canonical course identity, or synchronize and validate both representations atomically. Apply the same rule to title and code length.

### CF-33 Every editor shows the Computer Science faculty

**Medium priority · Wrong context label.** The header uses a fixed Faculty of Computer Science and Engineering string even when the selected course belongs to another faculty.
**Edit:** Display the selected offering’s actual faculty/program and reporting period in the editor header.

### CF-34 Mappings can pass under unnamed or unselected topics

**High priority · Mapping integrity.** Course, teaching, assessment and blueprint mappings can be filled only in a blank topic while another named topic satisfies the global presence check. All four frontend cases and the backend assessment case reproduce this.
**Edit:** Validate relationships per row/topic: a selected method or exam mark needs a named, in-scope topic and a valid CLO. Reject orphaned mappings rather than checking only that something exists somewhere.

## The workflow edits to make next

### 1 Protect work before changing the flow

Fix Reset/import replacement, unsaved navigation, cross-course uploads, partial-upload results and attachment removal first: CF-19, CF-20, CF-23, CF-24, CF-25 and CF-30. Retain a recoverable draft and identify every async operation by the course that started it. Block snapshot generation while attachments are still being registered or checked (CF-26).

### 2 Make identity and validation authoritative

The offering owns its faculty/program/year/semester and canonical identity. Display those consistently and prevent a payload from claiming a different period or course (CF-01, CF-31, CF-32, CF-33). Share submission/export validation across frontend and backend, including every number and every mapping relationship (CF-09 through CF-16, CF-34). Do not treat warnings as sufficient for impossible totals.

### 3 Give each user a clear job

Add visible assigned-author/responsibility information and assignment controls for the chosen coordinator role (CF-04). Use read-only screens for reviewers/viewers (CF-02, CF-03), with review controls available only when appropriate. Assignment currently identifies responsibility; it does not make the course exclusively editable by that author. Decide that policy explicitly before changing access rules. Keep the independent reviewer rule.

### 4 Separate specification approval from full course-file approval

A new backend test confirms that a course can receive the current Reviewed status after specification review even when its report is incomplete and an All Documents export is invalid. That is not a contradiction in the current code: review validates the specification only. The user-facing status is broader than the validation.

Use explicit stages:

```mermaid
flowchart TD
  A["Coordinator: create the offering and assign the author"] --> B["Author: prepare specification, CLOs, schedule and resources"]
  B --> C{"Independent specification review"}
  C -->|"Changes needed"| B
  C -->|"Approved"| D["During semester: maintain evidence, matrices and exam preparation"]
  D --> E["End of semester: complete results, feedback and improvements"]
  E --> F["Run full-file checklist: validate numbers, mappings and required evidence"]
  F --> G{"Independent complete-file review"}
  G -->|"Changes needed"| E
  G -->|"Approved"| H["Generate the approved course-file package"]
  H --> I["Study team: select the reviewed version for self-study"]
```

Allow a clearly marked specification draft/preview before end-of-semester data exists. Keep exam/blueprint preparation at the relevant point before exams. Completing a full-file review should freeze the exact reviewed contents. Later academic changes create a new draft and require appropriate review again. These stages are recommended edits, not already implemented status options.

### 5 Make the last screen trustworthy

Separate Preview draft from Generate reviewed version (CF-29). Show the exact offering, revision, approval state, included files, pending scans and a direct link to the correct export queue. Handle cancellation immediately and give a valid standalone-course destination after timeout (CF-27, CF-28). Preserve a submitted job across navigation rather than relying on one screen polling for sixty seconds.

### 6 Replace misleading progress with an actionable checklist

Show required items complete, optional items and not-applicable items separately. Do not score thirteen optional CLO slots as thirteen mandatory outcomes (CF-17, CF-18). Describe each blocked item and link to the exact field/topic, not just a broad screen. Render version history as who/when/what changed rather than raw JSON, and keep source-edition updates explicit (CF-21, CF-22).

### Academic choices to confirm before encoding more rules

These are decisions for the academic owner rather than defects proven by the unit tests:

- Which programs/templates require the current fixed fifteen weeks, thirteen CLO slots and 10/40/50 assessment split? Preserve supplied template constraints until an approved alternative is defined.
- Which supporting folders must contain evidence for each course type, and which can be not applicable? Thirteen package folders do not automatically mean thirteen mandatory attachments.
- Which courses need practical/oral assessments, labs or other conditional parts?
- How should a course with zero enrollment or no delivery be documented without inventing positive student counts?
- Who may assign/reassign authors, and should authors edit only assigned courses or all records in their membership scope?
- Should coordinator/assignment-only changes affect academic approval, or be tracked separately from academic content changes? Current generic record updates clear approval.
- Which counts form the denominators for pass, absence and feedback rates? Make them visible to authors.
- Which approved source edition supplies each outcome? Static catalog updates must not silently change reviewed offerings.
- When grade files are imported, preserve the source filename/evidence reference, period/course confirmation and a preview of changes. The present workbook import is a local file action, not a live university integration.

## Reproduction and test maintenance

Frontend known-failure IDs map to the numbered findings. CF-08 and CF-14 each have two cases; CF-34 has four frontend variants. Backend tests repeat six findings at their server boundaries and add CF-31/CF-32. This is why the number of failing checks exceeds the number of distinct findings.

```sh
# Normal frontend suite, including explicit known expected failures:
PATH=/usr/local/bin:$PATH npm --prefix frontend test

# Strict frontend reproduction:
COURSE_AUDIT_STRICT=1 PATH=/usr/local/bin:$PATH npm --prefix frontend test -- \
  src/tests/course-screens-audit.test.tsx \
  src/tests/course-state-audit.test.tsx \
  src/tests/course-output-audit.test.tsx \
  src/tests/course-layout-audit.test.tsx

# Backend course-related checks against a disposable test database:
DATABASE_ENGINE=sqlite .venv/bin/python -m pytest -q \
  backend/apps/records/test_course_workflow_audit.py \
  backend/apps/records/tests.py backend/apps/records/test_collection.py \
  backend/tests/test_security_regressions.py backend/tests/test_web_and_compat.py

# Make the backend known cases ordinary failures:
COURSE_AUDIT_STRICT=1 DATABASE_ENGINE=sqlite .venv/bin/python -m pytest -q \
  backend/apps/records/test_course_workflow_audit.py
```

The same 71 related backend cases were also run against local PostgreSQL using a separate Django test database. Do not run concurrent test processes against the same test database. The runtime app and private records were not used as fixtures.

Tests added:

- [Screen rendering and interactions](../frontend/src/tests/course-screens-audit.test.tsx)
- [State, validation and upload races](../frontend/src/tests/course-state-audit.test.tsx)
- [Generation, reset and file removal](../frontend/src/tests/course-output-audit.test.tsx)
- [Editor navigation and faculty context](../frontend/src/tests/course-layout-audit.test.tsx)
- [Backend approval, identity and validation](../backend/apps/records/test_course_workflow_audit.py)

Source locations reviewed:

- **Entry and roles:** [CourseFiles.tsx](../frontend/src/features/course-files/CourseFiles.tsx), [CourseSerializer](../backend/api/serializers.py), [permissions](../backend/api/permissions.py).
- **Saving and uploads:** [CourseDataContext.tsx](../frontend/src/context/CourseDataContext.tsx), [SupportingDocumentsContext.tsx](../frontend/src/context/SupportingDocumentsContext.tsx).
- **Derived data and validation:** [derive.ts](../frontend/src/utils/derive.ts), [validation.ts](../frontend/src/utils/validation.ts), [catalogs.ts](../frontend/src/utils/catalogs.ts), [backend validators](../backend/generators/common.py).
- **Generation and review:** [GeneratePage.tsx](../frontend/src/pages/GeneratePage.tsx), [record review](../backend/apps/records/revisions.py), [course exports](../backend/apps/records/exports.py).

Machine-readable results: [course-file-audit.json](../var/verification/course-file-audit.json).

## Verification limits

This pass covers the twelve course sections and related entry/review/export flows with unit/component tests and isolated backend tests. It does not claim 100% line coverage or that no other bugs exist. No browser, real user session, real grade import, visual responsive/accessibility session, live scanner/worker export, university integration or production operation was exercised in this audit. Those previously implemented services are not re-certified by these unit tests. The initial baseline tests and this audit are distinct evidence.
