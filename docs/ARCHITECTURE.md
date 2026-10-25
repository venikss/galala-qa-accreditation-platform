# Architecture

The backend remains a Django/DRF modular monolith. Authorization is scoped to
faculty/program memberships, independently for academic record workspaces and
self-study projects. A program membership does not grant another program's or
faculty-wide access. Assignments describe responsibility and deadlines; membership
grants access. University administrators configure organizations and memberships.

Users can start with **My work → Academic records** or create a self-study first.
A `RecordWorkspace` identifies faculty, optional program, academic year and
semester. It owns typed courses, evidence, academic datasets, KPIs, surveys and
improvement actions without requiring a study. Course definitions identify a
faculty course code; period-specific course records retain separate inputs.

Each shared edit creates an immutable `RecordRevision` and clears current
submission/approval. An author submits a version; a different reviewer approves
or returns it with feedback. Any previous author of that record is excluded from
reviewing it. `If-Match` guards shared edits and review transitions. Approving a
record does not approve a self-study.

Course files additionally use content-hashed specification and complete-file
milestones, plus independent examination revisions/reviews. Specification hashes
exclude later results and delivery evidence; complete-file hashes include exact
examination and linked improvement-action contents. A legacy generic course review
only establishes specification scope. Explicit new milestone submissions require
reviewed catalog/program editions; flexible rules require a reviewed policy.
Assignment/deadline changes use their own optimistic task revision and preserve
academic approvals. Generic course updates cannot bypass that assignment endpoint.

Course payload v2 preserves dynamic arrays and stable outcome/topic/activity IDs.
Legacy outcome indices are compatibility representations; stable CLO references
resolve them, and removed identities remain unresolved until explicitly remapped.
Official sources reuse reviewed academic dataset revisions and private evidence.
PDF/DOCX extraction runs locally in a bounded subprocess behind durable intake jobs;
confirmed proposals create drafts and never import approval. Source definitions,
effective periods and approved policy values are checked again at submission.
Weekly Schedule and Semester Schedule retain their existing names and distinguish
weekly teaching content from session times/rooms.

A study pins a framework edition, scope, reporting period and applicability
profile. `StudySetupPolicy` supplies compatible framework/template defaults through
Django admin. Records may be collected before or after study creation and may
cover several source years. The preparation checklist exposes evidence readiness,
missing sections, source selection, evaluation, review and publishing.

`StudyCollectionPlan` is a numbered immutable academic inventory with exact codes,
dataset kinds, counts, programs, standards and source periods. A separate immutable
`CollectionPlanConfirmation` enforces independent review. New studies require a
confirmed and satisfied inventory for readiness; older studies opt in explicitly.
Plans and confirmations enter the frozen study payload. Application defaults do
not invent an official curriculum inventory.

Selection removal marks the projection archived and the source link inactive,
retaining immutable history and file storage. Active managers exclude archived
projections from current study content. Reference checks prevent dangling active
citations and academic dependencies. Reselection restores the original projection
identity. Source-version comparisons run against the immutable source payloads.

`GeneratedEvidence` records an idempotent export-to-evidence registration, including
source snapshot and artifact hashes. The file follows the normal validation,
quarantine/scanning and independent review flow without inheriting source approval.

`StudyRecordLink` selects a reviewed immutable source revision. Selection builds a
study-owned projection for the existing document, readiness and backup pipeline;
these projections cannot be edited directly. Dependencies retain explicit remapped
course/evidence identifiers. A protected source-scope identity keeps repeated
course/evidence codes from different programs or periods distinct inside a study
and survives binary backup/restore. Evidence bytes stay in private storage and their
hashes remain unchanged. Source edits do not modify a selected projection or a
frozen study snapshot. Selecting a newer reviewed version is an explicit,
revision-checked action. The selected source provenance enters new snapshots.

Legacy study-owned records remain valid and are never silently reassigned.
Promotion creates reusable drafts and provenance records, requires review again,
and preserves the original study and snapshots. See the [migration runbook](RECORD_WORKFLOW.md).

```mermaid
flowchart LR
    U[React records and study workspaces] --> N[Local Nginx]
    N --> API[Django / DRF modular monolith]
    API --> DB[(PostgreSQL)]
    API --> FS[(Private evidence and artifacts)]
    API --> R[RabbitMQ]
    R --> S[Celery scan worker]
    S --> C[ClamAV]
    S --> DB
    S --> FS
    R --> D[Celery document worker / LibreOffice]
    D --> DB
    D --> FS
    B[Celery beat: outbox and lease recovery] --> DB
    B --> R
```

| Module | Responsibility |
| --- | --- |
| identity / organizations | Sessions, users, faculties, programs, scoped memberships |
| records | Period workspaces, immutable source revisions/reviews, study selections, legacy promotion |
| frameworks | Immutable source, catalog and template version records |
| studies | Narratives, applicability, waivers, assignments, readiness, snapshots |
| evidence | Private binaries, version identity, scan lifecycle, citations |
| academics | Course revisions, structured datasets, curriculum mappings, attainment |
| selfstudy | Editable report sections and revision history |
| reviews | Review decisions and independent snapshot approval |
| improvement | KPIs, survey summaries, actions and measured-impact review |
| publishing / documents | Durable export jobs, generators, manifests, backup/restore |
| audit | Attribution of content and workflow mutations |

Study mutations lock the study before changing its content, advance its revision and
return it to draft. Versioned editors require `If-Match`; stale saves receive
409 and keep the user's text. An approved export uses the exact approved snapshot
of the current revision. A subsequent edit cannot change an old snapshot.
Independent course exports use an immutable `RecordSnapshot` and the same durable
export jobs, private downloads, generators and document worker, without a fake study.

Approval is distinct from authorship. A reviewer cannot approve their own
narratives, course content, sections, imported study, datasets or improvement
impact. A proposed requirement exclusion requires an independent waiver matching
the exact justification. Imported approvals and reviewer exclusions do not grant
trust in the destination study.

Celery messages are delivery hints. The database retains pending export/scan
requests when the broker is unavailable. A scheduler retries dispatch and recovers
expired document leases. Artifact publication checks the job's lease token, so a
cancelled or superseded worker cannot publish its result. Cancellation does not
forcibly terminate an already running LibreOffice process; that process has a
bounded timeout and its output is discarded.

The document worker opens generated documents from known templates, using a
fresh temporary LibreOffice profile for each conversion. It enforces output size,
total pages and source-template narrative page budgets. Reports carry source
hashes and selected-scope manifests. Downloads recheck stored checksums.

The frontend uses feature routes and TanStack Query for API state. Course editors
retain the existing form components through a persisted course context. Server
sessions are HttpOnly cookies; CSRF tokens are refreshed after login. IndexedDB
and localStorage remain migration sources, not the authority for study approval.
The generated OpenAPI schema/types cover the API; flexible dataset payloads also
receive server-side Pydantic validation.

The local private volume can later be replaced through Django's storage backend
interface. University SSO, external object storage and production operations are
configuration/integration work and are not silently simulated by the local setup.
