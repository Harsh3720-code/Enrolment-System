# n8n Automation Layer

The FastAPI backend deliberately does **not** send email itself. It only
tracks state (applications, documents, payments) and queues
`Notification` rows. n8n owns everything that touches the outside world:
sending email, running on a schedule, and retrying delivery. This keeps
"who gets contacted, how, and when" editable by an admissions officer in a
visual workflow editor instead of buried in backend code.

## Workflows in this folder

| File | Trigger | What it does |
|---|---|---|
| `enrollment-notification-dispatch.json` | Webhook (pinged by the backend the instant a notification is queued) + a 5-minute schedule as a safety net | Pulls `GET /webhooks/pending-notifications`, emails each one, then calls `POST /webhooks/notifications/{id}/mark-sent` |
| `incomplete-application-reminders.json` | Daily 9am | Pulls `GET /webhooks/reminders/incomplete-applications` (drafts/incomplete docs stuck >48h) and nudges students to finish |
| `payment-due-reminders.json` | Daily 10am | Pulls `GET /webhooks/reminders/payment-due` (approved but unpaid) and reminds students to pay |
| `admin-daily-digest.json` | Daily 8am | Logs in as the admin user, pulls `GET /admin/stats`, emails the admissions team a summary |

This is the same pattern used for all four: **n8n polls a read-only
backend endpoint, then fans out one email per item.** Nothing here writes
back to the enrollment database except marking a notification delivered.

## Import into n8n

1. Run n8n (`npx n8n` locally, or use the `n8n` service in the repo's
   `docker-compose.yml`).
2. In the n8n UI: **Workflows → Import from File**, and import each JSON
   file in this folder.
3. Set these environment variables for the n8n process (or edit them into
   each workflow's HTTP Request nodes directly):
   - `BACKEND_URL` — e.g. `http://backend:8000` (docker-compose) or
     `http://localhost:8000` (local dev)
   - `N8N_SHARED_SECRET` — must match `N8N_SHARED_SECRET` in the backend's
     `.env`; it's what authorizes n8n to call `/webhooks/*`
   - `ADMIN_EMAIL` / `ADMIN_PASSWORD` — used only by the daily digest
     workflow to authenticate against `/admin/stats`
   - `ADMISSIONS_TEAM_EMAIL` — recipient for the daily digest
4. Each `Send Email` / `Email Send` node references an SMTP credential
   named "College SMTP" with a placeholder id (`REPLACE_ME`). Create a
   real SMTP credential in n8n (Settings → Credentials) and reattach it to
   each email node — n8n's exported JSON never contains SMTP secrets, by
   design.
5. Activate each workflow once the credentials/env vars are set.

## Backend -> n8n direction

`backend/app/services/notifications.py` POSTs to
`${N8N_WEBHOOK_URL}/enrollment-notification` whenever a `Notification` row
is created (application decisions, payment receipts, admin overrides). If
`N8N_WEBHOOK_URL` is unset, or n8n is unreachable, this is a no-op — the
notification just stays `queued` in the database and shows up in the admin
dashboard's notification log, and the 5-minute fallback schedule in
`enrollment-notification-dispatch.json` will still pick it up once n8n is
back.

## Extending

Because the backend only exposes plain read endpoints (`/webhooks/...`)
plus a mark-sent callback, adding a new automation is usually: add a new
`GET /webhooks/...` endpoint that returns the rows you want to act on,
then build an n8n workflow that polls it. No backend redeploy needed for
changes to *how* or *when* something is communicated - only for *what data*
is exposed.
