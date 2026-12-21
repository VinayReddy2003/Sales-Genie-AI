# CI/CD, Backup and Rollback Guide

**Deliverable:** 05 — CI/CD pipeline and backup/rollback documentation  
**Repository scope:** SalesGenie AI repository configuration inspected for this deliverable  
**Owner:** DevOps  
**Status:** Done — repository configuration reviewed and backup/restore/rollback procedures documented. CI/CD automation, scheduled backups and executed recovery drills are explicitly recorded as evidence gaps where not present.

> **Evidence boundary:** This document describes checked-in configuration and recommended operator procedures. It does not claim that a production CI/CD pipeline, scheduled backup, restore drill, or rollback exercise has been executed.

## 1. Current implementation inventory

| Area | Repository evidence | Current status |
|---|---|---|
| Container build | Root `Dockerfile` | Present |
| Multi-service local deployment | Root `docker-compose.yml` | Present |
| PostgreSQL persistence | Compose named volume `db_data` mounted at PostgreSQL data directory | Configured |
| Database migrations | `alembic.ini`, `migrations/env.py`, `migrations/versions/` | Present; application container runs `alembic upgrade head` on startup |
| GitHub Actions workflow | No files found under `.github/workflows/` in the inspected repository tree | No repository-defined GitHub Actions pipeline identified |
| Automated backup schedule/script | No checked-in backup job or backup script identified in the inspected repository tree | Not configured in checked-in project files |
| Restore/rollback automation | No checked-in automated restore or application rollback workflow identified | Not configured in checked-in project files |

The repository includes Docker-based local deployment configuration. That is not, by itself, evidence of a production deployment or a CI/CD pipeline.

## 2. Existing container deployment

### 2.1 Dockerfile behavior

The root `Dockerfile`:

- Uses `python:3.12-slim`.
- Installs dependencies from `requirements.txt`.
- Copies the application into `/opt/salesgenie`.
- Exposes ports 8000 and 8501.
- Runs `alembic upgrade head` before starting Uvicorn on port 8000.

The default Docker command starts the API. The Compose frontend service overrides the command to start Streamlit on port 8501.

### 2.2 Docker Compose services

The root `docker-compose.yml` defines:

- **postgres:** PostgreSQL 16 Alpine, with a persistent named volume called `db_data` and a `pg_isready` health check.
- **backend:** Builds from the root Dockerfile, connects to PostgreSQL, and publishes port 8000 only on host loopback (`127.0.0.1`).
- **frontend:** Builds from the same Dockerfile, starts Streamlit, and publishes port 8501 only on host loopback.

The Compose configuration sets `CRM_LIVE_SYNC_ENABLED=false` and `LLM_PROVIDER=mock` for the backend service. The HubSpot local database is configured at `/tmp/salesgenie-hubspot.db`, which is not the PostgreSQL named volume.

### 2.3 Required local configuration

The Compose file requires these values from a private environment file:

- `POSTGRES_PASSWORD`
- `SALESGENIE_JWT_SECRET`

Do not commit the environment file, passwords, API keys, OAuth secrets, tokens, database dumps, or customer data.

### 2.4 Start and inspect the local Compose stack

Run these commands from the repository root after Docker Compose and the private environment file have been configured:

```bash
docker compose config
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 backend
docker compose logs --tail=100 frontend
```

The Compose configuration binds the application ports to localhost. It is suitable for a local/demo environment as checked in; production exposure requires a separately designed and secured deployment configuration.

## 3. PostgreSQL backup procedure

The Compose PostgreSQL data is persisted in the Docker named volume `db_data`. A named volume is persistence, not a backup: it does not protect against volume deletion, host loss, corruption, or accidental destructive changes.

Create a backup directory outside version control and ensure it is excluded from Git:

```bash
mkdir -p backups
```

Create a PostgreSQL custom-format dump:

```bash
docker compose exec -T postgres pg_dump -U salesgenie -d salesgenie -Fc > backups/salesgenie_YYYYMMDD_HHMMSS.dump
```

Replace the timestamp placeholder with the actual backup date and time. Confirm that the resulting file exists and has a non-zero size. Store a copy in access-controlled storage separate from the machine hosting Docker. Protect backups because they may contain customer and account information.

**Backup record to retain:** timestamp, source environment, database name, dump filename, file size, operator, and storage location. Do not record secrets in the backup log.

This is a documented manual procedure. The repository does not currently establish that it runs on a schedule or that a backup has been completed.

## 4. PostgreSQL restore procedure

A restore can overwrite current database contents. Obtain authorization and preserve a separate backup of the current database before proceeding.

1. Stop application services so they do not write to the database:

   ```bash
   docker compose stop backend frontend
   ```

