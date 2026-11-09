# Role access and account flows

Implemented from `Galala QA platform required access changes copy.docx` on 9 November 2026,
including the requested restriction of standard owners to their assigned standards.
The supplied Word files are unchanged.

## Account configuration and working paths

| Account type | Membership | Scope | Working path |
| --- | --- | --- | --- |
| Head of Quality Center | Reviewer | One faculty-wide membership for every faculty | My work → review queue → open submitted course or record → review/approve or return. Studies → Review for study decisions. Reads within each faculty; cannot edit academic content or manage users. |
| College Quality Manager | Faculty administrator | Own faculty, all programs | Studies → Study details & team → assign standard owners and reviewers. Manage college records and studies; other faculties remain inaccessible. |
| Program director | Program administrator | Own program | Academic records → select academic period → Course files → Course overview → Assignments & deadlines → choose author and independent reviewer. Can edit program records, as the document's baseline permits. |
| Doctor | Author | Own program | My work → My courses → Open course overview/editor → complete the course → submit specification or complete file for independent review. Access is limited to assigned or personally created courses. |
| External reviewer | Viewer | Own faculty, all programs | Academic records or Studies → browse records, saved history and available downloads. No edit, submit, amendment or approval controls. Existing confidential-examination restrictions remain. |
| Doctor responsible for a standard | Author plus owner assignment | Membership in the study's faculty/program, then named standards in that study | My work → assigned study → Evaluate → assigned standard → indicator narrative, requirement notes and evidence links → save. Other standards remain readable and cannot be edited. |

Create accounts without platform administrator access. Use Organization & access →
Memberships to configure the membership rows; the form now includes this six-account
setup guide in English and Arabic. Edit access opens the Role, Faculty and Program
fields directly beneath the selected membership and focuses Role. Cancel returns
focus to Edit access. Accounts → Edit account also opens the selected account's
Roles & access panel directly, including a separate Role/Faculty/Program editor
for each membership and an Add role action. Save role updates only that membership;
unsaved profile fields remain intact. Standard ownership is assigned by a scoped
administrator under Study details & team → Assignments & deadlines. Ownership
alone never grants faculty/program membership.

The Head's university coverage uses the document's recommended per-faculty Reviewer
memberships. Add the membership when adding a new faculty. No university-wide
membership or platform administrator bypass was introduced for this role.

## Enforcement rules

- A scope-matching Author can read and write a course only when assigned to it or
  recorded as its creator. Scope membership remains mandatory even for creators.
- Reassignment transfers the assignee's access immediately on the next request.
  Creators retain the explicit exception requested by the document; former editors
  do not gain permanent access simply from having contributed a revision.
- An overlapping faculty/program administrator membership gives wider course
  writing. Reviewer and Viewer memberships keep their wider reads but do not widen
  an Author's course-writing rights.
- The course rule covers list filters, direct retrieval, revisions, workflow,
  submissions, examinations and offering history, supporting evidence, document
  intake and generated exports/evidence. Historical attachment references remain
  protected after removal from the current course revision.
- Whole-study snapshots and metadata backups filter inaccessible courses and their
  attached evidence. Export jobs containing inaccessible courses cannot be listed,
  downloaded or created by a restricted Author. Individual accessible course
  exports remain available. Frozen export provenance is checked against current
  course access, so reassignment also revokes old generated-document access.
- Standalone evidence and unrelated program datasets/KPIs keep their existing
  scope. A dataset explicitly linked to a course follows that course's access.
- Standard editing resolves actual standard/indicator IDs through the selected
  framework. Author membership alone grants no standard-writing rights. An explicit
  `Entire study` owner assignment covers every standard; reviewer assignments do
  not grant authoring rights.
- Response and evidence-link create/update/delete paths check the original and
  target indicators. Metadata imports also check ownership. Only scoped
  administrators can grant, change or remove standard assignments, preventing an
  Author with a Reviewer membership from assigning themselves extra standards.
- Standard owners can propose requirement non-applicability. Existing independent
  reviewer decisions and the separate indicator-exclusion approval rule remain.
- Reviewer independence, revision concurrency, malware scanning, source pinning,
  export approval defaults and existing business calculations remain enforced.

## Existing-account setup

Fresh clones can recreate these demo accounts and starter records automatically
using [Demo setup](DEMO_SETUP.md). Each installation generates its own passwords.

Existing users' passwords, memberships, course assignees and standard assignments
were preserved. Before seeding, existing accounts had no owner assignments; those
Authors need explicit standard assignments before editing standards under the new
rule. Assign the intended standards, or deliberately choose Entire study when that
wider responsibility is intended.

At the user's request, seven non-administrator local demo accounts were added:

| Username | Account type |
| --- | --- |
| `demo.qc.head` | Head of Quality Center; Reviewer on every current faculty |
| `demo.cs.qm` | College Quality Manager; Faculty administrator on QA-DEMO |
| `demo.ais.pd` | Program director; Program administrator on AIS-DEMO |
| `demo.doctor.a` | Doctor; Author on AIS-DEMO; assigned DEMO101 |
| `demo.doctor.b` | Doctor; Author on AIS-DEMO; assigned DEMO102 |
| `demo.ext.reviewer` | External reviewer; Viewer on QA-DEMO |
| `demo.std.owner` | Standard owner; Author on QA-DEMO; assigned the first framework standard |

The seed adds two explicitly labelled DEMO colleges, one program in each, three
**draft** course files and one faculty study. The second college demonstrates scope
isolation. No academic approvals, evidence scan acceptances or official source
editions were fabricated. Course drafts require content and reviewed sources before
stage submission. The standard-owner demo can edit only the assigned standard.

Unique generated passwords are in ignored private local files with mode `0600`:
[demo account logins](../var/role-access-verification/2026-11-09/demo-accounts.md).
No password is included in source-controlled documentation or console logs.

The reusable management command is `python manage.py seed_role_demo --credentials
/path/to/new-private-file.json`. It refuses to overwrite login files or existing
demo accounts/colleges and never resets existing records.

## Verification

The complete rebuilt local platform runs at **http://localhost:8080**.
Tests use synthetic users and isolated test databases, retaining existing local
academic records. The new role seed was also verified against the real local API.

- Backend: **337 tests and 49 subtests passed** in the complete suite.
- Frontend: **233 tests passed across 37 files**; production TypeScript/Vite build
  and English/Arabic localization coverage passed.
- Production layout: **62 browser states**, **38 axe scans**, zero detected
  accessibility violations, zero page-wide overflow and zero JavaScript errors.
- Controlled browser role checks cover all six account types. Live checks using
  **all seven seeded accounts** passed: assigned-course isolation, other-faculty
  denial, editor/read-only controls, administrator-only assignment controls, reviewer
  decisions and assigned-versus-unassigned standard editing.
- Authorization coverage includes mixed memberships, creator exceptions,
  reassignment, direct links, historical attachments, exams, export downloads,
  generated evidence, pinned selections, standard ownership and self-assignment
  prevention. A seed regression checks non-administrator accounts, generated
  passwords, private file permissions and preservation of existing records.

Read-only browser verification blocks business-data writes after login. Seeded
course and study rows remain drafts. The test log, screenshots and per-account
results are stored under ignored `var/role-access-verification/2026-11-09/`.
Automated accessibility scans are not a full WCAG conformance assessment.
