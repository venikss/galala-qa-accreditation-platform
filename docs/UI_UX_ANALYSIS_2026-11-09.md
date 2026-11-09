# Galala QA website: UI/UX analysis and simpler flow

**Date:** 9 November 2026 · **Scope:** Analysis only · **Site:** local application at `http://localhost:8080`

**Recommendation:** Keep three permanent destinations—**My work, Academic records, Studies**—and organize the tools inside each workspace around the task the user is completing. Give every screen a clear context, an obvious next action, and access to its existing supporting tools.

No application source, business rules, permissions, academic records, approvals, or exports were changed for this analysis. The proposals below concern navigation, presentation, wording, and discoverability. They are not implemented changes.

## Evidence and coverage

The review inspected the running Docker application and the source that defines its routes, forms, review rules, and document workflows. It captured **90 screen states** across the main audit and detailed form review, with additional authentication and mobile-drawer checks. Evidence is in [the local audit folder](../var/ui-ux-audit/2026-11-09/).

| Area | Coverage |
| --- | --- |
| Global application | My work, study list, record-period entry, account, notifications, organization |
| Academic records | All seven sections: courses, evidence, academic data, metrics/surveys, improvement, record reviews, record exports |
| Self-study | All eleven workspace destinations for a draft program study and an approved faculty study; one indicator in each framework |
| Course editor | All twelve routed sections, plus history, source controls, and the course workflow panel in the source |
| Detailed setup | Both study-creation steps, course-creation form, collection-plan configuration, all twelve available academic dataset forms, faculty/program/membership administration |
| Responsive layouts | Desktop 1440 px, tablet 768 px, mobile 390 px; an additional assessment check at 320 px |
| Arabic | Home, study preparation, and course information at desktop width |
| Automated accessibility | axe checks on 36 screen states; findings grouped below by issue rather than counted as separate defects on every repeated header |

The live account was a local superuser. Other roles were assessed from the permission and workflow implementations and existing role documentation; they were **not independently signed in and walked through**. This is an expert review, not a study with actual instructors or reviewers. No task-time improvement, completion-rate increase, or full WCAG conformance is claimed.

The authenticated audit blocked non-read browser requests after sign-in. The two main capture runs recorded **zero attempted business-data writes** and the main crawl recorded no page JavaScript errors. Saving, returning, approving, uploading, importing, resetting, generating, restoring, and sending password-reset messages were not executed. Existing records supplied the visible states.

The repository has no dedicated `DESIGN_SYSTEM`, `APP_FLOW`, `PRD`, `FRONTEND_GUIDELINES`, `TECH_STACK`, `progress`, or `LESSONS` file under those names. The actual sources used instead were the route files, CSS, implementation status, course-file plan, record workflow, and role guide. No missing product behavior was invented to fill those document gaps.

## What the product already does well

- The records-first and study-first journeys both exist. A user does not need a study to maintain course files or other academic records.
- Course work already has a next-action calculation, independent reviews, source references, field-level issue links, autosave status, manual save, recovery, and revision history. The main opportunity is to make those controls easier to find and understand.
- A preparation checklist already links missing study requirements back to the relevant records. This is the strongest foundation for a simpler study journey.
- Reviewed source selections are explicitly pinned. The website already distinguishes shared originals from study selections and supports comparison, explicit replacement, and safe unselection.
- There are useful searches and filters in specific modules. These should remain in context rather than be replaced by a new global search project.
- Readiness, academic compliance, and approval are separate concepts in the implementation. The revised interface must preserve that distinction.

## The simplest information architecture

### Permanent navigation

| Destination | User's question | What belongs here |
| --- | --- | --- |
| **My work** | “What needs my attention?” | Existing authored/assigned course work, record assignments, review queues, overdue actions, study assignments and deadlines |
| **Academic records** | “Where do I maintain the original information?” | Reporting periods, course files, evidence, academic data, KPIs, surveys, improvement actions, record reviews and record exports |
| **Studies** | “Where do I prepare a particular accreditation study?” | Existing study search, creation, preparation, evaluation, report writing, study review and publishing |
| **Organization** — staff access only | “Where do I manage the organization and access?” | Existing accounts, memberships, faculties, programs and administrator controls |

Notifications, My account, language selection and Sign out remain utility controls in a consistent header. Organization keeps its current role restriction. Course work should retain a clear route back to the parent records or study workspace.

