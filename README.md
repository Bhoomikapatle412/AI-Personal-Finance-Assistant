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
- SQLite for local development.
- PostgreSQL for production.
- A Gemini API key only when using AI-assisted transaction entry.

The repository pins Python 3.13.18 for Render and the automated CI workflow. Local development can use another supported Python release.

## Local setup (Windows PowerShell)

1. Clone the repository and enter the project folder.
2. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Install application dependencies:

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

Paste the generated value into `.env` as `SECRET_KEY`. Keep `.env` private and never commit it.

5. Apply database migrations and add default categories:

```powershell
flask --app app db upgrade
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
| `APP_ENV` | Use `development` locally and `production` on Render. |
| `SECRET_KEY` | Private Flask session and CSRF signing key. Production startup requires at least 32 characters. |
| `DATABASE_URL` | SQLAlchemy connection URL. Local default is SQLite; production requires PostgreSQL. Render supplies this from the Blueprint database. |
| `GEMINI_API_KEY` | Optional Gemini key for AI-assisted transaction understanding. Set privately in the Render dashboard when needed. |
| `GEMINI_MODEL` | Gemini model identifier; defaults to the application-configured model. |
| `RATELIMIT_STORAGE_URI` | Rate-limit backend. The Render Blueprint uses `memory://` with one Gunicorn worker. Use shared Redis storage before horizontal scaling. |
| `SESSION_COOKIE_SECURE` | Enables Secure cookies for local HTTPS testing. Production always enables it. |
| `FLASK_DEBUG` | Enables the development debugger only outside production. |

## Security and runtime notes

- CSRF protection is enabled for state-changing HTML forms and JSON requests.
- Login attempts are limited to 5 per minute and registration attempts to 5 per hour per client IP.
- Production requires an explicit strong secret and PostgreSQL database URL. It refuses to start with SQLite.
- PostgreSQL URLs from Render are normalized to the SQLAlchemy `psycopg` driver.
- Session cookies are HTTP-only, SameSite=Lax and Secure in production.
- Render's trusted proxy headers are handled with a one-hop `ProxyFix` configuration.
- `/healthz` checks the database connection and is configured as the Render health check.
- The Render configuration uses one Gunicorn worker and four threads so the in-memory rate limiter is shared by requests within that process. Use shared Redis before adding multiple workers or instances.
- Do not commit `.env`, database files, API keys, generated reports or user financial data.

## Tests

Install test dependencies:

```powershell
pip install -r requirements-dev.txt
```

Run the complete suite:

```powershell
python -m pytest -q
```

Compile the application modules:

```powershell
python -m compileall -q app.py config.py extensions.py models routes services migrations
```

GitHub Actions runs the test suite and applies every migration to a fresh PostgreSQL 16 database on pushes to the configured branches and on pull requests to `main`.

## Zero-cost Railway + Neon deployment

The application can also run on Railway's Free plan with a separate Neon Free PostgreSQL database. This path avoids provisioning Render's paid resources.

### Railway web service

- Connect this repository to Railway and select the `chore/production-deployment` branch (or the production branch selected by the maintainer).
- Use Python 3.13.18 and the Railpack builder.
- Build command: `pip install -r requirements-prod.txt`.
- Pre-deploy command: `flask --app app db upgrade && python seed.py`.
- Start command: `gunicorn -c gunicorn.conf.py wsgi:app`.
- Set `APP_ENV=production`, a random `SECRET_KEY` of at least 32 characters, `DATABASE_URL` to the Neon PostgreSQL connection string, and `RATELIMIT_STORAGE_URI=memory://`.
- Add `GEMINI_API_KEY` only when AI entry is configured and the key is eligible for Google's free API tier. Never commit API keys or database credentials.
- Generate a Railway public domain and verify `/healthz` returns `{"status":"ok"}`.

### Neon database

- Create a Neon project on the Free plan in a region close to the Railway service when possible.
- Use the direct (non-pooled) PostgreSQL connection string for this single-worker deployment and configure it as Railway's `DATABASE_URL`.
- Keep database credentials in Railway Variables, not in this repository or screenshots.
- Neon Free currently documents 100 compute-hours, 1 GB database storage, and 5 GB public network transfer per project/month. Compute scales to zero after inactivity; check current quotas in the Neon console before relying on the service.

### Free-tier constraints and safety

- Railway Free is a $0 plan with no credit card required. Its current documentation lists $5 of monthly resource credits, one project, up to three services, and a 0.5 GB RAM limit per service. Free container services sleep after 5–10 minutes without outbound traffic and wake on request. If the included monthly credit is exhausted, services stop until the next cycle or an upgrade; do not upgrade for a zero-cost deployment.
- The one-time Trial grant is separate from the permanent Free plan. Trial services stop when the 30-day period or trial credit ends; switch to Free manually. Trial-created Railway volumes have a separate data-retention warning. This deployment uses Neon for PostgreSQL rather than a Railway volume.
- Before switching from Trial to Free, set the Railway service memory limit to no more than 512 MB and verify that the application stays healthy at that limit.
- Neon Free quotas are separate from Railway credits. If Neon compute or transfer quotas are exhausted, database access may be suspended until the quota resets or the plan changes.
- A free Gemini API tier may use submitted prompts and responses to improve Google's products. Do not send real or sensitive financial details through AI entry unless the applicable data terms are acceptable. Do not attach billing or buy credits for a zero-cost deployment.
- Free tiers and quotas can change. Recheck the providers' official pricing pages before deployment or renewal.

Official references: [Railway Free plan](https://docs.railway.com/pricing/free-plan), [Railway plans](https://docs.railway.com/pricing/plans), [Railway pre-deploy commands](https://docs.railway.com/deployments/pre-deploy-command), [Neon Free plan quotas](https://neon.com/docs/introduction/plans), [Gemini API pricing and data use](https://ai.google.dev/gemini-api/docs/pricing).

## Render deployment

The root `render.yaml` defines a Render Blueprint with:

- A Python web service in the Singapore region.
- A managed PostgreSQL database in the Singapore region.
- A generated `SECRET_KEY` and database connection string.
- A pre-deploy command that runs `flask --app app db upgrade`.
- An initial-deploy hook that seeds default categories.
- Gunicorn as the production WSGI server.
- A database-backed `/healthz` health check.
- Auto-deploys only when the repository's CI checks pass.

### Deploying the Blueprint

1. Merge the verified production-readiness pull request into `main`.
2. In Render, create a new Blueprint using this repository and the `main` branch.
3. Review the selected service and database plans and all charges before syncing. The Blueprint uses paid compute and a paid PostgreSQL plan; it is not a free-tier production database.
4. Sync the Blueprint. Render installs `requirements-prod.txt`, applies migrations before starting the web service, and seeds default categories after the first successful deploy.
5. Add `GEMINI_API_KEY` through the Render service's Environment settings only when AI entry is required. Never put the key in this repository.
6. Confirm the service is healthy at `/healthz`, then test registration, login, transactions, AI entry (if configured), goals, reports and exports.

The Render Blueprint provisions a new, empty PostgreSQL database. It does **not** copy transactions or account data from a local SQLite database. Do not assume local financial records have been transferred; a separate, backed-up data migration is required before relying on the hosted database for existing records.

Render references: [Flask deployment guide](https://render.com/docs/deploy-flask), [Blueprint specification](https://render.com/docs/blueprint-spec), and [pre-deploy commands](https://render.com/docs/deploys).

## Database changes

Use Flask-Migrate for schema changes. Apply committed migrations with:

```powershell
flask --app app db upgrade
```

Do not delete or replace the local database as a way to apply migrations; it may contain personal financial records.
