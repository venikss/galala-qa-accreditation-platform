# Faculty and program pilot

This is a local acceptance runbook. The software does not certify academic facts,
framework applicability or institutional approval. Run synthetic qualification in
an isolated environment first; use real records only in the agreed pilot scope.

## People and scope

The university pilot owner records the selected faculty, program, reporting years,
semesters, framework edition, included standards and official record inventory.
Assign different people as author and reviewer. Record a faculty administrator,
program administrator and read-only observer. Platform staff manage accounts and
scope; Django staff access is a separate administrative privilege.

| Decision | Owner to nominate | Required acceptance evidence |
| --- | --- | --- |
| Program and period inventory | Program coordinator | Approved course codes, dataset kinds and minimum coverage |
| Framework and exclusions | Faculty QA lead | Edition and reason for every exclusion |
| Outcomes and attainment | Academic owner | PLO definitions, criteria, denominators, thresholds, method version |
| Documents | Authorized academic signatory | Accepted DOCX/PDF layouts and verified council references |
| Evidence and retention | Faculty QA lead and data owner | Sources, access rules, retention/deletion/legal-hold decisions |
| Operations | Designated technical owner | Backup custody, recovery target, incident contact and logs |

## Run the complete journey

1. Create accounts and scoped memberships. Confirm the observer cannot edit and
   an unrelated program cannot read or download pilot data.
2. Open Records for the exact faculty/program/year/semester. Create a course file
   and its accepted source evidence before creating a study. Never import a
   template's sample courses, student totals or approval text as real facts.
3. Create academic profiles, student/staff/resource counts and program records.
   Bulk import CSV/JSON through **Academic data → Import academic records**:
   inspect every preview error, correct the file and commit valid drafts. Confirm
   duplicates fail and no partial batch appears. See [ACADEMIC_IMPORT.md](ACADEMIC_IMPORT.md).
4. Submit records. A different reviewer returns one with feedback, then reviews
   the corrected revision. Verify that a new draft preserves the last reviewed
   source version and cannot silently update a study selection.
5. Create a study, define its collection plan and independently confirm the exact
   codes and source periods. Select reviewed records in Preparation. Confirm a
   missing code or period is reported before report writing starts.
6. Add narratives, pinned citations, KPI source/denominator definitions, surveys
   and improvement actions. Verify returned work, due dates and assignments in
   My work. Independently verify the measured impact of completed actions.
7. Resolve readiness issues and submit for independent approval. Freeze an
   approved snapshot. Change one source record and confirm the old snapshot and
   selected study projection remain unchanged until an explicit update.
8. Export course package, self-study and review report. Select a **specific program
   record and reporting period** for program specification or qualification
   export. Inspect every page in Word and PDF, including Arabic tables, council
   fields, outcome mappings, signature placeholders and long text. Annual program
   report remains a working layout pending an official editable source.
9. Save a completed document as evidence. Confirm it is scanned and requires new
   review; generated provenance must identify its source snapshot and record.
10. Restore a binary study backup into a new draft. Confirm source files survive,
    identifiers are remapped and inherited approvals are cleared. Rehearse a
    private system backup using [OPERATIONS.md](OPERATIONS.md).

## Record the result

For each step record tester, date, scope, expected result, observed result and
issue reference. Keep screenshots in a protected pilot folder, excluding account
secrets and personal student data. Use [MANUAL_ACCEPTANCE.md](MANUAL_ACCEPTANCE.md)
for browser, keyboard, responsive and English/Arabic checks. An automated passing
run is not a substitute for this acceptance.

Release requires the faculty QA lead and technical owner to sign the completed
acceptance record, close material defects, accept document layouts and approve
operating/retention arrangements. No sponsor or signatory is assumed here.
