# 📊 Sales Insight Automator — Rabbitt AI

> Upload a CSV/Excel sales file → AI generates an executive brief → delivered to any inbox.

---

## Live URLs

| Service | URL |
|---|---|
| **Frontend** | `https://sales-insight-automator.vercel.app` |
| **Backend API** | `https://sales-insight-automator-api.onrender.com` |
| **Swagger UI** | `https://sales-insight-automator-api.onrender.com/docs` |
| **ReDoc** | `https://sales-insight-automator-api.onrender.com/redoc` |

---

## Architecture Overview

```
┌──────────────────────┐       ┌────────────────────────────┐
│  React SPA (Vite)    │──────▶│  FastAPI Backend            │
│  Vercel / Nginx      │  REST │  Render / Docker            │
└──────────────────────┘       │  ┌──────────────────────┐  │
                                │  │  file_parser.py       │  │
                                │  │  (pandas CSV/XLSX)    │  │
                                │  └──────────┬───────────┘  │
                                │             │               │
                                │  ┌──────────▼───────────┐  │
                                │  │  ai_service.py        │  │
                                │  │  (Gemini / Groq)      │  │
                                │  └──────────┬───────────┘  │
                                │             │               │
                                │  ┌──────────▼───────────┐  │
                                │  │  email_service.py     │  │
                                │  │  (SMTP / SendGrid)    │  │
                                │  └──────────────────────┘  │
                                └────────────────────────────┘
```

---

## Quick Start — docker-compose

### 1. Clone

```bash
git clone https://github.com/your-org/sales-insight-automator.git
cd sales-insight-automator
```

### 2. Configure environment

```bash
cp backend/.env.example backend/.env
# Edit backend/.env — add your API keys (see below)
```

### 3. Spin up

```bash
docker compose up --build
```

| Service | Local URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |

### 4. Run a quick test

```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -F "file=@sales_q1_2026.csv" \
  -F "recipient_email=you@example.com"
```

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and fill in:

```dotenv
# ── LLM ──────────────────────────────────
LLM_PROVIDER=gemini           # or "groq"
GEMINI_API_KEY=<your key>
GEMINI_MODEL=gemini-1.5-flash

# GROQ alternative
GROQ_API_KEY=<your key>
GROQ_MODEL=llama3-8b-8192

# ── Email ─────────────────────────────────
EMAIL_PROVIDER=smtp            # or "sendgrid"

# SMTP (Gmail works with an App Password)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=<app password>
FROM_EMAIL=you@gmail.com

# SendGrid alternative
SENDGRID_API_KEY=<your key>

# ── Security ──────────────────────────────
API_KEY=<strong-random-string>  # sent as X-API-Key header
```

> **Dev mode**: If `API_KEY` is left as `dev-insecure-key`, the key check is skipped so you can test without headers.

---

## Security Model

### 1. API Key Authentication
Every production request must include `X-API-Key: <key>` in the request header. Missing or incorrect keys return `403 Forbidden`. The key is stored as an environment variable and never hardcoded.

### 2. Rate Limiting
Powered by **SlowAPI** (token-bucket, per IP): `10 requests / minute` on the `/analyze` endpoint. Exceeded requests return `429 Too Many Requests`. This prevents resource exhaustion and LLM cost abuse.

### 3. Input Validation
- File extension whitelist: `.csv`, `.xlsx`, `.xls` only.
- File size cap: 10 MB.
- Row cap: 10,000 rows.
- Email validated with a strict regex before any processing occurs.

### 4. Security Headers
A custom `SecurityHeadersMiddleware` injects the following on every response:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Strict-Transport-Security` (HSTS)
- `Permissions-Policy`

### 5. Container Security
The Docker image uses a **multi-stage build** and runs as a **non-root user** (`appuser`). The final image contains only runtime dependencies.

### 6. CORS
Configured via FastAPI's `CORSMiddleware`. Restrict `allow_origins` to your exact frontend domain in production (e.g., `["https://sales-insight-automator.vercel.app"]`).

---

## CI/CD Pipeline (GitHub Actions)

Triggers on every **Pull Request to `main`** and on **push to `main`**.

```
PR / Push to main
   │
   ├─ backend-lint-and-build
   │     ├── flake8 (lint)
   │     ├── black --check (formatting)
   │     └── docker build (validates Dockerfile)
   │
   ├─ frontend-lint-and-build
   │     ├── eslint
   │     ├── vite build
   │     └── docker build
   │
   └─ compose-smoke-test (runs after both pass)
         ├── docker compose up --build
         ├── health-check backend /health → 200
         ├── curl frontend :3000 → 200
         └── docker compose down
```

---

## API Reference

Full interactive documentation at `/docs` (Swagger UI) or `/redoc`.

### `POST /api/v1/analyze`

| Parameter | Type | Description |
|---|---|---|
| `file` | `multipart/form-data` | `.csv` or `.xlsx` sales file |
| `recipient_email` | `form string` | Email to receive the brief |

**Headers**
```
X-API-Key: <your-api-key>
```

**Success response** `200`
```json
{
  "success": true,
  "message": "Summary generated and sent to exec@company.com.",
  "filename": "sales_q1_2026.csv",
  "rows": 6,
  "recipient": "exec@company.com",
  "preview_summary": "## Executive Sales Brief…"
}
```

---

## Deployment

### Backend → Render

1. Connect your GitHub repo to [Render](https://render.com).
2. Use the included `render.yaml` (Infrastructure as Code) or create a **Web Service** manually:
   - **Runtime**: Docker
   - **Dockerfile path**: `./backend/Dockerfile`
   - Set env vars in the Render dashboard.

### Frontend → Vercel

```bash
cd frontend
npx vercel --prod
# Set VITE_API_URL=https://your-backend.onrender.com in Vercel project settings
```

Or connect the repo via the Vercel dashboard and set `Root Directory` to `frontend`.

---

## Project Structure

```
sales-insight-automator/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, middleware setup
│   │   ├── routers/
│   │   │   └── analyze.py        # POST /api/v1/analyze
│   │   ├── services/
│   │   │   ├── file_parser.py    # CSV/Excel ingestion
│   │   │   ├── ai_service.py     # Gemini / Groq integration
│   │   │   └── email_service.py  # SMTP / SendGrid delivery
│   │   └── middleware/
│   │       └── security.py       # Security headers
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx               # SPA with upload + states
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── vercel.json
│   ├── vite.config.js
│   ├── package.json
│   └── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml                # GitHub Actions pipeline
├── docker-compose.yml
├── render.yaml
└── README.md
```

---

## Test Data

A sample file is included for initial testing:

`sales_q1_2026.csv`
```
Date,Product_Category,Region,Units_Sold,Unit_Price,Revenue,Status
2026-01-05,Electronics,North,150,1200,180000,Shipped
2026-01-12,Home Appliances,South,45,450,20250,Shipped
...
```

---

*Built by the Rabbitt AI Engineering Team · Sprint prototype · March 2026*
