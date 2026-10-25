# Galala QA website user workflows

Plain-language guide to the website as implemented on 24 October 2026. The diagrams show the recommended user journey, not a new set of permissions. No browser was opened.

## Start here

For the revised course-file journey, use the course-specific stages below. The
earlier PDF guide is a historical overview and does not show these new controls.

### Course file roles and milestones

1. **QA/program administrator:** upload official catalog/program sources, verify
   extraction, and send the draft source to an independent reviewer. Manage the
   approved academic policy; do not ask every instructor to upload it again.
2. **Coordinator:** create the course offering from reviewed source editions and
   assign its author, independent reviewer and deadline.
3. **Instructor:** prepare Course Information, CLOs, Weekly Schedule, assessment
   activities and resources. Semester Schedule records actual session times and
   rooms. Submit the specification and correct returned comments.
4. **Reviewer:** approve the specification snapshot, separately review applicable
   examination blueprints, and later review the complete course file. Read-only
   content and review actions are separate; do not approve your own contributions.
5. **Instructor:** collect evidence during delivery, record verified results,
   feedback and linked improvement actions, then submit the complete file.
6. **Coordinator/instructor:** preview a draft or generate the approved package.
   Review the manifest; pending uploads/scans must finish first.
7. **Study team:** choose specification-only or complete-file approval to match the
   inventory requirement, compare versions and explicitly update a selected copy.
8. **Viewer:** read permitted content without editing. Confidential examinations
   and answer keys require additional academic write/review capability.

Opening an editor never updates official wording automatically. Later corrections
produce a new draft; previously approved snapshots, packages and study selections
remain unchanged. Missing history or source information must be supplied and
reviewed rather than inferred by the system.

Prepare records during the academic year. Start a self-study whenever needed; complete missing records from its preparation checklist. Record approval and final study approval are different decisions.

```mermaid
flowchart TD
  P["Platform administrator: set up accounts and access"] --> A["Author: prepare records and evidence"]
  A --> R{"Independent reviewer: complete?"}
  R -->|"Changes needed"| C["Author: correct and resubmit"]
  C --> R
  R -->|"Approved"| S["Study team: select reviewed records and write evaluation"]
  S --> T{"Independent study reviewer: ready?"}
  T -->|"Changes needed"| S
  T -->|"Approve"| F["Approved study version"]
  F --> D["Permitted users: generate and download reports"]
  F --> V["Viewer: read and monitor improvements"]
```

## Match the person to a system role

| System role | Typical person | Role guide |
| --- | --- | --- |
| Author | Course coordinator, lecturer, data contributor or self-study writer | PDF page 2 |
| Reviewer | Independent QA reviewer or academic reviewer | PDF page 3 |
| Program administrator | Program QA coordinator or program leader given this role | PDF page 4 |
| Faculty administrator | Faculty QA head or faculty coordinator given this role | PDF page 5 |
| Platform administrator | University platform coordinator or account administrator | PDF page 6 |
| Superuser | Designated owner of the platform’s highest-level administration | PDF page 7 |
| Viewer | Dean, management reader or external observer given viewing access | PDF page 8 |

The examples are suggested role assignments. A dean, lecturer, committee member or external reader does not receive access just because of their job title. Students do not currently have a separate student workflow. People may hold multiple memberships, but independent-review rules still apply.

Faculty/program administrators do not automatically manage platform accounts or memberships. They request those changes from a platform administrator. Platform administrators do not automatically receive every Django dashboard permission; superusers manage those separately.

## Quick access comparison

| Role | Read within access | Write academic content | Independently review/approve | Manage platform accounts/memberships | Grant global administrators |
| --- | --- | --- | --- | --- | --- |
| Author | Yes | Yes | No | No | No |
| Reviewer | Yes | No | Yes | No | No |
| Program administrator | Own program | Yes | Yes, if independent | No | No |
| Faculty administrator | Own faculty/programs | Yes | Yes, if independent | No | No |
| Viewer | Yes | No | No | No | No |
| Platform administrator | Platform-wide | Yes | Yes, if independent | Yes | No |
| Superuser | Platform-wide | Yes | Yes, if independent | Yes | Yes |

Reading access also permits requesting/downloading accessible exports under the existing export rules. “Viewer” does not mean all export buttons are disabled. Approved-only study exports require a ready, approved study. Assignments do not grant access.