**This does not reduce the product to three features. It makes the existing three entry destinations the stable navigation layer.** All specialized controls remain inside their relevant context.

```mermaid
flowchart TD
    A[Sign in] --> B[My work]
    B --> C[Open an assigned record or review]
    B --> D[Academic records]
    B --> E[Studies]
    D --> F[Choose the reporting context]
    F --> G[Prepare original records]
    G --> H[Existing independent record review]
    H --> I[Generate permitted record documents]
    E --> J[Choose or create a study]
    J --> K[Prepare]
    K --> L[Evaluate]
    L --> M[Write]
    M --> N[Review]
    N --> O[Publish]
    K -->|Complete missing records| F
    H -->|Explicitly select reviewed versions| K
```

These arrows describe the recommended journey, not new access restrictions. Users can move between sections whenever their existing permissions allow it. Draft exports remain available under the current rules.

### Academic records: keep the reporting context visible

Show the already selected **faculty · program/faculty-wide · academic year · semester** in a compact context bar. “Change period” reveals the existing selector/form. Opening or resolving a period remains an explicit user action using the current behavior.

Do not silently choose the latest year, change the selected program, persist a new preference, or create a workspace merely because someone visits the page.

The seven current destinations can be presented as five groups:

| Primary group | Existing destinations retained inside it |
| --- | --- |
| Course files | Course list, create/import course, course overview, editor, history |
| Evidence | Evidence library, original/replacement versions, metadata, scanning and provenance |
| Academic data | All twelve current dataset kinds, document intake, CSV/JSON intake, source management and outcome summaries |
| Metrics & improvement | KPI observations, surveys, improvement actions and independent impact verification |
| Reviews & downloads | Separate Record reviews and Record exports views |

The grouping changes the navigation level, not the records, scope resolution, review endpoints, or export requests. Existing URLs remain usable.

### Studies: five primary stages

Replace eleven equally prominent study links with **Prepare → Evaluate → Write → Review → Publish**. Keep a clearly labeled **Study records** menu and **Study details & team** access alongside them.

| Stage | Existing content |
| --- | --- |
| **Prepare** | Preparation checklist, required academic records, collection-plan configuration and independent confirmation, source periods, approval scope, reviewed selections, comparisons and unselection |
| **Evaluate** | Standards, indicators, guidance, narratives, strengths, weaknesses, compliance judgment, evidence requirements and applicability proposals |
| **Write** | Self-study sections, template guidance, section creation and current manual save behavior |
| **Review** | Study submission, existing review feedback, independent approval, applicability decisions, approved snapshots and amendment |
| **Publish** | Existing report/document choices, formats, scope, draft/approved mode, job progress, cancellation, download and Save as evidence |

**Study records** retains the current study-specific courses, evidence, academic data, metrics/surveys and improvement views. These remain available after approval and must not be replaced with a link to a mutable shared original. **Study details & team** retains the overview, assignments, deadlines and editable study metadata.

Backup, restore, metadata import, and legacy migration remain clearly labeled secondary tools under Publish. The control groups must explain their different effects; they are not interchangeable “restore” actions.

The default study destination should continue to be preparation, which is already where the study list and creation flow lead. The existing Overview remains accessible as a summary; its readiness and assignments should inform the compact Prepare summary rather than create a competing starting point.

### Course files: five groups with explicit review milestones

Use **Overview · Plan · Delivery & exams · Results · Review & downloads** as the main course groups. Within a group, retain the exact existing section names and routes.

| Group | Existing tools retained |
| --- | --- |
| **Overview** | Course identity, source/status information, assigned author, independent reviewer, deadline, next blocking item, stage state, comments and history |
| **Plan** | Course Information, CLOs/Learning Outcomes, Weekly Schedule, Assessment Methods, Learning Resources; Course Matrix, Teaching Matrix and Assessment Matrix as clearly labeled alignment subpages |
| **Delivery & exams** | Semester Schedule, Supporting Documents, Blueprint for Written Exams, specific examination blueprints, evidence associations and historical examination views |
| **Results** | Course Report, SIS import preview/confirmation, results, feedback, staff/report information and linked improvement actions |
| **Review & downloads** | Specification and complete-file workflow controls, feedback/snapshot context, six document generators, complete course package, draft/approved selection and export status |

The recommended instructor journey is:

**Open offering → complete planning → submit specification → independent specification decision → record delivery/exams → complete results/report/evidence → submit complete file → independent complete-file decision → generate the permitted package.**

Specific examination blueprints retain their **own** submit/approve/return process. They must not be absorbed into specification approval or complete-file approval. Review links can lead to the existing blueprint controls from the relevant stage.

Weekly Schedule remains the teaching plan. Semester Schedule remains actual session timing/rooms. Keep both names and their separate data. Similarly, matrix relationships remain editable where they are editable today; grouping them does not convert them into generated read-only outputs.

Keep all tabs available according to current permissions. The next-action link is guidance derived from the existing workflow response, not a new mandatory wizard or new academic gate.

## Role-specific journeys

| Role | Shortest understandable journey | Existing constraints retained |
| --- | --- | --- |
| Author/instructor | My work → offering/record → relevant section → submit for review → respond to feedback | Write scope, source requirements, version checks, separate academic milestones |
| Reviewer | My work → existing review queue → exact work/version context → approve or return with reasons | Independence, assigned reviewer restrictions, required correction comments and readiness checks |
| Program/faculty administrator | Relevant record context or study → existing assignments/coverage → resolve gaps | Membership scope and the existing separation between academic coordination and platform account administration |
| Study writer/coordinator | Study → Prepare → select reviewed records → Evaluate → Write → Review → Publish | Explicit source selection, confirmed collection inventory, applicability review and separate study approval |
| Viewer | Accessible record/study → read content or use currently permitted downloads | No write capability added; current export permissions are preserved |
| Platform administrator/superuser | Organization → Accounts/Memberships/Faculties/Programs | Existing account deactivation, session effects and superuser-only administrator grants |

Do not introduce a student portal, automatic role assignment, a new all-work review service, or new permissions to support this navigation proposal.

## DESIGN AUDIT RESULTS

**Overall Assessment:** The website has the necessary workflows, but their presentation asks users to understand its modules, storage contexts and review stages before they can act confidently. The most valuable changes are a stable navigation shell, explicit record/study context, task grouping, and properly contained large editors.

**Provisional heuristic score: 6/10.** This is an expert judgment, not a measured usability metric. Starting from 10, the principal deductions are navigation/context ambiguity (2), competing actions/density (1), and control labeling/accessibility consistency (1). Responsive matrix failures are a major issue within the navigation/operability finding. The score is not a WCAG score and does not certify other roles or unexercised states.

### PHASE 1 — Critical

