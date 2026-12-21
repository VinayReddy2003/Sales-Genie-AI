# SalesGenie AI — Known Issues and Limitations

This document records limitations supported by the repository documentation and available verification evidence. It distinguishes observed limitations from work that has not been verified.

## 1. API source-document discrepancies

- The former API_DOCUMENTATION.md lists `contact_email`; the former API_CONTRACTS.md uses `email` in its create example. The consolidated API reference flags this conflict. Check the running OpenAPI schema before sending a create request.
- An old contract example hard-coded `active_modules: 5` in the health response, and the old API guide claimed 50 registered paths. Neither value should be treated as a fixed contract.
- Some dynamic or provider-specific response payloads may be less fully described in OpenAPI.

## 2. HubSpot in local authentication mode

The API documentation records that the HubSpot router is disabled by the `local_hubspot_disabled` dependency in the current local authentication configuration and returns HTTP 503, including for the webhook route. Route registration alone does not establish that live OAuth, webhook or synchronization operations are available.

## 3. CRM live synchronization

Salesforce and HubSpot live operations depend on valid provider credentials, permissions and explicit live confirmation. Use mappings, previews and dry-run operations first. A successful dry-run does not prove that a remote CRM record was created or updated.

## 4. Machine-learning demonstration limitations

The documented model uses 600 synthetic examples, split into 450 training rows and 150 held-out rows. Recorded held-out metrics:

| Metric | Result |
|---|---:|
| Accuracy | 64.67% |
| Precision | 47.22% |
| Recall | 33.33% |
| F1 | 39.08% |
| ROC-AUC | 0.6813 |

The stated 85% accuracy benchmark was not met. These results use synthetic labels and do not demonstrate real-world sales-conversion accuracy. The 0–100 priority score is separate from ML conversion probability. A heuristic mode may be used if the trained model artifact is unavailable.

## 5. Outreach is draft-only

The outreach API generates and stores drafts; it does not send emails. Review generated content before external use. A local template fallback may be used when an external AI provider is unavailable or not configured.

## 6. Generated intelligence and summaries require review

Lead intelligence is based on stored lead fields and general templates, not independently verified company research. Conversation summaries and outreach content can contain errors. Review them before using them as customer records or sending them externally. Do not submit confidential customer information to an unapproved processing environment.

## 7. Historical test evidence is not a current regression run

The test-results document records 53 passing tests on 2026-10-28 (UTC). That is a dated result for the scope described in that report, not proof that the current integrated repository has passed a fresh full regression run.

The same report says FastAPI startup, health, Swagger, OpenAPI, lead creation and clean Alembic migration checks were verified. It also explicitly says full Streamlit visual/runtime verification, live LLM calls and Docker Compose/live PostgreSQL execution were not performed in that build environment.

## 8. Production readiness evidence gaps

The available documentation does not establish a completed production cloud deployment, production backup/restore validation, rollback exercise or disaster-recovery verification. These must be executed and documented separately before making production-readiness claims.

## 9. UAT and final regression claims

Do not claim a final UAT satisfaction score or final integrated regression result unless actual participant records and test output are available. An estimated test-case count is not evidence that those cases were executed or passed.

## 10. Authentication configuration

The API documentation specifies `SALESGENIE_JWT_SECRET` with a minimum length of 32 characters. This variable is not included in the checked-in `.env.example`. Configure it securely through the application's supported environment mechanism; never commit real secrets.