## Author

**Purpose:** Prepare accurate records and evidence, then send them to another person for review.
**Where to start:** My work → Open course records, or Academic records
**Access:** The faculty and programs in your memberships. Assignments show priorities; they do not create extra access.

```mermaid
flowchart TD
  N0["You: Sign in and open your work"] --> N1
  N1["You: Choose the correct period"] --> N2
  N2["You: Create or update the record"] --> N3
  N3["You + website: Add supporting evidence"] --> N4
  N4["You: Submit record for review"] --> N5
  N5["Reviewer → you: Respond to the decision"]
  N5 -->|"Returned"| N2
  N5 -->|"Approved"| E["Ready for document generation or study selection"]
```

1. **Sign in and open your work** (You). Start at My work. Open an assigned record or Academic records.
2. **Choose the correct period** (You). Select the faculty, program, academic year and semester.
3. **Create or update the record** (You). For a course, complete course details, learning outcomes, teaching, assessments and the course report as needed.
4. **Add supporting evidence** (You + website). Upload the required documents. Wait for the website to accept each file after its safety check.
5. **Submit record for review** (You). Save the work, then choose Submit record for review. Another authorized person checks it.
6. **Respond to the decision** (Reviewer → you). If returned, read Required changes, correct and resubmit. If approved, the reviewed version can support a study.

**What you finish with:** A reviewed record that can be reused in a course document or selected for a self-study.
**Remember:** You cannot approve your own authored record. If you also write a self-study, follow page 9.
**Example / practical note:** Example: prepare the Biology 101 course file for Fall, attach supporting material and submit it.

## Reviewer

**Purpose:** Check submitted work, explain changes clearly and approve only work you can independently assess.
**Where to start:** My work → Awaiting my review; or Academic records → Record reviews
**Access:** The faculty/programs you can access. You must be independent of the work you approve.

```mermaid
flowchart TD
  N0["You: Open the review queue"] --> N1
  N1["You: Read the exact submitted version"] --> N2
  N2["You: Check accuracy and completeness"] --> D{"Is the record complete?"}
  D -->|"No"| C["Reviewer: return with required changes"]
  C --> A["Author: correct and resubmit"]
  A --> N1
  D -->|"Yes"| Y["Reviewer: approve record"]
  Y --> S["Study team: may select the reviewed version"]
```

1. **Open the review queue** (You). Use Awaiting my review, Record reviews or a notification to open the submitted record.
2. **Read the exact submitted version** (You). Check the record, reporting period, supporting files and any previous feedback.
3. **Check accuracy and completeness** (You). Confirm the information answers the requirements and the files support the claims.
4. **Choose your decision** (You). Approve if the work is complete. Otherwise explain the changes and return it.
5. **Return for changes** (You → author). Enter Required changes and choose Return for changes. The author corrects and resubmits.
6. **Approve the record** (You → study team). Choose Review & approve record. The reviewed version becomes available for study selection.

**What you finish with:** A recorded review decision, with either clear correction instructions or an approved record version.
**Remember:** Record approval and final study approval are separate decisions. For a study, use Reviews and page 9.
**Example / practical note:** Example: return a course file because its assessment plan is missing; review it again after correction.

## Program administrator

**Purpose:** Coordinate one program’s records, self-study preparation, reviews and improvement follow-up.
**Where to start:** Academic records for daily work; All studies for study preparation
**Access:** Only the program and faculty covered by your memberships. Request account/access changes from a platform administrator.

```mermaid
flowchart TD
  N0["You: Check the program records"] --> N1
  N1["You: Start or open the program study"] --> N2
  N2["You + team: Define what must be collected"] --> N3
  N3["You: Assign people and deadlines"] --> N4
  N4["Team + independent reviewer: Complete and review the study"] --> N5
  N5["You + team: Generate reports and follow up"]
```

1. **Check the program records** (You). Choose the right year and semester. Review course files, academic data, evidence, metrics and surveys.
2. **Start or open the program study** (You). Use All studies → Create study → Program self-study. Choose the program and reporting period, then confirm setup.
3. **Define what must be collected** (You + team). In Preparation checklist, configure required records, exact periods and codes. A different reviewer confirms the plan.
4. **Assign people and deadlines** (You). Use the study Overview to assign standard owners and reviewers. Contributors need the right access first.
5. **Complete and review the study** (Team + independent reviewer). Select reviewed records, complete Standards and Self-study, resolve checklist gaps and submit for independent approval.
6. **Generate reports and follow up** (You + team). In Publishing & backup, use the approved snapshot for final study reports. Track Improvement actions and next-period work.

