# Accounts, notifications and report contents

These features run locally. University integration and production operations are
outside this implementation step.

## Accounts and access

Use **Organization & access → Accounts** to create, search, edit, deactivate or
reactivate accounts. Add an email address for recovery and email notifications.
Addresses are unique without regard to case; blank email addresses are allowed.
Deactivation retains authorship and audit history and invalidates existing
sessions. Reactivation requires a new sign-in.

Use **Memberships** to assign, edit or revoke faculty/program access. These are
scoped permissions. A platform administrator has access across the organization;
only an existing superuser can grant/revoke that global role, with a separate
confirmation. This signs the affected account out. Superuser status remains
managed in Django administration. The current account cannot deactivate itself
or change its own global administrator role. Organization records are retained
for provenance; editing a program cannot move it to another faculty.

**My account** allows users to change their own names, change their password and
set notification preferences. Changing a password requires the current password,
keeps the initiating session and invalidates other sessions. Passwords require at
least 12 characters and pass Django's password validators. Administrators can
send recovery instructions or set another account's password; their own password
change uses My account.

**Forgot password?** always gives the same response for active, inactive and
unknown email addresses. The link expires after one hour, becomes unusable after
password/email changes or account deactivation, and cannot be replayed after a
successful reset. Recovery requests and confirmations require CSRF and share a
local per-process 5-per-hour per-IP throttle. The reset credential uses a URL fragment, which the
page removes after loading; it is submitted only in the confirmation request
body. It is never returned by an API or shown in the delivery administration.

After the account migration, existing sessions need a new sign-in. Account
credentials are unchanged.

## Local notifications and mail

The header inbox shows assignments, independent-review requests/decisions, study
submission/decisions, export success/failure, and deadline reminders. It displays
the most recent 100 accessible notifications and the total unread count. Users
can mark one or all as read. The inbox polls every 30 seconds. Access is checked
on every read, so revoked membership can hide prior scoped notifications.

Under My account, choose email delivery, deadline reminders, a 1–30 day lead time
(default 3), and English/Arabic mail language. Interface text is translated;
authored record titles remain as entered. Deadline reminders are generated hourly
by the scheduler. Due-soon reminders are created once per task/deadline;
overdue reminders once per day. Completed/impact-verified actions and approved
studies stop receiving new reminders. Delivery rechecks current scope, account,
address, preferences, deadline and completion state.

The database outbox persists queued work through broker interruption. The worker
uses leases, up to five attempts and delayed retries; the scheduler recovers
pending work every minute. Delivery is at least once: a process failure after
mail acceptance but before recording success can cause a repeated message.
Accepted/skipped delivery bodies are cleared. Private mailbox files retain the
local delivered message, including any recovery link, until the developer removes
them; do not put them in source control or public static storage.

By default **no external email is sent**: Django writes messages beneath private
media in `mailbox`. Compose stores this in its private-media volume; native
execution uses `var/private-media/mailbox`. An authorized local developer can
read this private mailbox to obtain a development reset link. The UI saying
“queued” does not mean an external mail provider accepted delivery.

Set `PASSWORD_RESET_BASE_URL` to the frontend's local address: Compose defaults
to `http://localhost:8080`; `scripts/dev_server.py` defaults to
`http://localhost:5173`. An explicit environment value takes precedence. Local
SMTP settings are documented in `.env.example`; no provider is required for the
local workflow. Do not use a console email backend that writes recovery links
to shared logs.

For native development without a running scheduler/worker, run these commands
with the same database and private-media settings as the API:

```sh
python manage.py send_deadline_reminders
python manage.py send_pending_emails
```

## Contents and annual reports

Self-study/review reports and the annual working report have linked contents,
heading bookmarks and Word `PAGEREF` fields. The converter resolves actual PDF
pages, updates the cached DOCX page references and rerenders until pagination
stabilizes (at most four passes). Missing bookmarks, unstable pagination and
page-budget failures stop publication. DOCX exports containing contents also
require the converter. After editing an exported document in Word, update its
fields before final printing.

Annual program reports have eleven sections: context/accountability; annual
analysis; course delivery/assessment; student progression/graduate outcomes;
learning outcomes/curriculum; KPIs; stakeholder feedback; prior actions;
strengths/gaps; improvement/recommendations; record provenance. Choose the report
language in the academic-data form. Export the exact selected annual record and
period. Summaries use reviewed records for that exact period; missing facts are
shown explicitly and no unique-student attainment totals are invented.

The annual report is marked as a **working layout requiring university academic
acceptance**. An official editable annual-report template has not been supplied.
The original qualification templates and specification references are retained;
this report does not claim official layout approval.

## Verification

Run frontend tests/build/localization, backend tests against PostgreSQL, and
`scripts/verify_stack.py --product-only` after rebuilding images. The latter
creates disposable synthetic resources and tests HTTP sessions/CSRF, account
changes, real queued local mail, reminder deduplication, imports, independent
review and real queued program PDFs. Full `verify_stack.py` also covers records,
collection, study exports and recovery. Results are under `var/verification`.
Browser acceptance belongs to the user; no browser is opened by these checks.