| ID / severity | Screen/component: what's wrong → what it should be → why it matters | Evidence |
| --- | --- | --- |
| U01 · 3 Major | **Course matrices and assessment tables:** large content expands the entire page → constrain the content/fieldset chain and give each necessary wide table its own accessible scrolling region → headers, navigation and actions stay reachable while every column is retained. | Course Matrix document width **2594 px in a 1440 px viewport**; Assessment **1080 px at 390 px**; Blueprint **1722 px at 390 px**. [Mobile assessment](../var/ui-ux-audit/2026-11-09/assessment-mobile-viewport.png), [desktop matrix](../var/ui-ux-audit/2026-11-09/matrix-desktop-viewport.png). |
| U02 · 3 Major | **Study navigation:** eleven study links sit beside global navigation, while the course editor uses another shell → keep the three global destinations stable and expose five primary study stages with named supporting menus → people follow their task without interpreting the application's internal structure. | `PlatformApp.tsx` defines eleven study destinations. On mobile, the preparation heading began about **524 px** down the page. [Mobile preparation](../var/ui-ux-audit/2026-11-09/study-preparation-mobile-viewport.png). |
| U03 · 3 Major | **Shared records versus study selections:** similar module names appear in both contexts → display “Original academic record” or “Selected reviewed version” together with the actual source period, revision and access state → users understand which copy they can edit and why a study does not automatically update. | Records and study routes reuse CourseFiles, EvidenceLibrary, AcademicData, Metrics and Improvement; selected sources are explicitly pinned. |
| U04 · 3 Major | **My work:** all matching course rows precede review, other record work and deadlines → group the existing work lists by task and show a compact initial list with access to the remaining existing results → urgent work is discoverable without removing any row or changing the current filter predicates. | Home measured **5585 px** tall on desktop and **8999 px** on mobile in this dataset. [Home screenshot](../var/ui-ux-audit/2026-11-09/home.png). |
| U05 · 2 Minor | **Course orientation:** “Back to QA workspace” and “← Study course files” can both return to Academic records → use the actual destination name and show course/program/period context once → the return path matches what the user is doing. | Both labels pointed to `/records/courses?workspace=…` for the sampled independent offering. `Layout.tsx:87`; `Sidebar.tsx`. |
| U06 · 2 Minor | **Course action hierarchy:** Course overview and Assign author/course overview duplicate access to the same panel; next action is inside an expandable workflow panel → present one compact overview/status strip and the existing next-action link, with assignment/comments as secondary sections → users can see what to do without repeating several “overview” decisions. | `CourseWorkflowPanel.tsx` already computes a next action from stage issues and permissions. Preserve that logic. |
| U07 · 2 Minor | **Study Review:** Submit, Approve and Start amendment have comparable prominence → emphasize the contextually relevant existing action and visually group alternatives → authors and reviewers can distinguish decisions. | Live draft and approved study views; `Reviews.tsx`. **Do not remove an action solely because a new UI assumes it is forbidden:** some current transitions accept more states than their labels suggest. |
| U08 · 2 Minor | **Export/review scope selection:** some forms ask users to type a Standard/Indicator ID → offer human-readable selections from the existing framework while submitting the same stable ID → users recognize a standard instead of recalling an internal identifier. | Study publishing's `selection_id` input and review feedback's `indicator_id` input. No new scope types or export rules are needed. |
| U09 · 3 Major | **Contrast:** pale navigation text and bright-green/white course controls fail contrast checks → apply shared accessible text/action tokens → essential labels remain readable in both shells and languages. | axe reported contrast findings in all **36 scanned states**, often from repeated shell elements. Bright green `#19BE55` with white measured approximately **2.46:1**; existing platform green `#16704B` with white is approximately **6.08:1**. |
| U10 · 2 Minor | **Course catalog toggle:** a narrow click target is difficult to activate → enlarge the hit area without changing selection behavior → users can open the existing combobox reliably. | axe measured **16 × 58 px** and insufficient adjacent spacing in Course Information. Desktop, mobile and Arabic checks flagged the target. |
| U11 · 2 Minor | **Notification accessible name:** visible notification text plus count does not match the explicit accessible name → align the visible/programmatic name and expose the count as supporting information → speech and assistive-technology users encounter consistent labeling. | `NotificationLink` sets `aria-label="Notifications"` over visible label/count. axe flagged `label-content-name-mismatch` in **25 scanned states** with that shared header. |

**Review:** U01–U04 deserve attention before decorative work because they directly affect finding and operating the core workflows. U09 is a shared control-system issue, not a page-by-page recoloring exercise. No irreversible task-blocking failure was demonstrated, so there is no severity-4 finding.

### PHASE 2 — Refinement

| ID / severity | Screen/component: what's wrong → what it should be → why it matters |
| --- | --- |
| U12 · 2 Minor | **Preparation and Overview:** readiness summaries, navigation cards and assignments establish competing starting points → keep Prepare as the task entry and make Overview an accessible summary/details view → one clear route tells people where to begin. |
| U13 · 2 Minor | **Long matrix/blueprint editors:** every topic and its controls is expanded together → use topic sections with one current editing area, a complete overview and an Expand all option → reduce immediate visual load while keeping every editable row, mapping and value. In the sample, Teaching Matrix rendered 792 controls and Assessment Matrix 870; these are rendered-control counts, not required user actions. |
| U14 · 2 Minor | **Academic data:** importing sources, choosing a dataset, adding a record and interpreting attainment compete on the same page → keep dataset choice/list first, reveal the existing entry form when requested, and group intake tools separately → users can choose their intended task before facing its fields. All twelve dataset kinds remain. |
| U15 · 2 Minor | **Evidence:** upload fields and record/version actions compete with the library → make the existing evidence list/search the primary surface and reveal upload/version metadata controls in a focused section → users can find a document before deciding to replace or edit it. Keep scan state, confidentiality, dates and provenance visible when relevant. |
| U16 · 2 Minor | **Writing/report forms:** several long section editors appear simultaneously → provide a section index, one expanded working section and visible save/dirty state → authors retain orientation. Collapsing a section must not discard its local state or change when it saves. |
| U17 · 2 Minor | **Backup/publishing tools:** reports, metadata backup, binary ZIP backup, import into the current study, and restore into a new draft appear together → separate “Documents” from clearly named “Backup & restore” tools → people understand which action creates a file and which changes study data. Keep their different effects intact. |
| U18 · 2 Minor | **Terminology:** Academic records/Records, All studies/Studies, several course-return labels, and technical identifiers vary → standardize destination wording and expand academic abbreviations once → users can match a link to its destination. Keep established names such as Weekly Schedule and Semester Schedule. |
| U19 · 1 Cosmetic | **Two visual systems:** platform controls/cards and course controls differ substantially in color, radii, typography and density → share semantic tokens and common shell treatments while preserving the established university identity → moving between modules feels like continuing the same job. |