**What you finish with:** A reviewed program study with traceable records, downloadable reports and owned improvement actions.
**Remember:** If you authored content, another eligible reviewer must approve it. Program administration does not create platform accounts.
**Example / practical note:** Example: coordinate the Computing program’s course records and annual report for its study cycle.

## Faculty administrator

**Purpose:** Coordinate faculty-wide information and studies across the programs in your authorized faculty.
**Where to start:** All studies → Faculty self-study; Academic records → Faculty-wide
**Access:** Your authorized faculty, including its programs when membership is faculty-wide. Other faculties remain outside this scope.

```mermaid
flowchart TD
  N0["You: Review faculty-wide information"] --> N1
  N1["You: Start or open the faculty study"] --> N2
  N2["You + reviewer: Agree the collection plan"] --> N3
  N3["You + program teams: Coordinate the contributors"] --> N4
  N4["Team + independent reviewer: Complete and submit the study"] --> N5
  N5["You + team: Download and track improvements"]
```

1. **Review faculty-wide information** (You). Choose the faculty-wide period. Collect staffing, resource, student and evidence records required by the study.
2. **Start or open the faculty study** (You). Use All studies → Create study → Faculty self-study. Choose the faculty and reporting period, then confirm setup.
3. **Agree the collection plan** (You + reviewer). List required faculty/program records and source periods. A different reviewer confirms the academic basis.
4. **Coordinate the contributors** (You + program teams). Assign standard owners and reviewers in Overview. Ask program teams to fill gaps in the required records.
5. **Complete and submit the study** (Team + independent reviewer). Select reviewed information, write the evaluation and report, resolve checklist gaps and obtain independent approval.
6. **Download and track improvements** (You + team). Generate the approved study report and evidence dossier. Follow owned actions through completion and impact review.

**What you finish with:** A reviewed faculty study supported by the required faculty and program records.
**Remember:** Faculty and program studies are separate. Program content is reused through explicit reviewed-record selection, not an automatic merge.
**Example / practical note:** Example: coordinate an Engineering faculty study using shared faculty evidence and required program records.

## Platform administrator

**Purpose:** Set up the organization and give people the correct account and faculty/program access.
**Where to start:** Organization & access → Accounts, Memberships, Faculties or Programs
**Access:** Platform-wide access across faculties. Global administrator access is separate from the five scoped membership roles.

```mermaid
flowchart TD
  N0["You: Set up faculties and programs"] --> N1
  N1["You: Create or update an account"] --> N2
  N2["You: Assign the right membership"] --> N3
  N3["You → academic user: Help the user start"] --> N4
  N4["You: Support account changes"] --> N5
  N5["You → superuser: Escalate global access changes"]
```

1. **Set up faculties and programs** (You). Open Organization & access. Create or update the faculty and program records needed by the academic teams.
2. **Create or update an account** (You). In Accounts, enter the person’s name, username and email. Set an initial password when creating the account.
3. **Assign the right membership** (You). In Memberships, choose the person, faculty, program if relevant, and role. Keep access aligned with their responsibilities.
4. **Help the user start** (You → academic user). Help the person sign in and check access. They can change their password in My account.
5. **Support account changes** (You). Edit or revoke memberships, send reset instructions, or deactivate/reactivate accounts when appropriate.
6. **Escalate global access changes** (You → superuser). Ask a superuser to change global administrator access or Django dashboard permissions.

**What you finish with:** An active account with the intended scope and role, ready for the academic workflow.
**Remember:** You cannot deactivate your own account. Deactivation retains academic history. Academic approval still requires an independent person.
**Example / practical note:** Example: add a new course coordinator as an Author in the Computing program, rather than giving university-wide access.

## Superuser

**Purpose:** Control global administrator privileges and maintain the study setup defaults used by academic teams.
**Where to start:** Organization & access; Django dashboard at /admin/
**Access:** Highest-level administration across the platform, including the Django dashboard. This is not one of the five membership dropdown choices.

