# Manual acceptance checklist

Course-file additions from the implementation plan are listed at the end of this
document. Automated checks do not substitute for these browser/academic checks.

No browser was opened during this implementation continuation. These checks are
for the user to perform at `http://localhost:8080` after the local stack starts.
Use synthetic data first; do not treat fixture output as university facts.

1. Sign in with the initial credentials from `.env`. Check the login error state,
   sign-out, refresh and session expiry. Change the initial password through
   `/admin/password_change/`.
2. Create a faculty, two programs and separate author/reviewer/reader users in
   Organization. Give each user only the intended membership. Confirm program A
   users cannot see program B or a faculty-wide study without that membership.
3. Create a program study and a faculty self-study using the profile without
   postgraduate studies. Confirm standards 1–10 and 12 appear for that faculty
   template, and program studies show the seven program standards.
4. Upload a real supported clean evidence file. Observe Pending, then Accepted.
   Test multiple versions, download and reuse across requirements. Review the
   error state with the scanner stopped; it must not become accepted.
5. Write a narrative and cite an accepted evidence version. Propose a justified
   non-applicability waiver as author. Confirm it needs an independent reviewer.
   Review indicator-wide applicability separately under Reviews.
6. Edit a saved narrative, course, section or academic dataset in two tabs. Save
   one, then the other. The second must show a conflict and retain its draft text.
7. Create profiles/teams and structured data in Academic data. Add source evidence
   to measured records. Try impossible counts. Approve with a different reviewer.
8. For a program, review a specification with explicit PLO codes, save a course
   with defined CLOs, map them, then record assessment observations with a period,
   cohort, threshold and method version. Check that only reviewed observations
   contribute. Changing the course revision must expose stale data.
9. Save a KPI percentage with numerator 3 and denominator 8. Its actual result
   must be 37.5, regardless of a conflicting manually typed result. Confirm survey
   responses cannot exceed invitations.
10. Complete an improvement action with an impact explanation and accepted impact
    evidence. Verify impact with an independent reviewer. Editing the action
    must clear the impact review.
11. Save two different course files. Switch, refresh, and confirm no overwrites.
    Upload supporting attachments; after scanning, confirm their names reload.
    Check the existing SIS preview and reconcile columns, cohort and totals.
12. Complete self-study sections. Submit for review, request changes, then use
    a different reviewer to approve a complete revision. Confirm incomplete
    readiness and self-approval are blocked. Amend and re-approve after changes.
13. Generate the six course documents, course ZIP, self-study/review DOCX/PDF,
    evidence dossier and program working documents. Check queued/running/success
    states, cancellation and actionable failures.
14. Open generated DOCX files in Word and PDFs in a native viewer. Check Arabic
    RTL, mixed Arabic/English text, table direction, long narratives, page breaks,
    headers/footers, page limits, source citations, and font substitution. Confirm
    the university accepts the working program-document layout before using it.
15. Export one indicator and one standard. Check that unrelated narratives,
    faculty profile, academic records and attachments are absent from those ZIPs.
16. Export a complete study ZIP backup, restore to a new cycle, and compare course
    inputs, attachment bytes and citation counts. Approvals must be cleared,
    evidence rescanned and reviewer exclusions revisited. Original data remains.
17. Switch between English and Arabic on the login screen and every workspace.
    Check headings, instructions, field labels, built-in options, statuses, validation,
    framework guidance, template names, dates and narrow-screen RTL alignment.
    Reload and sign out/in: the selected language must persist. Switch while a
    form has unsaved text: the text and selected values must remain unchanged.
    Authored narratives, names, catalog content, file names and technical IDs keep
    their original content; the target-language switch intentionally names the
    other language. Confirm translated framework wording with the academic owner.

## Independent records and preparation workflow

18. From **My work → Academic records**, open a faculty/program academic year and
    semester. Create a course with no study. Refresh and reopen it. Create the
    same course code in another semester and verify the offerings stay separate.
    Select both into one study; repeat with evidence/dataset codes and verify
    the binary study backup restores each identity and its correct references.
19. Complete a record and submit it. As a separate reviewer, return it with a
    required explanation. Verify the author sees feedback, corrects the record,
    resubmits and receives approval. Self-review must fail even for an administrator.
    Review courses, evidence, datasets, KPIs, surveys and improvement actions.
20. Create a program or faculty study before any records exist. Confirm its two-step
    scope/setup flow uses compatible defaults, then opens **Preparation checklist**.
    Follow **Create or complete a missing record** and return to the same study.
21. Select a reviewed source version. For a course with attachments or a dataset
    with course/evidence references, verify dependent records are selected too and
    citations still download the correct bytes. Open the original course to edit.
22. Change a shared original. Confirm the selected study content and old approved
    snapshots stay unchanged. The older reviewed source remains selectable while
    a new draft is being written. Approve the new version and choose **Select newer
    reviewed version** explicitly; the study must return to draft.
