# Project Closure Summary and Lessons Learned

**Project:** SalesGenie AI — AI-Powered Intelligent Sales Forecasting Platform Using Predictive Analytics  
**Deliverable:** #7 — Signed closure document and lessons learned  
**Owner:** Project Lead  
**Prepared:** 18 December 2026  
**Document status:** Closure summary and lessons learned prepared; formal signature/approval is not evidenced.

> **Approval and closure boundary:** No signed approval, mentor acceptance, evaluator acceptance, or formal project-closure authorization was present in the reviewed repository evidence or supplied project records. This document intentionally contains no invented names, signatures, dates of approval, or acceptance statements. It must not be represented as a signed closure certificate until the authorized approver provides genuine approval.

## 1. Project overview

SalesGenie AI is a sales management and decision-support application built with FastAPI, Streamlit, SQLAlchemy, Alembic, SQLite/PostgreSQL support, and scikit-learn. The documented scope includes:

- Lead creation, maintenance, search, filtering, CSV import and export.
- Lead intelligence and qualification observations.
- Explainable lead-priority scoring and a synthetic-data demonstration conversion model.
- AI-assisted outreach draft generation with a local template fallback.
- CRM integration components for Salesforce and HubSpot.
- Conversation summaries and CRM activity records.
- Sales analytics.
- JWT authentication, session handling, role-based access control and lead-ownership restrictions.
- API, user, deployment, known-issues and operational documentation.

The project is documented as a local development/demo application. The available evidence does not establish a completed production cloud deployment.

## 2. Deliverable completion review

The project deliverables tracker supplied for this review lists the following items:

| # | Deliverable | Owner | Tracker status | Evidence / closure note |
|---:|---|---|---|---|
| 1 | Final regression report (on staging) | QA | In Progress | A final staging regression result is not evidenced as complete in the reviewed deliverables. |
| 2 | UAT round 2 report with exact score and raw data | Project Lead + QA | Done | Report committed at `docs/final-deliverables/02_UAT_ROUND_2_REPORT.md`. |
| 3 | Latency report with p95 and fallback times | Backend + AI/ML | Done | Report committed at `docs/final-deliverables/03_LATENCY_REPORT.md`; external-provider failover timing remains unmeasured. |
| 4 | RBAC matrix and security test results | Backend + QA | Done | Report committed at `docs/final-deliverables/04_RBAC_AND_SECURITY.md`; residual security and production-validation caveats remain documented. |
| 5 | CI/CD pipeline and backup/rollback evidence | DevOps | Done | Report committed at `docs/final-deliverables/05_CICD_BACKUP_AND_ROLLBACK.md`; repository-defined CI/CD, scheduled backups and executed recovery drills were not evidenced. |
| 6 | Complete documentation (README, API, user guide, deployment guide, known issues) | Full Team | Done | Inventory and review committed at `docs/final-deliverables/06_COMPLETE_DOCUMENTATION.md`. |
| 7 | Signed closure document and lessons learned | Project Lead | Done (tracker) | This closure summary and lessons-learned record is prepared. A genuine signature/approval record was not supplied or found; signed acceptance is therefore not verified. |

The tracker status is reproduced as provided. It is not treated as proof that each operational activity or approval was independently executed.

## 3. Evidence-backed outcomes

### 3.1 UAT Round 2

The recorded UAT evidence reports:

- Six feedback categories scored 5/5 each: 30/30 (100%).
- One QA tester used two new sales-role test accounts.
- Authentication and authorization checks: 18 passed, 0 failed.
- Two lead workflow snapshots were recorded.
- Application health returned `status: ok`.
- CRM lead selection was identified as an improvement area.
- Detailed views displayed the first 100 of 103 leads, with database-wide analytics shown separately.
- Independent participant acceptance remained pending.

The 100% feedback score is a single tester's recorded score, not a multi-participant satisfaction average or signed acceptance.

### 3.2 Performance