**Review:** These changes should follow the navigation and overflow fixes. They mostly change how much is presented at once. They must preserve unsaved values, autosave guards, source identity and exact submitted payloads.

### PHASE 3 — Polish

| ID / severity | Screen/component: what's wrong → what it should be → why it matters |
| --- | --- |
| U20 · 2 Minor | **Mobile navigation drawer:** focus stayed on Menu after opening; pressing Escape left the drawer open, and the trigger had no `aria-expanded` → expose its expanded state, manage focus appropriately and provide predictable keyboard dismissal → the mobile navigation can be operated confidently. The existing Close control remains available; this is not a claim of a trapped user. [Recorded keyboard check](../var/ui-ux-audit/2026-11-09/keyboard-public.json). |
| U21 · 1 Cosmetic | **My work and notifications:** large stacks of low-priority/empty content compete with active tasks → condense empty groups and progressively reveal the returned rows while retaining all existing filters/read controls → the page becomes easier to scan. Do not add a new backend pagination project under this proposal. |
| U22 · 1 Cosmetic | **Status/help text:** several screens repeat lengthy process explanations → keep the immediate instruction near the current control and put extended guidance in accessible expandable help → users can act while preserving important academic warnings. |
| U23 · 1 Cosmetic | **Loading/save feedback:** different modules present status differently → standardize the appearance of existing saving, saved, failed, scanning, queued and running states → users learn one visual language. “Autosave enabled” must not replace the actual save result. |

**Review:** Animation, shadows and decorative changes have lower value than clear status, readable controls and predictable keyboard behavior. Dark mode was not found as a current feature; adding it is outside this functionality-preserving proposal.

### DESIGN_SYSTEM UPDATES REQUIRED

These are proposed semantic mappings, not applied CSS changes:

| Proposed token/component | Existing basis and proposed use |
| --- | --- |
| `color.action.primary` | Use the existing darker platform action green for text-bearing primary controls; retain bright brand green for suitable accents rather than white-on-green small text |
| `color.text.primary`, `color.text.secondary`, `color.text.onAction` | Unify platform/course text roles and verify against their actual backgrounds; avoid the failing pale navigation label color |
| `space.control`, `space.section`, `space.page` | Define a consistent spacing scale from existing values; reduce duplicated top-of-page framing rather than compressing dense forms |
| `size.hitArea.minimum`, `size.hitArea.touch` | Meet applicable 24 px target/spacing requirements; use approximately 44 px as the preferred touch-control design target where practical |
| `WorkspaceContextBar` | Existing faculty/program/period/course/study values plus truthful source/revision/access state |
| `TaskGroupNavigation` | Present the proposed groups while preserving current routes and direct links |
| `WorkflowStatusStrip` | Display existing next-action/stage/status data; keep readiness, compliance, scan state and approval separate |
| `ScrollableEditorRegion` | Contain wide tables, provide a name and keyboard access, and preserve readable headers/row labels |
| `SectionDisclosure` | Reveal long forms/topic editors without dropping unsaved state or changing save timing |

The current platform tokens are in `features/platform/platform.css`; course tokens are in `tailwind.config.js` and utility classes. A shared token document should record agreed values before implementation. Introducing a new component library or redesigning the brand is not required for this analysis.

### IMPLEMENTATION NOTES FOR BUILD AGENT

No implementation is authorized by this analysis. If it is requested later, keep the work confined to the presentation layer and use the preservation ledger below as acceptance criteria.

