# SalesGenie AI

**AI-Powered Intelligent Sales Forecasting Platform Using Predictive Analytics**

SalesGenie AI is an intelligent sales management and decision-support platform built using **FastAPI, Streamlit, SQLAlchemy, and Machine Learning**. It helps sales teams manage leads, analyze prospects, generate outreach drafts, prioritize opportunities, integrate CRM systems, and monitor sales performance.

## Features

| Module | Description |
|---|---|
| Lead Management | Create, update, search, filter, delete, and import leads through CSV. |
| Lead Intelligence | Analyze lead information and identify potential opportunities and information gaps. |
| AI Outreach | Generate personalized email drafts with configurable tone and communication goals. |
| Lead Scoring | Calculate explainable priority scores and demonstration conversion estimates. |
| CRM Integration | Support Salesforce and HubSpot integration components, mappings, and synchronization workflows. |
| Conversation Intelligence | Process conversation transcripts and maintain customer interaction records. |
| CRM Activities | Manage calls, meetings, tasks, and notes. |
| Analytics | Monitor sales metrics, lead performance, and response-time information. |
| Authentication | JWT-based authentication, session management, and role-based access control. |

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | Python, Streamlit, Pandas |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite, PostgreSQL |
| ORM and Migrations | SQLAlchemy, Alembic |
| Machine Learning | scikit-learn, NumPy, Pandas, Joblib |
| AI Integration | Configurable LLM provider, local template fallback |
| Testing | pytest, HTTPX, FastAPI TestClient |
| Deployment | Docker, Docker Compose |

## Architecture

```text
Streamlit Frontend
       |
       | HTTP / JSON
       v
FastAPI Backend
       |
       +-- Lead Management
       +-- Lead Intelligence
       +-- AI Outreach
       +-- Lead Scoring
       +-- CRM Integration
       +-- Conversation Intelligence
       +-- CRM Activities
       +-- Analytics
       |
       v
SQLAlchemy + Alembic
       |
       v
SQLite / PostgreSQL
```

## Project Structure

```text
.
|-- app/
|   |-- main.py
|   |-- routers/
|   |-- schemas/
|   |-- services/
|   |-- models/
|   |-- ml/
|   `-- utils/
|-- frontend/
|   |-- Home.py
|   |-- pages/
|   `-- components/
|-- migrations/
|-- data/
|-- artifacts/
|-- docs/
|   `-- backend-audits/
|-- tests/
|-- requirements.txt
|-- alembic.ini
|-- .env.example
`-- README.md
```

## Installation and Setup

**Prerequisites:** Python 3.12 recommended.

### 1. Clone the repository

```bash
git clone <repository-url>
cd <project-directory>
```

### 2. Create a virtual environment and install dependencies

```bash
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
copy .env.example .env
```

Configure database and optional AI provider settings in `.env`. SQLite is used by default.

### 4. Run database migrations

```bash
.venv\Scripts\python.exe -m alembic upgrade head
```

### 5. Start the backend

```bash
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### 6. Start the frontend

Open another terminal:

```bash
.venv\Scripts\python.exe -m streamlit run frontend/Home.py
```

**Application URLs:**

| Service | URL |
|---|---|
| Streamlit Frontend | http://localhost:8501 |
| FastAPI Backend | http://127.0.0.1:8000 |
| API Swagger Documentation | http://127.0.0.1:8000/docs |
| OpenAPI Specification | http://127.0.0.1:8000/openapi.json |
| Health Check | http://127.0.0.1:8000/health |

## API Documentation

Project documentation is organized in [`docs/project-documentation/`](docs/project-documentation/README.md).

The backend provides REST APIs for lead management, intelligence, outreach, scoring, authentication, CRM integrations, conversations, activities, and analytics.

Detailed endpoint specifications are available in:

- [`docs/project-documentation/API_REFERENCE.md`](docs/project-documentation/API_REFERENCE.md)
- [`docs/project-documentation/`](docs/project-documentation/README.md) — user, deployment and known-issues documentation

Interactive API documentation is available through FastAPI Swagger UI at `/docs`.

## Machine Learning

The platform includes an optional logistic-regression demonstration model for lead conversion estimation.

Train the model using:

```bash
.venv\Scripts\python.exe -m app.ml.train
```

**Note:** The demonstration model uses synthetic data and should not be considered validated real-world sales forecasting. A heuristic fallback is available when trained model artifacts are unavailable.

## Testing

Run the automated test suite:

```bash
.venv\Scripts\python.exe -m pytest -q
```

Backend performance and audit documentation is maintained under `docs/backend-audits/`.

## Important Notes

- FastAPI is the active backend framework.
- `frontend/Home.py` is the supported Streamlit entry point; the legacy root-level `frontend.py` should not be used.
- Outreach generates drafts only; it does not send emails.
- CRM live synchronization requires provider configuration and authorization.
- HubSpot operations are currently restricted in the local environment and may return HTTP 503.
- Never commit `.env` files, credentials, tokens, or real customer data.

---

**SalesGenie AI — Intelligent Lead Management and Sales Decision Support.**