23. Select source records from multiple relevant years. Try a different program's
    source: deny it. A faculty-wide study may include accessible program records
    in that faculty; program studies cannot select another program's records.
24. In Academic records, expand **Reuse existing study records**. Copy a legacy
    same-scope/year course into its original semester. Confirm repeated imports
    resolve to the same reusable draft, require independent review, and leave the
    original course, evidence files and study snapshots unchanged.
25. Generate all six documents and the 13-folder course package from an independent
    course. Check **Record exports** progress/downloads and approved-only behavior.
    Confirm an unrelated program cannot access the record, evidence or export URL.
26. Confirm **My work → Assignments & deadlines** shows the signed-in user's study
    assignments. Creating/editing study assignments must still work in the overview.
27. Repeat these routes in Arabic and English, on a narrow screen and after refresh.
    Confirm source selections, workspace switching, returned feedback and setup
    defaults retain their values and correct direction.

28. Create a new study, complete its narratives/sections and leave its collection
    plan empty. Readiness must remain blocked. Configure a rule for two exact course
    codes in Fall and Spring, and one dataset kind in an exact reporting year.
    Wrong-period, draft and incomplete selections must not satisfy coverage.
29. Try confirming the plan as its author, including with an additional reviewer
    membership. Deny self-confirmation. Confirm with a different reviewer; change
    the plan, check that confirmation clears and the study returns to draft. Verify
    older snapshots preserve their original rules and decision. Existing studies
    without a plan display a warning and retain their previous behavior until adoption.
30. Compare two reviewed source versions. Check the displayed before/after values
    before applying the change. Attempt to unselect a course used by a dataset or
    evidence used by a requirement; it must fail. Remove the dependencies, unselect
    and reselect. Verify the original files/history and older snapshots remain.
31. Save a finished course PDF/DOCX as evidence twice. Confirm only one evidence
    record exists, its checksum equals the artifact, provenance identifies the exact
    snapshot and it remains pending until real scanning finishes. Review it as a
    different user before selecting it into a study. Reader/other-program users
    must not register it. Study backups must offer no registration action.
32. Check My work for assigned courses/datasets/evidence and action owners, returned
    review comments, independent review requests and overdue actions. Confirm links
    open the correct period and a reviewer does not receive their own authored
    record as a review task. These work lists are complemented by the scoped notification inbox and configurable local email delivery.

Record any visual findings with the route, user role, action and expected result.
Do not approve a real accreditation submission until the academic owner has
confirmed the source editions, report structure, template fidelity and evidence.

29. In a program's Records → Academic data, choose **Full qualification
    descriptions**, author bilingual names, curriculum and NQF mappings and select
    one of the seven supplied layouts. Change interface language without changing
    the authored values. Credit totals and outcome references must validate.
30. Preview a valid CSV/JSON batch, an invalid batch, a duplicate code/period and a
    file over 2 MB. Invalid rows must never create partial records. Commit valid
    drafts once, retry and confirm stable record IDs. Review as a different user.
31. In Publishing, choose a program document and select the exact record/period.
    Export DOCX/PDF, inspect all pages and compare with its supplied reference.
    Qualification source shapes/assets must survive, example facts must be gone,
    NQF headers must stay together and matrix marks must be visible. Approved
    qualification exports require council references and every outcome mapped when
    the matrix applies. A non-applicable matrix requires a reason in the reviewed
    record under the adopted standards; verify the decision with the academic owner.
    A source hash change must fail until a new snapshot pins the reviewed source.
32. Review [PILOT_RUNBOOK.md](PILOT_RUNBOOK.md) with the academic and technical
    owners. Record accepted document layouts, inventory, methodology and retention
    decisions; no pre-filled sign-off or fabricated university facts are supplied.


## Account, notification and report checks added 24 October 2026

- In Organization & access, search/edit accounts, deactivate/reactivate another
  account and edit/revoke memberships. Verify self-deactivation is disabled.
  As a superuser, grant/revoke global administrator access with confirmation;
  an ordinary administrator must not see those controls or call that API.
- Open two sessions for the same account. Change its password under My account:
  the current session stays signed in and the other must sign in again.
  Deactivate/reactivate it from another administrator session: neither old
  session may become usable again.
- Add a local synthetic email address. Request recovery, read the private local
  mailbox as a developer, follow the link and choose a password. Verify expiry,
  single use, invalid link feedback and removal of the fragment from the address
  bar. Requesting an unknown email must show the same response. No external
  provider is configured by default.
- Trigger assignments, submissions, decisions and export success/failure.
  Check the header count, individual/all read actions, and scoped links.
  Revoke membership and verify inaccessible notifications disappear.
- Change notification language, email preference and reminder lead time. Run the
  reminder command twice; verify no duplicate due-soon reminder. Complete an
  action and confirm it stops receiving new deadline reminders.
- Repeat account/recovery/inbox flows in Arabic, checking keyboard focus,
  narrow screens, RTL layout and preservation of authored record titles.