| Location | Presentation work | Preserve exactly |
| --- | --- | --- |
| `features/platform/PlatformApp.tsx` | Keep global navigation stable; group the eleven study links into five stages/support menus | All existing routes, query context, authentication gates, permission checks and study loading |
| `features/records/Records.tsx` | Compact reporting-context bar and grouped record subnavigation | Explicit workspace resolution and all current workspace/study/program/year query parameters |
| `features/records/Home.tsx` | Group existing task lists and existing course filters; reduce the initial stack of rows | Current authored/assigned/reviewer matching predicates and all accessible results |
| `components/Layout.tsx`, `components/Sidebar.tsx` | Consistent context/return labels, grouped course navigation, accessible drawer behavior | Active course identity, read-only mode, manual save, recovery and current return destinations |
| `components/PageFrame.tsx`, matrix/blueprint pages | Apply zero minimum inline size through shrinking layout ancestors; contain wide editors using the proposed scrolling component | Every table column, mapping control, existing data path, field link and Previous/Next destination |
| `features/course-files/CourseWorkflowPanel.tsx` | Elevate existing next action; separate assignment/comment detail from stage decisions | `nextAction`, stage calls, assignment revision, independent-review restrictions and comments |
| `features/studies/Preparation.tsx`, `Overview.tsx` | One task entry, compact readiness summary, supporting records and team access | Collection plan, version selection/replacement/removal, scope checks and readiness calculations |
| `features/studies/Standards.tsx`, `self-study/SelfStudy.tsx` | Clear evidence/narrative/section hierarchy and disclosures | Existing field values, dirty state, citations, applicability proposals and per-section saves |
| `features/reviews/Reviews.tsx` | Visual action hierarchy and recognizable indicator selection | Current transition availability and backend validation; no narrower UI state machine |
| `features/publishing/Publishing.tsx`, `pages/GeneratePage.tsx` | Separate document generation from advanced import/backup tools; recognizable scope selection | Existing formats, default draft/approved setting, export semantics, jobs, cancellation, manifests and download behavior |
| `features/notifications/Notifications.tsx`, `components/SearchableCombobox.tsx` | Correct label/count exposure and pointer target sizes | Notification read behavior and combobox search/selection semantics |

Source safety matters here: Study `submit` currently accepts more than only a draft state, and `amend` is not limited in its handler to an approved study. A presentation cleanup must not introduce new restrictions by assuming a narrower lifecycle. Where the existing permission response cannot establish reviewer independence, the server remains authoritative; do not infer new permissions from a frontend label.

## Functionality preservation ledger

Every row below remains available after the proposed regrouping. “Same” includes the same permission checks, input meanings, validation, output content and side effects—not merely retaining a similarly named button.

