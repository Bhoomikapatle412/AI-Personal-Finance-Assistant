# Money Journal

<p align="center">
  <strong>Your money, better understood.</strong><br />
  An AI-assisted personal finance app for tracking transactions, understanding spending, and planning financial goals.
</p>

<p align="center">
  <a href="https://moneyjournal.up.railway.app/"><strong>Open Money Journal</strong></a>
  ·
  <a href="https://github.com/Bhoomikapatle412/AI-Personal-Finance-Assistant">Source Code</a>
</p>

## Live application

**Live URL:** https://moneyjournal.up.railway.app/

Money Journal is deployed on Railway and uses a PostgreSQL database hosted by Neon. Open the live link above to create an account or sign in.

> The hosted app is a live deployment. Availability and usage limits depend on the Railway and Neon plans currently attached to the services.

## About the project

Money Journal is a personal finance management application that helps users record income and expenses, monitor their financial position, and make more informed decisions. It combines manual transaction management with AI-assisted entry and financial planning tools in one workspace.

## Features

- **Financial dashboard** — view balance, income, expenses, monthly activity, charts, and financial insights.
- **Transaction management** — add, edit, delete, search, and filter income and expense records.
- **AI transaction entry** — describe a transaction in natural language, review the extracted details, and confirm before saving.
- **Financial goals** — create savings goals, record contributions, and monitor progress.
- **Budgets** — set category-based spending limits and review budget performance.
- **Recurring transactions** — manage repeating income and expenses.
- **Subscriptions and bills** — track scheduled payments and payment history.
- **Financial reports** — review financial activity across reporting periods.
- **Exports** — export transaction data and financial statements.

## Technology stack

- **Backend:** Python, Flask
- **Database:** PostgreSQL in production; SQLite for local development
- **ORM and migrations:** SQLAlchemy, Flask-Migrate
- **Authentication and security:** Flask-Login, Flask-WTF/CSRF protection, Flask-Limiter
- **AI integration:** Google Gemini API
- **Production server:** Gunicorn
- **Hosting:** Railway
- **Managed PostgreSQL:** Neon
- **Testing:** pytest, GitHub Actions

## Run locally

### Prerequisites

- Python 3.10 or newer
- Git
- A Gemini API key for AI-assisted transaction entry

The repository pins Python 3.13.18 for the hosted deployment and CI workflow.

### 1. Clone the repository

```bash
git clone https://github.com/Bhoomikapatle412/AI-Personal-Finance-Assistant.git
cd AI-Personal-Finance-Assistant
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file:

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux**
```bash
cp .env.example .env
```

Generate a strong Flask secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Add the generated value to `.env` as `SECRET_KEY`. Add your Gemini API key as `GEMINI_API_KEY` if you plan to use AI transaction entry.

Never commit `.env`, API keys, database credentials, or real financial data.

### 5. Set up the database

For local development, the application uses SQLite by default.

```bash
flask --app app db upgrade
python seed.py
```

### 6. Start the application

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Environment variables

| Variable | Purpose |
|---|---|
| `APP_ENV` | Application environment, such as `development` or `production`. |
| `SECRET_KEY` | Secret used to sign sessions and CSRF tokens. Use a strong, private value. |
| `DATABASE_URL` | SQLAlchemy database connection URL. Local development defaults to SQLite; production requires PostgreSQL. |
| `GEMINI_API_KEY` | Google Gemini API key used for AI-assisted transaction entry. |
| `GEMINI_MODEL` | Gemini model identifier. The application uses its configured default when omitted. |
| `RATELIMIT_STORAGE_URI` | Storage backend for request rate limits. The current single-worker deployment uses `memory://`. |

Set secrets through your hosting provider's environment-variable settings, not in source code.

## Tests

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

Run the test suite:

```bash
python -m pytest -q
```

Compile the application modules:

```bash
python -m compileall -q app.py config.py extensions.py models routes services migrations
```

GitHub Actions runs automated checks, including the test suite and database migration checks against PostgreSQL.

## Deployment overview

The live application is hosted on **Railway**, with **Neon PostgreSQL** as its database.

The production service uses Gunicorn and applies database migrations before serving the application. The `/healthz` endpoint is available for service health checks.

For a new deployment, configure the hosting service with the production environment variables, install `requirements-prod.txt`, run the database migrations, and start the app with:

```bash
gunicorn -c gunicorn.conf.py wsgi:app
```

Do not point a production deployment at a local SQLite database. The production configuration expects PostgreSQL.

### Important deployment and data notes

- Keep the database connection string, Flask secret key, and Gemini API key private.
- Free hosting and database plans have usage limits and may suspend, sleep, or restrict services when quotas are reached. Check the providers' current plan details.
- A newly provisioned database does not automatically contain records from a previous local database. Existing financial data requires a separate, verified backup and migration.
- Do not use real or sensitive financial information with an AI provider unless you have reviewed and accepted the provider's applicable data-use terms.

## Security

- CSRF protection for state-changing requests.
- Rate limiting for authentication endpoints.
- Secure, HTTP-only session cookies in production.
- Production startup validation for the secret key and PostgreSQL configuration.
- Database health check at `/healthz`.

## Repository

**GitHub:** https://github.com/Bhoomikapatle412/AI-Personal-Finance-Assistant

---

<p align="center">
  <strong>Money Journal</strong><br />
  Your money, better understood.
</p>