```mermaid
flowchart TD
  N0["You: Review the access request"] --> N1
  N1["You: Create or locate the account"] --> N2
  N2["You: Grant or remove global administration"] --> N3
  N3["You: Manage advanced account privileges"] --> N4
  N4["You: Check the study setup defaults"] --> N5
  N5["You → platform/academic teams: Hand back the configured system"]
```

1. **Review the access request** (You). Confirm who needs platform-wide administration and why. Use a scoped membership when that is sufficient.
2. **Create or locate the account** (You). Open Accounts and check that the intended person’s account and email details are correct.
3. **Grant or remove global administration** (You). Choose Grant administrator or Remove administrator, then confirm. The affected account must sign in again.
4. **Manage advanced account privileges** (You). Use the Django dashboard for superuser status and dashboard permissions. These are separate from academic memberships.
5. **Check the study setup defaults** (You). In Django dashboard → Records → Study setup policies, check each study type’s framework, template and profile.
6. **Hand back the configured system** (You → platform/academic teams). Platform administrators manage accounts and memberships. Academic teams follow their own role pages.

**What you finish with:** Appropriate administrator access and compatible defaults for new faculty/program studies.
**Remember:** Do not use a second privilege to approve your own authored work. Study approval inside this website is not external accreditation.
**Example / practical note:** Example: authorize a new platform administrator, while keeping normal program leaders on scoped memberships.

## Viewer

**Purpose:** Read information, follow progress and obtain permitted reports without changing academic content.
**Where to start:** All studies or Academic records
**Access:** Only the faculties/programs covered by your memberships. “Viewer” is the role; job title alone does not grant access.

```mermaid
flowchart TD
  N0["You: Sign in and select the scope"] --> N1
  N1["You: Read the preparation status"] --> N2
  N2["You: Read the supporting information"] --> N3
  N3["You: Check decisions and follow-up"] --> N4
  N4["You + website: Obtain a permitted report"] --> N5
  N5["You → responsible team: Raise questions with the team"]
```

1. **Sign in and select the scope** (You). Open the faculty/program study or academic reporting period that you are authorized to see.
2. **Read the preparation status** (You). Use Overview and Preparation checklist to see progress and what is still missing.
3. **Read the supporting information** (You). Open Standards, Self-study, Course files, Evidence, Academic data and Metrics & surveys as relevant.
4. **Check decisions and follow-up** (You). Read Reviews and Improvement to understand decisions, outstanding actions and responsibilities.
5. **Obtain a permitted report** (You + website). Use Publishing & backup or Record exports. Final study reports require a ready, approved study.
6. **Raise questions with the team** (You → responsible team). Ask the coordinator about issues. Ask a platform administrator for another role if you need to contribute.

**What you finish with:** An informed understanding of the study and its supporting documents.
**Remember:** You do not edit, submit, confirm collection plans or approve academic work. A visible button is not a grant of permission.
**Example / practical note:** Example: a dean reads the approved faculty report and checks which improvement actions remain open.

## How a self-study comes together

**Purpose:** Collect the right reviewed records, explain what they show, then approve and export the exact study version.
**Where to start:** All studies → Create study, then Preparation checklist
**Access:** A study can be started before the records are complete. Its checklist directs people back to missing work.

```mermaid
flowchart TD
  N0["Author or coordinator: Choose the study and reporting period"] --> N1
  N1["Writer → different reviewer: Agree what must be collected"] --> N2
  N2["Authors → record reviewers: Complete missing records"] --> N3
  N3["Study writers: Select reviewed versions and explain them"] --> N4
  N4["Writer → study reviewer: Submit and make a decision"] --> N5
  N5["Permitted user + website: Generate and download the documents"]
```

1. **Choose the study and reporting period** (Author or coordinator). Choose Faculty self-study or Program self-study and confirm the suggested setup.
2. **Agree what must be collected** (Writer → different reviewer). Configure the required records and source periods. A different reviewer confirms the collection plan.
3. **Complete missing records** (Authors → record reviewers). Prepare course files, data and evidence in Academic records. Another person reviews each required record.
4. **Select reviewed versions and explain them** (Study writers). In Preparation checklist, select the exact source versions. Write Standards, Self-study sections and improvement plans.
5. **Submit and make a decision** (Writer → study reviewer). Resolve readiness gaps. Submit from Reviews. A different eligible reviewer requests changes or chooses Approve & freeze revision.
6. **Generate and download the documents** (Permitted user + website). In Publishing & backup, choose the report/format and Use approved snapshot only for final reports. Wait for success.