2. Confirm the target database and selected backup file. Prefer restoring into a separate temporary database first when practical, so the dump can be inspected without replacing the active database.

3. For an approved restore to the existing `salesgenie` database, use the following command only after confirming the target:

   ```bash
   docker compose exec -T postgres pg_restore --clean --if-exists --no-owner -U salesgenie -d salesgenie < backups/salesgenie_YYYYMMDD_HHMMSS.dump
   ```

4. Start the application services:

   ```bash
   docker compose start backend frontend
   docker compose ps
   ```

5. Review backend logs and check the application health endpoint at `http://127.0.0.1:8000/health`. Confirm the expected data and application behavior with the responsible owner before declaring recovery complete.

A restore is not verified merely because the `pg_restore` command exits. Record the source backup, target database, operator, start/end time, command outcome, and the actual post-restore verification performed.

## 5. SQLite backup note

The deployment guide documents SQLite as the default local development database, while the Compose stack uses PostgreSQL. The actual SQLite file location depends on the configured `DATABASE_URL`; do not assume that it is always the repository-root `salesgenie.db`.

When SQLite is configured, use SQLite's online backup facility or a supported SQLite backup tool. If using the SQLite CLI, first identify the actual database file and use a destination outside the application data directory:

```bash
sqlite3 <actual-database-file> ".backup 'backups/salesgenie_YYYYMMDD_HHMMSS.db'"
```

Do not copy an actively changing SQLite database file as a substitute for a consistent backup.

## 6. Application and migration rollback considerations

Application rollback and database rollback are separate operations.

### 6.1 Application version

Before deployment, record the exact Git commit or release identifier being deployed and retain the previously approved version. If an application release must be reverted, redeploy the previously approved source/build artifact using the team's controlled deployment process. Do not use an unreviewed `git reset --hard` on a shared branch.

The current repository does not contain an automated application rollback workflow. The exact redeployment command depends on the target hosting environment and its release process.

### 6.2 Alembic migrations

The repository uses Alembic with migration scripts under `migrations/versions/`. The Dockerfile applies migrations with `alembic upgrade head` during API container startup.

Before considering a schema downgrade:

1. Identify the current revision and migration history.
2. Read the target migration's `downgrade()` implementation and assess possible data loss.
3. Take and verify a database backup.
4. Obtain approval from the database/application owner.
5. Apply only the explicitly approved target revision using the environment's Alembic command.
6. Review the resulting schema and application behavior.

Useful inspection commands:

```bash
alembic current
alembic history
```

Do not assume that reverting an application image automatically reverses database changes. A migration downgrade can remove or transform data, and some schema changes may not be safely reversible. Prefer a forward fix when a downgrade would risk data loss.

## 7. Operational recovery checklist

Before a release:

- [ ] Record the release commit or artifact identifier.
- [ ] Confirm the target environment and required configuration.
- [ ] Confirm a recent database backup exists and is stored separately.
- [ ] Review pending Alembic migrations and their downgrade behavior.
- [ ] Identify the previously approved application version.
- [ ] Confirm who is authorized to approve and perform recovery.

After a backup or recovery operation:

- [ ] Record the operator and timestamps.
- [ ] Record the exact backup/release identifier used.
- [ ] Capture command outcomes without exposing credentials.
- [ ] Check container status and application health.
- [ ] Verify the expected database and critical application data.
- [ ] Record unresolved issues and obtain owner acceptance.

## 8. Gaps requiring separate implementation or execution

The following items are not evidenced by the checked-in configuration inspected for this document:

- A GitHub Actions CI/CD workflow.
- Automated image publishing or deployment to a hosted environment.
- Scheduled PostgreSQL or SQLite backups.
- Off-host backup retention and rotation configuration.
- An executed restore drill with recorded outcome.
- An executed application rollback or migration rollback exercise.
- Production monitoring and release approval gates.

These are implementation or operational activities, not facts that can be established by writing this document. They should be marked complete only after the corresponding configuration is added or the procedure is executed and evidence is retained.

## 9. Related project documentation

- [Deployment Guide](../project-documentation/DEPLOYMENT_GUIDE.md)
- [Known Issues and Limitations](../project-documentation/KNOWN_ISSUES.md)
- [Architecture](../ARCHITECTURE.md)
- [Database Schema](../DATABASE_SCHEMA.md)
- [API Reference](../project-documentation/API_REFERENCE.md)

## 10. Reference

The guidance in this runbook follows the principle of keeping deployment inputs and recovery procedures explicit, preserving known-good release identifiers, and treating application rollback separately from database recovery. See [GitHub Well-Architected: Building resilient CI/CD with GitHub Actions](https://learn.github.com/well-architected/architecture/recommendations/designing-resilient-ci-cd).