| Existing capability | Proposed home | Non-negotiable preservation |
| --- | --- | --- |
| Sign in, sign out, password recovery/reset | Current authentication screens/header | Session and CSRF behavior, private recovery and session effects |
| Profile, password and notification preferences | My account | Current fields, password requirements and notification settings |
| Inbox and read controls | Notifications utility | Per-user scope, unread counts, action URLs, individual/all-read semantics |
| Accounts, memberships, faculties and programs | Organization | Current scope, create/edit/deactivate/revoke behavior and academic history retention |
| Grant/remove platform administrator | Organization → Accounts | Existing superuser restriction and session consequences |
| Period selection/workspace resolution | Academic records context bar | Same faculty/program/year/semester identity; no automatic creation on visit |
| Authored/assigned course and record work | My work | Current matching/filtering, owners, deadlines and all accessible results |
| Course, record and study review entry points | My work and their current contexts | Separate workflow types; assignments do not grant access |
| Official catalog editions | Academic data → Sources | Verified entries, edition dates, immutable reviewed source references |
| Academic policies | Academic data → Sources | Approved policy profile, weeks, limits, cognitive levels, assessment groups and evidence requirements |
| Official document intake | Academic data → Import/source tools | Scan, extraction, passage verification, editable proposals and independent source review |
| CSV/JSON academic intake | Academic data → Import tools | Preview, row errors, atomic draft creation, duplicate/scope checks and current receipt behavior |
| All twelve dataset kinds | Academic data | Catalog, policy, profile, team, students, staff, resources, program specification, qualification description, annual report, curriculum mapping, attainment |
| Program document fields | Relevant academic dataset form | Curriculum, component categories, NQF applicability/alignment and report language |
| Outcome summaries | Academic data → Outcome analysis | Existing period/cohort/method separation and exclusion of stale/unreviewed/invalid-source inputs |
| Create/import a course offering | Course files | Current source pins, unresolved-draft path, assignment/reviewer/deadline and JSON handling |
| Course identity/source correction | Course → Plan | No silent replacement of official wording or reviewed editions |
| CLOs and multiple PLO links | Course → Plan | Exact outcome identity, wording and mappings |
| Weekly Schedule | Course → Plan | Topics, activities, CLOs and teaching hours |
| Semester Schedule | Course → Delivery & exams | Actual session dates/times/rooms; remains separate from Weekly Schedule |
| Assessments and learning resources | Course → Plan | Raw marks versus course weight, timing, CLO links, archive/reference protections and existing references |
| Course/Teaching/Assessment matrices | Course → Plan → Alignment | All current editable fields, codes and mappings; no automatic approval or completion |
| Specific examination blueprints | Course → Delivery & exams | Questions, topic/CLO identity, marks, format, cognitive level, evidence and private/confidential access |
| Blueprint import and historical offerings | Course → Delivery & exams | Verified proposal, explicit apply/copy, preserved historical records, fresh draft associations/review |
| Independent blueprint review | Course → Delivery & exams/review link | Separate submit/approve/return process |
| Supporting documents/folders | Course → Delivery & exams | Original uploads, exact evidence-version references, required/N/A rules, scanning and package associations |
| Course Report and SIS results | Course → Results | Import preview/confirmation, delivery exceptions, verified results, staff, feedback and improvement links |
| Course assignments/comments/history | Course → Overview/review detail | Existing access rules, responsibility changes, immutable revision history, comparisons and comment resolution |
| Specification review | Course → Review | Separate stage snapshot and independent decision |
| Complete-file review | Course → Review | Separate complete-file milestone; specification approval is not substituted |
| Autosave/manual save/recovery | Course context/status controls | Existing timing, `If-Match`, conflict messages, recover/download/discard tools and read-only restrictions |
| Six course documents and course package | Course → Review & downloads | All six generators, ZIP/folder content, manifests and current approval requirements |
| JSON export/import/reset | Course → Advanced data tools | Existing preview, explicit replacement/reset behavior and backup warnings |
| Evidence originals/versions/metadata | Evidence | Scan/re-scan, confidentiality, validity, checksum, replacement and independent review |
| Generated export saved as evidence | Existing export job actions | Provenance and a fresh scan/review; no copied evidence approval |
| KPIs | Metrics & improvement | Current numerator/denominator, baseline/target/actual, owner and server calculation |
| Surveys | Metrics & improvement | Current audience, sample, period, instrument, findings and limitations |
| Improvement and impact verification | Metrics & improvement | Completion remains distinct from independently verified measured impact |
| Study creation | Studies | Current two-step scope/setup, policies, framework/template/profile compatibility |
| Required academic inventory | Study → Prepare | Exact codes/types/counts/periods, academic rationale and independent confirmation |
| Reviewed version selection | Study → Prepare | Explicit scope/version selection, dependencies and separate specification/complete-file choices |
| Compare/update/unselect | Study → Prepare | No silent refresh, no deletion of originals, existing dependency restrictions and revision effects |
| Standards/indicators and evidence citations | Study → Evaluate | Original numbering, evidence versions, guidance, narrative and independent compliance judgment |
| Applicability/requirement exclusions | Study → Evaluate and Review | Reasons plus independent decisions; no removal of required academic checks |
| Self-study sections | Study → Write | Existing sections, content, creation, template rules and manual save semantics |
| Study team/details/assignments | Study details & team | Fixed scope/framework restrictions, editable metadata, owners and deadlines |
| Study feedback/approval/snapshots/amendment | Study → Review | Existing submit/approve/amend behavior, readiness, independence, frozen content and source hashes |
| All study/program reports and dossiers | Study → Publish | Self-study, review form, evidence dossier, program specification, qualification description, annual working report and current formats/scopes |
| Draft/approved exports | Study/Course → Publish/downloads | Keep both modes and existing defaults; no new mandatory approval gate for draft previews |
| Export progress/cancel/download/integrity | Existing export job views | Existing queues, retries/recovery, exact artifacts and checksum display |
| Metadata backup/import | Publish → Backup & restore | Metadata-only warning and current explicit import-into-this-study effect |
| Binary study ZIP backup/restore | Publish → Backup & restore | Actual evidence bytes/provenance and restore into a **new draft**, with fresh review/scan requirements |
| Legacy browser import and record promotion | Existing import/reuse tools | Explicit actions, preserved originals, scope and idempotency; no automatic mass migration |

