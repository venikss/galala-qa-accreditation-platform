# Faculty self-study download and demonstration recheck

25 October 2026. Local implementation and headless verification; no browser was
opened. University integration and production operations remain outside this task.

## Download failures and fixes

1. The faculty study used the full institutional framework, including postgraduate
   Standard 11. The exporter selected the supplied faculty form, which explicitly
   excludes that standard, and correctly stopped with `template_scope_mismatch`.
   The registry now has separately identified application-derived full-scope
   self-study and review variants. Full studies select those variants; the original
   supplied forms, their hashes and their exclusion guard remain intact.
2. The local Nginx gateway retained the API container's previous IP after Docker
   recreated it, producing HTTP 502. The proxy now resolves the service through
   Docker DNS with a short cache and a variable upstream. Syntax and live routing
   checks passed following API recreation.
3. Publishing's fallback filename always ended in `.zip`. It now uses the actual
   job format, while retaining the server-provided filename when available.
4. The report omitted improvement-action owners because snapshots contained only
   owner IDs. Snapshots now freeze the owner's display name, and Arabic reports
   render readable action statuses. A regression verifies that later account-name
   edits cannot alter the frozen report's owner name.

## Populated faculty example

The Faculty of Computer Science and Engineering study covers 2026/2027 with:

| Content | Count |
| --- | ---: |
| Standards, including postgraduate studies | 12 |
| Indicator responses passing readiness | 54 / 54 |
| Requirement-to-evidence links | 151 |
| Reviewed academic datasets | 104 |
| Faculty member records | 84 |
| Student cohorts: seven undergraduate and one postgraduate | 8 |
| Scanned evidence files | 13 |
| KPIs / assigned improvement actions / survey summaries | 6 / 4 / 3 |

Datasets include faculty profile, governance teams, student statistics, staff and
facilities. Narrative sections include introduction, methodology, executive
summary, postgraduate context and conclusion. The study was submitted and
approved by separate demonstration accounts through normal application services.

The exported example is **47 pages**, with a populated contents page, Arabic
tables, all standards, narratives, final assessment matrix, improvement plans,
KPIs, evidence index and approval record. The ZIP contains 20 entries: report and
review DOCX/PDF, an evidence register, frozen study JSON, a manifest and 13 files.
The derived full-scope layout is pending academic-owner format acceptance.

## Presentation cleanup

The additive migration targets the original seed manifest's records and cutoff.
It updates current titles, labels, source versions, dataset revisions, course
payloads and study selections, then records independent reviews. It does not reset
the database, rewrite immutable histories or edit supplied originals.

Current seed accounts are `qa.coordinator`, `course.author`, `qa.reviewer` and
`qa.viewer`. Passwords are unchanged and remain in the private credentials file.
Current faculty downloads have no visible TEST labels; earlier export jobs and
revision histories remain preserved. The existing AIE/MAT114 PDF and course ZIP
previews were also regenerated from the cleaned current course.

The seed remains fictional demonstration data. Provenance is explicit in the
seed report, frozen faculty snapshot, ZIP manifest and DOCX properties. Supplied
curriculum facts are distinguished from simulated staffing, enrollment, teaching,
outcomes, finances, research and decisions. These approvals are workflow examples,
not university approval or accreditation evidence.

## Verification

- Full PostgreSQL backend regression passed **291 tests plus 7 subtests**;
  the frontend suite passed **220 tests**. The focused publishing/presentation
  suite passed 27 tests. Counts and logs are in the verification manifest.
- TypeScript/Vite build and English/Arabic localization checks passed.
- Django system checks passed and no migration drift was detected.
- Actual worker conversion produced DOCX, PDF and ZIP downloads. Each returned
  HTTP 200 with the correct media type, file extension and matching SHA256.
- Coordinator, reviewer and viewer each downloaded all three faculty formats
  successfully through authenticated HTTP requests.
- All 47 report pages were rendered and visually reviewed for Arabic text, table
  layout and pagination. Action-owner/status and approval pages were checked again
  after the final renderer change. Browser acceptance remains with the user.
- Current course, dataset, study, response, evidence, action and account display
  fields were searched; no TEST labels remained. Immutable history was excluded
  from this current-presentation check.

Machine-readable results: `var/verification/faculty-downloads.json`,
`var/verification/faculty-role-downloads.json` and
`var/seed/faculty-demo-report.json`. Artifact hashes refer to the latest completed
exports, not earlier failed or superseded jobs.

## Open the result

Open [Faculty self-study → Publishing](http://localhost:8080/studies/949b3f35-7aa5-413c-8265-d340061b77ab/publishing)
and use the latest completed DOCX/PDF/ZIP jobs. Local copies are under
`output/faculty-self-study/`. Refresh instructions and current accounts are in
[Local demonstration data](LOCAL_TEST_DATA.md).