- Export self-study/review DOCX and PDF and compare every contents page number
  and link with the corresponding rendered heading. Repeat with long narratives.
- Author an annual program report in each language, select the exact reviewed
  reporting-period records, and export DOCX/PDF. Verify its eleven sections,
  missing-data labels, exact period separation and working-layout notice. Review
  final Word/font pagination with the academic owner; an official annual template
  still needs to be supplied or the working layout formally accepted.

## Course file lifecycle acceptance

Use synthetic records and separate administrator, author, reviewer and viewer
accounts. These checks are for the user; the implementing agents do not open a
browser. **Weekly Schedule** and **Semester Schedule** must retain these names.

| Step | User action | Expected result |
| --- | --- | --- |
| Official sources | QA/program administrator uploads a program/catalog PDF or DOCX, waits for scan, requests extraction and corrects the proposal | Original passages/source locations are visible; confirmation creates a draft and never grants approval |
| Source approval | A separate reviewer checks the official source and approves its record | Exact reviewed source revision becomes selectable for an eligible program/period; another program cannot select it |
| Offering setup | Coordinator selects catalog course, program specification and policy, assigns author/reviewer/deadline | Official fields and source editions agree; assignment does not grant membership or invalidate academic approval |
| Draft without source | Instructor starts an incomplete offering with unresolved sources | Draft saves, but explicit specification submission lists missing official sources |
| Identity and corrections | Select/reselect an official source and inspect the proposed differences | No silent overwrite on page open; fields supplied by the official source are locked; a source-correction link is available |
| Source comparison | Choose a new catalog, program or policy edition, inspect the comparison and cancel before confirming | Current/proposed values and affected PLO mappings are visible; a changed source revision is identified even if wording is unchanged; cancellation preserves the course |
| My work and history | Filter course tasks by program, period, author, stage and overdue status; open a submitted review and compare two revisions | Assigned work and independently reviewable stage submissions appear in the correct queue; links open the intended course; differences are readable without inspecting raw JSON |
| Outcomes | Enter/import CLOs, link multiple official PLOs and inspect coverage | Codes are unique; original wording is preserved; all matrix/report/examination selectors use the same outcomes |
| Schedules | Edit weekly content; add semester timetable sessions and optional source documents | Names remain unchanged; topic changes propagate; end time must follow start time; the package includes an entered Semester Schedule |
| Assessments | Add a project marked out of 50 with a 20% weight, complete other weights, then try invalid totals | Raw marks and weighting stay independent; Other requires a description; invalid individual values and policy totals block submission |
| Specification review | Author submits, reviewer returns with a section comment, author corrects and resubmits | Reviewer cannot edit the form or approve their own work; exact-field links lead to the correction; approval means specification only |
| Examination | Prepare an assessment-specific blueprint, import structured questions or upload its original, inspect previous offerings | Topics/CLOs, question identifiers, marks, formats and cognitive levels are explicit; originals do not replace structured validation; fewer than three histories are shown honestly |
| Confidentiality | Switch to viewer, try course/history/evidence/export/snapshot links containing restricted examinations | Confidential questions, papers and answer keys are hidden or denied; direct downloads enforce the same rule |
| Evidence recovery | Upload several files, switch courses mid-upload, simulate one failure, remove/retry individual files | Each file remains associated with its initiating course; successful files stay attached; only the selected reference is removed |
| Save recovery | Type, immediately switch courses, type while a save is in progress, reload after a failed save | No edits are lost; recovery identifies the course/revision; logout clears session recovery; stale recovery can be downloaded |
| Imports/reset | Try unrelated JSON, review a valid replacement, inspect Reset on a saved record | Unrecognized input cannot replace a course; replacement requires a preview/confirmation; saved records cannot be silently blanked |
| Results and actions | Import verified grade data, inspect populations and link owned improvement actions | Source filename/hash/offering are recorded; no results does not imply 100% failure; impossible counts block reporting; owners/deadlines use the existing action module |
| Non-delivery | Record zero enrollment or non-delivery with its explanation and no fabricated results/examination | Relevant report/blueprint N/A behavior is explicit and independently reviewed |
| Final review | Submit the complete file after specification/examination review and evidence acceptance | Final checklist checks the whole file; approved revision is frozen; later changes create a new draft/amendment |
| Export | Compare draft preview and approved output; start during a pending upload/scan; cancel an export and navigate away | Status and revision are visible in outputs/manifests; incomplete attachments block freezing; durable job remains in the correct queue; cancelled jobs stop polling |
| Study handoff | Select an approved complete file, edit the source, compare and explicitly adopt a newer approved version | Existing study selections and old packages do not change silently |
| Documents and language | Open generated Word/PDF/ZIP files, including long tables and Arabic authored text | No missing rows, clipped text, unresolved tokens or wrong identity; interface translations do not rewrite authored facts |

Academic owners still confirm official source editions, policy values, cognitive
requirements, evidence applicability and the supplied template layouts. Browser,
keyboard/screen-reader and academic acceptance must be recorded separately from
headless test results.