The latency report preserves separate workloads and environments rather than combining incomparable results:

- BAC-02 PostgreSQL workload: p95 at 50 concurrent users improved from 2,600 ms to 1,500 ms after the reported indexing changes.
- BAC-02 20-user, 300-second soak: 11,932 requests, p95 520 ms and zero recorded failures.
- QA-02 SQLite workload: aggregate p95 11 ms and p99 24 ms at 50 virtual users, with zero request failures across the recorded 10-, 25- and 50-user runs.
- Mock outreach at 50 users: p95 10 ms and p99 22 ms.
- Real external-LLM failure-to-local-fallback time was not measured.

These are historical, separately scoped test results; they do not establish production service-level performance.

### 3.3 Security

The security report records:

- BAC-03 targeted IDOR/lead-isolation suite: 15 passed.
- BAC-03 audited local working-tree regression: 283 passed.
- QA-03 manual security checklist: 9/9 passed.
- QA-03 Google authentication tests: 28 passed.
- A separate historical QA-03 regression result: 273 passed.

The 283-test and 273-test results are separate runs and are not added together. The BAC-03 report also records that the corresponding security changes had not yet been published to `origin/main` at the time of that audit. No independent external penetration test or production security assessment is claimed.

### 3.4 Deployment, backup and rollback

The repository contains a Dockerfile, Docker Compose configuration, PostgreSQL persistent-volume configuration and Alembic migrations. The operational report documents manual backup, restore and rollback procedures.

The reviewed evidence does not establish:

- A repository-defined GitHub Actions CI/CD workflow.
- Automated image publishing or hosted deployment.
- Scheduled database backups or off-host retention automation.
- An executed restore drill.
- An executed application or database rollback exercise.
- A completed production deployment.

A persistent Docker volume is not a backup. Documented procedures are not evidence that an operation was executed successfully.

### 3.5 Documentation

The required documentation set is present and cross-linked:

- Root `README.md`.
- `docs/project-documentation/API_REFERENCE.md`.
- `docs/project-documentation/USER_GUIDE.md`.
- `docs/project-documentation/DEPLOYMENT_GUIDE.md`.
- `docs/project-documentation/KNOWN_ISSUES.md`.
- Documentation landing page at `docs/project-documentation/README.md`.

The API reference consolidates endpoint documentation and contract material into one reference. Runtime OpenAPI remains the source to verify exact schemas.

## 4. Outstanding items and limitations

The following points should remain visible in any handover or presentation:

1. **Final staging regression:** Deliverable #1 remains In Progress in the supplied tracker. A final staging regression report must be completed before claiming all project verification is closed.
2. **Independent UAT acceptance:** The recorded UAT score came from one QA tester; independent participant acceptance was pending in the source evidence.
3. **CRM usability:** The UAT feedback requested improved CRM lead selection. The reviewed evidence does not establish that the issue was fixed and retested.
4. **Detailed-view record limit:** The UAT evidence records a first-100-of-103 detailed-view limit. Resolution is not evidenced.
5. **AI model validity:** The demonstration model was trained on 600 synthetic examples. The recorded held-out accuracy was 64.67%, below the stated 85% benchmark. It is not validated against real sales outcomes.
6. **External AI failover:** Real external-provider failure and fallback transition latency was not measured.
7. **CRM provider operation:** Live Salesforce/HubSpot behavior depends on configuration and authorization. The documented local HubSpot mode can return HTTP 503; live production OAuth/webhook behavior was not validated.
8. **Production operations:** Automated CI/CD, scheduled backups, restore drills, rollback drills, production monitoring and production deployment are not evidenced by the reviewed repository artifacts.
9. **Security follow-up:** The security report identifies a stale architecture security statement, a CORS PUT-method observation if HubSpot is enabled, and the need to explicitly confirm login throttling controls.
10. **Formal approval:** No signed closure, mentor/evaluator acceptance, or project-lead approval record was provided.

