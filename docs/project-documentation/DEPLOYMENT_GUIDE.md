# SalesGenie AI — Deployment and Local Setup Guide

**Scope:** Local development and demonstration setup. This guide does not claim that a production deployment has been completed or independently validated.

## 1. Prerequisites

- Windows with PowerShell or Command Prompt (examples below use Windows paths).
- Python 3.12 recommended by the root README.
- Git and internet access to install Python packages.
- A supported database configuration; SQLite is the default documented setup.

The repository's requirements file includes FastAPI, Uvicorn, Streamlit, SQLAlchemy, Alembic, pandas, NumPy, scikit-learn, HTTPX and pytest.

## 2. Create the environment and install dependencies

Run from the repository root:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If Python 3.12 is not available through the Windows launcher, use an installed compatible Python version to create the environment.

## 3. Configure environment variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Review `.env.example` and configure only the services needed for the demo. SQLite is the default documented database. Optional AI, Google OAuth and CRM integrations require valid provider settings and credentials.

The API documentation specifies `SALESGENIE_JWT_SECRET` as the JWT signing secret and requires at least 32 characters. This variable is not present in the checked-in `.env.example`; configure it through the application's supported environment mechanism before using the relevant JWT authentication flow. Never commit the real `.env` file or secrets.

Keep CRM live synchronization disabled unless a controlled live integration test has been authorized.

## 4. Apply database migrations

The root `alembic.ini` points to the `migrations` directory and configures SQLite by default. From the repository root:

```powershell
.venv\Scripts\python.exe -m alembic upgrade head
```

Do not delete or reinitialize an existing database as a troubleshooting shortcut. Check the configured database URL and migration state first.

## 5. Start the backend

From the repository root:

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The application entry point is `app.main:app`.

## 6. Start the frontend

Open a second terminal in the repository root:

```powershell
.venv\Scripts\python.exe -m streamlit run frontend/Home.py
```

## 7. Local application URLs

| Service | URL |
|---|---|
| Streamlit frontend | http://localhost:8501 |
| FastAPI backend | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| OpenAPI JSON | http://127.0.0.1:8000/openapi.json |
| Health endpoint | http://127.0.0.1:8000/health |

## 8. Basic verification

1. Open `/health` and confirm the backend responds.
2. Open `/docs` and confirm Swagger UI loads.
3. Open the frontend at port 8501.
4. Sign in using the configured authentication method.
5. Use non-sensitive demo data for initial checks.

The test-results document records a historical execution dated 2026-10-28. It is not a fresh test run of the environment you are installing now.

Run the automated tests after installing dependencies:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

## 9. External integrations

- **AI provider:** Configure a provider and valid API key only when testing external generation. The local outreach template fallback is available.
- **Google OAuth:** Configure client credentials and the matching redirect URI before testing OAuth.
- **Salesforce/HubSpot:** Configure provider credentials and permissions. Start with mappings, previews and dry-run operations. Do not enable live writes without authorization.
- **HubSpot local limitation:** The API documentation records HTTP 503 behavior under the current local authentication mode. Registered routes do not prove that the external integration is operational.

## 10. Production deployment caveat

This is a local setup guide. The available test evidence does not establish a completed production cloud deployment, a live PostgreSQL deployment, Docker staging validation, backup/restore testing or a production rollback exercise. Those require separate execution and evidence before describing the application as production-deployed.
