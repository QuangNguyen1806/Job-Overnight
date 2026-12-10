# Job Overnight

Job Overnight helps job seekers store a resume, compare postings, evaluate fit, prepare applications with browser autofill, and track manual submission and follow-up check-ins. You always review employer forms yourself; the product does not auto-submit applications.

This repository is a monorepo:

| Path | Role |
|------|------|
| [`backend/`](backend/) | FastAPI API, PostgreSQL models, migrations, autofill and evaluation services |
| [`frontend/`](frontend/) | React (Vite) web app for resume, jobs, applications, and check-ins |
| [`extension/`](extension/) | Chrome extension for detecting and filling Greenhouse application forms |
| [`docker-compose.yml`](docker-compose.yml) | Local PostgreSQL (pgvector) for development |

API reference when the server is running: [http://localhost:8000/docs](http://localhost:8000/docs)

Health check: `GET /health`

---

## What the system does

1. **Account** — Register and sign in; the frontend and extension use JWT bearer tokens.
2. **Resume** — Upload a PDF resume, edit extracted fields, and save **application answers** that are not on the resume (work authorization, availability, sourcing defaults, and similar).
3. **Jobs and matching** — Import job URLs, run resume comparison and match/company evaluation when criteria are configured.
4. **Applications** — The extension prepares autofill on Greenhouse boards; you submit on the employer site, then confirm in the web app.
5. **Check-ins** — After confirmation, follow-up check-ins can be scheduled; a worker sends email when configured.

---

## Prerequisites

- **Python 3.12+** (3.11+ usually works; match your team if documented elsewhere)
- **Node.js 18+** and npm
- **Docker** (recommended for PostgreSQL)
- **Google Chrome** (or Chromium) for the extension
- API keys as needed: OpenRouter (or configured LLM), optional Resend for email, optional DOL key for remote labor data, JWT secret for auth

---

## Local setup

### 1. Clone and configure environment

```bash
git clone https://github.com/QuangNguyen1806/Job-Overnight.git
cd Job-Overnight
cp .env.example backend/.env
```

Edit `backend/.env`. At minimum:

- `DATABASE_URL` — must match your Postgres user, password, and database name
- `JWT_SECRET_KEY` — set a long random secret for local auth
- `OPENROUTER_API_KEY` / `LLM_BASE_URL` / `OPENROUTER_MODEL` — for resume analysis, comparison, and tailoring where used
- `ENABLE_APPLICATION_ROUTES=1` — required for `/api/applications` and extension autofill flows
- `CORS_ORIGINS` — include your frontend origin (e.g. `http://localhost:5173`)
- `VITE_API_URL` — copy to `frontend/.env` or export for Vite (default `http://localhost:8000`)

For Docker Postgres from this repo, use credentials from [`docker-compose.yml`](docker-compose.yml):

```env
DATABASE_URL=postgresql+psycopg://jobovernight:jobovernight@localhost:5432/jobovernight
```

Do not commit `.env` files or secrets.

### 2. Database

From the repository root:

```bash
docker compose up -d --wait
```

Then from `backend/`:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r ../requirements.txt
alembic upgrade head
```

### 3. Labor compliance database (optional)

When `LABOR_PROVIDER=local`, some evaluations use a SQLite labor database at `backend/data/labor/labor.db`. That file is gitignored because of size. Obtain it from your team or generate it with `backend/scripts/import_labor_data.py` if present in your branch.

### 4. Backend API

```bash
cd backend
source .venv/bin/activate
export ENABLE_APPLICATION_ROUTES=1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

For a production-like API locally (multiple sync workers; `--reload` stays single-process):

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
```

### 5. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173), register, and sign in.

### 6. Chrome extension

1. Open `chrome://extensions`
2. Enable **Developer mode**
3. **Load unpacked** → select the `extension/` folder
4. Sign in in the extension with the same account as the web app (API base `http://localhost:8000`)

The extension targets Greenhouse job boards (`boards.greenhouse.io`, `job-boards.greenhouse.io`).

### 7. Check-in email worker (optional)

With `RESEND_API_KEY` and `NOTIFICATION_EMAIL` set in `backend/.env`:

```bash
cd backend
source .venv/bin/activate
export FRONTEND_URL=http://localhost:5173
python -m app.services.checkin_worker
```

The worker polls on an interval (see service implementation) and sends due check-in emails.

---

## Running tests

From `backend/` with the virtual environment active:

```bash
python -m pytest
```

Some tests need PostgreSQL or external keys; see individual test modules and `backend/README.md` for backend-specific notes.

Frontend:

```bash
cd frontend
npm run build
```

---

## Project layout (backend)

Routers mounted in [`backend/app/main.py`](backend/app/main.py) include authentication, resume, check-ins, companies, evaluations, match criteria, jobs, and (when enabled) applications. Resume data lives in `user_profiles.extracted_data`, including optional `application_preferences` for autofill. Supplemental question copy is defined in [`backend/app/services/questions_to_ask.txt`](backend/app/services/questions_to_ask.txt).

More detail: [`backend/README.md`](backend/README.md)

---

## Branches

**`main`** tracks the latest integrated stack (same tip as `integration/full_integration`). Clone and branch from `main` for day-to-day work. The older `setup/backend-structure` branch may lag behind; prefer `main` unless a course handout names another branch.

---

## License and contribution

Course / team project for NYU Project Inspiron (Job Overnight). Follow your course and repository policies for commits, reviews, and secrets.