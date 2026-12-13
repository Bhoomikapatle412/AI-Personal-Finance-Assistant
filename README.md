# Money Journal

Money Journal is an AI-assisted personal finance application for recording transactions, monitoring spending, planning budgets and savings goals, managing recurring payments, and reviewing financial reports.

## Features

- Financial dashboard with cash-flow summaries, charts and spending alerts.
- Manual and AI-assisted transaction entry.
- Category-based transaction search and management.
- Monthly budgets and spending comparisons.
- Recurring transactions with pause/resume and due processing.
- Subscription and bill schedules, payment history, reminders and cancellation.
- Financial goals with contributions and progress tracking.
- Financial reports with daily, monthly, quarterly and yearly grouping.
- CSV transaction export and PDF financial statement export.

## Requirements

- Python 3.10 or newer.
- SQLite for local development, or a supported SQLAlchemy database URL.
- A Gemini API key only when using AI-assisted transaction entry.

## Local setup (Windows PowerShell)

1. Clone the repository and enter the project folder.
2. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Generate a strong secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into `SECRET_KEY` in `.env`. Keep `.env` private and never commit it.

5. Apply database migrations and seed default categories:

```powershell
flask db upgrade
python seed.py
```

6. Start the development server:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## Environment variables

| Variable | Purpose |
|---|---|
| `APP_ENV` | Use `development` locally and `production` in deployment. |
| `SECRET_KEY` | Strong, private Flask session and CSRF signing key. Production startup fails when it is missing or shorter than 32 characters. |
| `DATABASE_URL` | SQLAlchemy database connection string. Defaults to local SQLite. |
| `GEMINI_API_KEY` | Gemini key for AI-assisted transaction understanding. |
| `GEMINI_MODEL` | Gemini model identifier. |
| `RATELIMIT_STORAGE_URI` | Rate-limit storage backend. Local default is `memory://`. |
| `SESSION_COOKIE_SECURE` | Enables secure cookies for local HTTPS testing. Production always enables secure cookies. |
| `FLASK_DEBUG` | Enables the development debugger only outside production. |

## Security notes

- CSRF protection is enabled for state-changing form and JSON requests. The shared browser fetch wrapper sends the CSRF header for unsafe fetch methods.
- Authentication and financial routes require login where applicable.
- Login attempts are limited to 5 per minute per client IP; registration attempts are limited to 5 per hour per client IP.
- Session cookies are HTTP-only and use SameSite=Lax. Production uses Secure cookies and requires HTTPS.
- Production requires a configured secret key; no predictable default key is used.
- For multi-worker production deployments, set `RATELIMIT_STORAGE_URI` to a shared Redis-compatible service. The in-memory backend is intended for development or a single-process deployment.
- Deploy behind HTTPS and configure any reverse proxy to forward client addresses only when the proxy is trusted.
- Do not commit `.env`, database files, API keys, generated reports or user financial data.

## Tests

Run the complete suite:

```powershell
python -m pytest -q
```

Run security regression tests only:

```powershell
python -m pytest -q test_security.py
```

## Database changes

Use Flask-Migrate for schema changes. Apply committed migrations with:

```powershell
flask db upgrade
```

Do not delete or replace the local database as a way to apply migrations; it may contain personal financial records.