**What you finish with:** A report and evidence package tied to the exact approved study version.
**Remember:** Record approval is not final study approval. Updating a source does not silently change a study; select a newer reviewed version explicitly.
**Example / practical note:** Annual program reports use the exact selected record/period and remain working layouts pending academic template acceptance.

## Steps everyone uses

**Purpose:** Keep your own account usable and use reminders to return to the right piece of work.
**Where to start:** Sign in → My work; use My account and Notifications in the header
**Access:** The same website serves all roles. Your memberships control the records/studies you can access.

```mermaid
flowchart TD
  N0["Everyone: Sign in"] --> N1
  N1["Everyone: Check My work"] --> N2
  N2["Everyone: Open Notifications"] --> N3
  N3["Everyone: Set your preferences"] --> N4
  N4["Everyone: Change or recover your password"] --> N5
  N5["Everyone → platform admin: Get help with missing access"]
```

1. **Sign in** (Everyone). Use the username and password provided for your account. An administrator must create the account first.
2. **Check My work** (Everyone). Open your authored/assigned records, pending reviews, study responsibilities and deadlines.
3. **Open Notifications** (Everyone). Read the event, follow Open to its record/study, and mark the notification as read when finished.
4. **Set your preferences** (Everyone). In My account, update your names and email/reminder preferences. Use the header for the website language.
5. **Change or recover your password** (Everyone). Use My account → Change password, or Forgot password? Recovery needs your registered email.
6. **Get help with missing access** (Everyone → platform admin). Ask a platform administrator to check your membership. An assignment alone does not grant access.

**What you finish with:** A usable personal account, clear task list and the right reminders for your responsibilities.
**Remember:** Local email currently goes to a private development mailbox. The local developer/admin must help retrieve recovery instructions; external delivery is not configured by default.
**Example / practical note:** A password change keeps your current session but signs out other sessions. Deactivation requires a new sign-in even after reactivation.

## Plain-language terms

| Website term | Meaning |
| --- | --- |
| Membership | The role a person has in a particular faculty or program. |
| Record workspace | The folder of records for a faculty/program, academic year and semester. |
| Evidence | A supporting file that backs up a statement or result. |
| Reviewed record | A version another authorized person has checked and approved. |
| Collection plan | The agreed list of records and reporting periods the study needs. |
| Readiness | The website’s check for missing requirements before final approval. |
| Approved snapshot | A preserved copy of the exact study version that was approved. |
| Export job | The website preparing a downloadable document. Wait until it succeeds. |
| Improvement action | A named person’s task to address a gap, with a deadline and follow-up. |

## Common questions

- **Where do I make a course file?** Academic records → choose the period → Course files → Create course file. You do not need a self-study first.
- **Where does a reviewer find pending work?** My work → Awaiting my review, or Academic records → Record reviews. Study decisions are under the study’s Reviews page.
- **Where do I write the study?** All studies → open the study → Preparation checklist, Standards and Self-study.
- **What if something is missing?** Use Create or complete a missing record, submit it for review, then return to study preparation and select the reviewed version.
- **Does editing an original update every study?** No. Select the newer reviewed version explicitly. Existing approved copies and exports retain their exact content.
- **How do I obtain the annual program report?** Create/review the annual report record under Academic data, select it for the program study, then choose Annual program report and the exact record/period in Publishing & backup. Its layout remains subject to academic acceptance.
- **Who changes my access?** A platform administrator. Study assignments do not replace memberships.
- **Where are recovery emails?** In the current local setup, a private development mailbox. Ask the local developer/admin for help; external delivery is not configured by default.
- **Does website approval mean accreditation?** No. It records an internal decision. University academic acceptance and external accreditation are separate.

## Verification basis

Written from current code and routes, including `backend/api/permissions.py`, `backend/apps/organizations/models.py`, `backend/api/views.py`, `backend/apps/records/views.py`, `backend/apps/publishing/views.py`, `frontend/src/features/platform/PlatformApp.tsx`, and the record/study/review/account screens. This guide does not claim browser acceptance. University integrations and production operations are excluded.