## Accessibility interpretation

The observations identify actionable issues; they are not a complete accessibility certification.

- Ordinary text generally needs 4.5:1 contrast, with different thresholds/exceptions for large or incidental text. The measured failing labels above are normal-size interface text. [W3C contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).
- Pointer targets can meet the 24 × 24 CSS px criterion through size or applicable spacing/exceptions. A preferred 44 px touch target is a design recommendation here, not the minimum asserted by that criterion. [W3C target-size guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).
- Tables can legitimately require two-dimensional scrolling. The reported defect is that the **whole page** expands and carries navigation/actions beyond the viewport. Preserve necessary table dimensions inside a contained region. The main audit's 390/768 px samples are not a complete 400% zoom assessment. [W3C reflow guidance](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html).
- Visible labels should be included in accessible names. The notification label/count arrangement needs verification after correction in both languages. [W3C label-in-name guidance](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html).

Screen-reader behavior, a complete keyboard traversal of every form, actual browser zoom, all Arabic/mobile combinations, and states involving failed scans, conflicts or interrupted jobs remain to be exercised. Such states were inspected in the source where relevant, not manufactured in the current data.

## Acceptance criteria for a later UI-only implementation

1. Every capability in the preservation ledger remains reachable, with existing URLs and query-context links still working.
2. A user can identify the current faculty/program, reporting period, course/study, revision/source context and available action without opening a technical details panel.
3. My work makes review and overdue work discoverable before a long course inventory, while preserving the current results and filters.
4. The five study stages and course groups remain navigable freely under existing permissions. No new completion gate, automatic selection, bulk approval or automatic source replacement is introduced.
5. Large tables scroll locally. At desktop, 390 px and 320 px widths, surrounding navigation/actions do not require whole-page horizontal panning.
6. Collapsing or switching presentation sections never loses unsaved fields, bypasses recovery, changes autosave timing, or weakens stale-write protection.
7. Role-based controls use existing permission data. Backend review independence and state rules remain authoritative, including less-obvious transitions that the current API permits.
8. Draft versus approved exports, specification versus complete-file approval, blueprint approval, evidence acceptance, compliance and study readiness remain visibly distinct.
9. English and Arabic navigation, field identity, direction, accessible names and hit areas are verified on the revised components.
10. Existing regressions pass after any implementation; scoped browser checks cover the affected routes and roles. Run mutation-based acceptance cases against disposable test data rather than the records used in this review.

The highest-value first slice is **overflow containment + a consistent context/header + clearer navigation groups**. It can make the same product substantially easier to understand without changing its academic behavior. Task-completion improvements would need confirmation through observation of real authors, reviewers and coordinators.

## Evidence index and source references

- [Main screen inventory and axe findings](../var/ui-ux-audit/2026-11-09/screens.json)
- [Detailed forms and responsive measurements](../var/ui-ux-audit/2026-11-09/details.json)
- [Main capture runtime/write guard](../var/ui-ux-audit/2026-11-09/audit-runtime.json)
- [Detailed capture runtime/write guard](../var/ui-ux-audit/2026-11-09/details-runtime.json)
- [Mobile keyboard and authentication observations](../var/ui-ux-audit/2026-11-09/keyboard-public.json)
- [Current role journeys](USER_WORKFLOWS.md)
- [Record/study rules and version selection](RECORD_WORKFLOW.md)
- [Current implementation scope](IMPLEMENTATION_STATUS.md)
- [Course workflow requirements](COURSE_FILE_IMPLEMENTATION_PLAN.md)
- [Platform route/shell implementation](../frontend/src/features/platform/PlatformApp.tsx)
- [Independent record workspace](../frontend/src/features/records/Records.tsx)
- [Course context/layout](../frontend/src/components/Layout.tsx)
- [Course stage implementation](../frontend/src/features/course-files/CourseWorkflowPanel.tsx)
- [Backend course review rules](../backend/apps/records/course_workflow.py)
- [Backend study transitions](../backend/api/views.py)

Local screenshots and captured text can contain academic/demo information and are kept in the ignored `var/` folder. The report contains no credentials or browser session state.
