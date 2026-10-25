# Academic record intake

Open Records for a faculty/program/year/semester, then Academic data → Import
academic records. This intake creates datasets only. Course file payloads retain
the existing course/SIS mapping workflow; this is not a raw student warehouse or
an automated connection to a university SIS.

Upload UTF-8 CSV or a JSON array, at most 500 records and 2 MB per batch. JSON
objects allow only `kind`, `code`, `title`, `period` and `payload`. All rows use the
currently selected record workspace; ownership, review states and approvals cannot
be imported. Preview applies the same schemas, source validation and duplicate
identity rules as individual authoring and rolls its temporary writes back.

A valid preview is available to its author for one hour. Commit rechecks access,
workspace state, file hash and every record. The whole transaction succeeds or
rolls back; existing records are never overwritten. A successful commit creates
assigned drafts, revision history and an audit receipt. Retrying that preview
returns its existing record IDs. Independent review is still required.

CSV requires unique `kind,code,title,period,source` headers. Additional payload
fields become columns. Separate evidence-version IDs with semicolons. Write PLOs
as `code | description`, one per line in a quoted cell. For nested curriculum,
components or NQF alignment use JSON. Never import spreadsheet formulas as facts.
Text cells are treated as data and are not evaluated.

Synthetic minimal CSV (replace every value with verified data before real use):

```csv
kind,code,title,period,source,mission
profile,SYN-PROFILE,SYNTHETIC PROFILE ONLY,SYNTHETIC-2026,SYNTHETIC SOURCE ONLY,SYNTHETIC MISSION ONLY
```

Program specification payloads include degree, duration, total credit hours,
academic reference, PLOs, curriculum, teaching/assessment strategies, governing
council references and optional requirement components. Use non-overlapping
requirement categories and one required study plan; curriculum and component
credit totals must reconcile to the program total. Outcome references must exist.
Qualification payloads include bilingual names, awarding body, academic standard,
curriculum and NQF alignment. Approved qualification publication additionally
requires council references and alignment for every declared outcome when the
NQF matrix applies. The supplied template makes this conditional on adoption of
Egyptian Academic Standards. A non-applicable matrix needs an explicit reason
in the independently reviewed record; it is never inferred from free text.

Reference selection changes layout provenance, not academic facts. Program PDF
covers state 2025 despite filenames containing 2026. Original filenames and source
hashes are retained. No reference grants approval to a new record.