These are evidence boundaries and follow-up items, not claims that every listed limitation is a defect in the application.

## 5. Lessons learned

The following lessons are derived from the recorded implementation, testing and documentation work.

### 5.1 Keep evidence tied to the exact environment and build

Performance results from PostgreSQL and SQLite were kept separate because their workloads and environments differed. Future reports should capture the tested commit, environment, database, dataset, concurrency and test date with every result.

### 5.2 Distinguish a test score from representative user acceptance

A perfect score from one tester is not equivalent to acceptance by a representative group. UAT plans should define participant count, roles, acceptance criteria, test environment and approval evidence before testing begins.

### 5.3 Test ownership boundaries, not only successful user flows

The security work showed the importance of testing cross-user access by changing resource IDs, forging ownership values and attempting access through related resources such as interactions and activities. Authorization should be enforced server-side for every resource path.

### 5.4 Treat performance, reliability and failover as different measurements

Low mock-endpoint latency does not measure an external AI provider's timeout or fallback transition. Future performance plans should separately measure provider response time, timeout detection, fallback activation, end-to-end response time and failure rate.

### 5.5 Make model limitations explicit

Synthetic training data is useful for demonstrating a workflow, but it cannot establish real-world predictive validity. Reports should retain the dataset source, train/test split, metrics and benchmark outcome, and should avoid presenting a demonstration probability as a dependable business forecast.

### 5.6 A dry run is not a successful external integration

CRM preview and dry-run operations help validate mappings and payloads safely. They do not prove that a remote CRM accepted a write. Integration acceptance should include authorized sandbox or test-tenant operations and captured provider responses.

### 5.7 Persistence is not disaster recovery

A persistent database volume protects against container replacement, not volume loss or host failure. Backup work should include automated scheduling, off-host retention, integrity checks and periodic restore drills with recorded recovery outcomes.

### 5.8 Documentation must describe actual behavior

The API, architecture, deployment and security documentation can drift as the code evolves. Generated OpenAPI, implementation behavior and test results should be reconciled during each release. Conflicting source examples should be flagged instead of silently treated as authoritative.

### 5.9 Separate application rollback from database rollback

Reverting application code does not reverse schema migrations. Release procedures should record the deployed revision, inspect migration downgrade behavior, retain verified backups and prefer forward fixes where a downgrade could destroy data.

### 5.10 Keep closure claims proportional to evidence

A deliverable tracker marked Done, a prepared procedure, a passing historical test and a signed acceptance are four different things. Project reporting should state exactly which occurred and preserve open items until their evidence is available.

## 6. Handover recommendations

Before the project is described as fully verified and formally closed:

- Complete and retain the final staging regression report (Deliverable #1).
- Obtain genuine independent UAT acceptance if required by the project assessment criteria.
- Record disposition and retest evidence for the CRM lead-selection and detailed-view observations.
- Confirm the deployed branch contains the security changes referenced by the BAC-03 audit.
- Reconcile the stale architecture security statement and confirm login throttling controls.
- If production operation is in scope, implement and execute CI/CD, scheduled off-host backups, restore drills, rollback exercises and production monitoring.
- Obtain the authorized project closure approval through the institution/team's actual sign-off process.

## 7. Closure declaration

This document records the project scope, the deliverables tracker, available verification evidence, known limitations and lessons learned as of 18 December 2026.

It is a **closure summary prepared for review and handover**, not a signed certificate of acceptance. Since the final staging regression remains In Progress in the supplied tracker and no genuine approval record was available, this document does not declare that all verification and formal acceptance obligations have been completed.

**Formal closure approval:** Not recorded in the reviewed evidence.  
**Approver identity / signature:** Not provided; intentionally not fabricated.  
**Approval date:** Not recorded.

---

**Deliverable:** #7 — Signed closure document and lessons learned  
**Owner:** Project Lead  
**Record status:** Prepared; formal sign-off pending evidence.
