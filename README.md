# Enrolment System — College Enrollment Automation

An end-to-end automation system for college enrollment: students apply and
upload documents online, a **LangGraph** agent automatically checks
completeness, verifies documents, scores eligibility, makes an
approve/reject/waitlist decision and queues a notification — and **n8n**
handles the actual email delivery and scheduled follow-ups (reminders,
digests). Admins only need to step in for edge cases, via a manual
override that's always available.

```
┌────────────┐      REST/JSON       ┌──────────────────┐
│  Frontend   │ ───────────────────▶ │  FastAPI backend  │
│  (React)    │ ◀─────────────────── │                    │
└────────────┘                       │  ┌──────────────┐  │
                                      │  │  LangGraph    │  │
                                      │  │  review agent │  │
                                      │  │  chat agent   │  │
                                      │  └──────────────┘  │
                                      │  SQLite/Postgres    │
                                      └─────────┬──────────┘
                                                 │ notifications queued
                                                 │ + webhook ping
                                                 ▼
                                      ┌──────────────────┐
                                      │       n8n         │
                                      │  (email delivery,  │
                                      │   reminders,       │
                                      │   digests)         │
                                      └──────────────────┘
```

## What's automated

- **Application intake & course selection** — students self-serve; seat
  availability is computed live from `Program.total_seats`.
- **Document verification** — a LangGraph node checks required document
  types are present and runs an LLM-assisted plausibility check on each
  upload.
- **Eligibility scoring & decisioning** — rule-based score comparison
  (program minimum vs. applicant score) combined with an LLM-generated
  explanation, producing `approved` / `rejected` / `waitlisted` /
  `documents_pending` automatically on submit.
- **Seat management & waitlist promotion** — when an approved application
  is later rejected/withdrawn, the next waitlisted applicant for that
  program is auto-promoted.
- **Notifications** — every status change queues a notification; n8n
  polls/receives a ping and sends the actual email, then marks it
  delivered.
- **Reminders & digests** — n8n schedules nudge students who never
  finished their application, remind approved students to pay, and send
  admissions staff a daily digest — all pulling from read-only backend
  endpoints, no admin has to remember to do this manually.
- **Conversational assistant** — a second LangGraph-based chat agent
  answers student questions about programs, requirements, and their own
  application status, grounded in live database state.

Admins can always override any automated decision
(`POST /admin/applications/{id}/decision`) or re-run the agent after
manually verifying a document.

## Repo layout

```
backend/    FastAPI app, SQLAlchemy models, LangGraph agents
frontend/   React (Vite) student + admin UI
n8n/        Exportable n8n workflow JSON + integration docs
docker-compose.yml   Runs backend + frontend + n8n together
```

## Running it

### Quickest: Docker Compose

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API docs: http://localhost:8000/docs
- n8n: http://localhost:5678 (import workflows from `n8n/workflows/`, see `n8n/README.md`)

Demo admin login: `admin@college.edu` / `admin123` (seeded automatically).

### Local dev (no Docker)

Backend:

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed        # creates demo admin + sample programs
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The app works fully **offline** — with no `ANTHROPIC_API_KEY` or
`OPENAI_API_KEY` set, the LangGraph agents fall back to a deterministic
mock LLM so every workflow (document "verification", eligibility
reasoning, chat) still runs end-to-end. Set either key in `backend/.env`
(see `backend/.env.example`) to use a real model.

n8n is optional too: without `N8N_WEBHOOK_URL` configured, notifications
simply queue in the database and are visible in the admin dashboard's
notification log instead of being emailed.

## Tech choices

- **Backend**: FastAPI + SQLAlchemy + SQLite (swap `DATABASE_URL` for
  Postgres in production) + JWT auth.
- **Agents**: LangGraph (`backend/app/agents/`) orchestrates both the
  automated review workflow and the conversational assistant, on top of
  LangChain's model abstraction (Anthropic/OpenAI, or an offline mock).
- **Automation**: n8n owns all outbound communication and scheduling —
  see `n8n/README.md` for the full integration contract.
- **Frontend**: React + Vite, plain CSS (no UI framework dependency).

## Key API surface

See http://localhost:8000/docs for the full interactive schema. Highlights:

| Endpoint | Purpose |
|---|---|
| `POST /applications` / `PATCH /applications/{id}` / `POST /applications/{id}/submit` | Application lifecycle (submit triggers the review agent) |
| `POST /applications/{id}/documents` | Upload a document |
| `POST /applications/{id}/payments`, `POST /payments/{id}/confirm` | Fee payment tracking (mock gateway) |
| `POST /agent/chat` | Conversational assistant |
| `GET /admin/applications`, `POST /admin/applications/{id}/decision`, `GET /admin/stats` | Admin review & reporting |
| `GET /webhooks/pending-notifications`, `GET /webhooks/reminders/*` | Polled by n8n |
