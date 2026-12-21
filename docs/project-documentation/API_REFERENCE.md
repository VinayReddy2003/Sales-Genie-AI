# SalesGenie AI — API Reference

**Document version:** 1.0  
**Source documents consolidated:** API_DOCUMENTATION.md and API_CONTRACTS.md (v1.1)  
**Base URL:** `http://127.0.0.1:8000`  
**Interactive documentation:** `/docs`  
**OpenAPI schema:** `/openapi.json`

This is the consolidated reference for the backend API. It combines endpoint listings, request parameters, payload examples, response fields, validation notes and integration limitations from both previous API documents. For the exact schemas exposed by a running checkout, use its generated OpenAPI document.

## 1. Conventions and common responses

- Most endpoints use JSON request and response bodies.
- `POST /api/leads/import` accepts `multipart/form-data` with a CSV file.
- IDs are positive integer database keys; timestamps use ISO 8601.
- FastAPI/Pydantic validation failures commonly return HTTP 422 with a `detail` array.
- Protected endpoints require authentication; role and lead-ownership rules also apply.
- Exact success and error codes vary by operation. The endpoint tables below summarize documented behavior; verify the live OpenAPI schema before relying on a particular response code.

| HTTP status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful operation with no response body |
| 400 | Invalid CSV/file format or request, where applicable |
| 401 | Missing or invalid authentication |
| 403 | Authenticated caller lacks permission |
| 404 | Resource not found |
| 409 | Duplicate or conflicting resource, where applicable |
| 413 | Upload exceeds configured size limit |
| 422 | Request validation failed |
| 503 | Required service or integration is unavailable |

Typical validation-error shape:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "company_name"],
      "msg": "Value error, company_name cannot be blank",
      "input": " "
    }
  ]
}
```

FastAPI/Pydantic may include additional fields depending on installed versions.

## 2. System endpoints and interactive docs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Application health information |

After starting the backend:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health: `http://127.0.0.1:8000/health`

Do not rely on the old hard-coded route count (50) or health-response module count (5); both can become stale as modules/configuration change.

## 3. Authentication and access management

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Authenticate and obtain a token |
| POST | `/api/auth/login/browser` | Browser-oriented login using session cookie |
| GET | `/api/auth/me` | Return the current authenticated user |
| POST | `/api/auth/logout` | End the current session |

Supported methods include a Bearer token and the HTTP-only `salesgenie_session` cookie.

Documented JWT settings:

| Setting | Value |
|---|---|
| Algorithm | HS256 |
| Expiry | 3600 seconds |
| Issuer | `salesgenie-local` |
| Audience | `salesgenie-api` |
| Secret environment variable | `SALESGENIE_JWT_SECRET` |
| Minimum secret length | 32 characters |

The server validates the token, session and active user. Keep signing secrets private and out of source control.

### Roles

| Role | Access |
|---|---|
| `sales` | Sales operations within the user's lead-ownership scope |
| `admin` | Administrative operations and restricted CRM/access-management actions |

### Access management (admin)

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/access/requests` | List access requests |
| POST | `/api/access/requests/{request_id}/approve` | Approve an access request |
| POST | `/api/access/requests/{request_id}/reject` | Reject an access request |
| POST | `/api/access/requests/{request_id}/revoke` | Revoke access |

### Google authentication

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/auth/google/start` | Start Google OAuth |
| GET | `/api/auth/google/callback` | Handle OAuth callback |
| POST | `/api/auth/google/exchange` | Exchange an authentication handoff |
| POST | `/api/auth/google/exchange/browser` | Browser-oriented exchange |
| POST | `/api/auth/google/status` | Check authentication status |
| POST | `/api/auth/google/status/browser` | Browser-oriented status check |

The documented flow uses state, nonce, PKCE and email verification; account access may require administrator approval. OAuth credentials must be configured. Missing configuration can result in HTTP 503.

## 4. Lead management

### Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/leads` | List and filter leads |
| POST | `/api/leads` | Create a lead |
| GET | `/api/leads/export` | Export permitted leads as CSV |
| POST | `/api/leads/import` | Import leads from CSV |
| GET | `/api/leads/{lead_id}` | Retrieve a lead |
| PATCH | `/api/leads/{lead_id}` | Partially update a lead |
| DELETE | `/api/leads/{lead_id}` | Delete a lead (admin restriction is documented) |

### List query parameters

| Parameter | Description | Documented default/constraint |
|---|---|---|
| `search` | Search term | Optional |
| `lead_status` | Filter by lead status | Optional |
| `industry` | Filter by industry | Optional |
| `page` | Page number | 1; minimum 1 |
| `page_size` | Page size | 20; range 1–100 |
| `active_only` | Return active leads only | false |

The paginated response is `{total, page, page_size, items}`; items contain lead records. The contracts document describes newest-first ordering, with ID as a tie-breaker.

### Create and update fields

The create request requires `company_name`. Documented optional fields include:

- `industry`
- `contact_name`
- `contact_email` **or** `email` (see discrepancy note below)
- `phone`
- `lead_status`
- `company_size`
- `engagement_score`
- `estimated_deal_value_inr`
- `notes`
- `source`
- `is_active`

Documented statuses: `New`, `Contacted`, `Qualified`, `Converted`.

The contracts document specifies `company_name` as required (1–200 characters), `lead_status` defaulting to `New`, `engagement_score` defaulting to 0 and `is_active` defaulting to true. It describes email as nullable but validated when supplied. The exact current field name and constraints must be checked in Swagger because the two source files disagree on the email property name.

A `LeadRead` response adds `lead_id`, `created_at` and `updated_at`. `LeadUpdate` accepts a partial set of editable fields; the contracts document says required fields cannot be set to null.

Illustrative request from the contracts document (the `email` field is subject to the discrepancy above):

```json
{
  "company_name": "Northstar Retail",
  "industry": "Retail",
  "contact_name": "Asha Menon",
  "email": "asha@northstar.example",
  "phone": "+91 9000000011",
  "lead_status": "Qualified",
  "company_size": "51-200",
  "engagement_score": 82,
  "notes": "Interested in exploring a discovery call",
  "source": "Webinar",
  "is_active": true
}
```

### CSV import

`POST /api/leads/import` accepts a multipart CSV file and a `duplicate_policy` query parameter.

Supported policies:

- `reject` — reject duplicate rows.
- `skip` — skip duplicate rows.
- `update_existing` — update a matching record using non-empty supplied CSV fields.

The import report documents `inserted`, `rejected`, `duplicate`, `updated`, `skipped` and `issues`. Issue details can include row number, reason code and explanation. The `duplicate` count can overlap with final disposition counts. Documented issue codes include `INVALID_DATA`, `DUPLICATE_LEAD` and `UNIQUE_CONFLICT`.

Example report:

```json
{
  "inserted": 2,
  "rejected": 1,
  "duplicate": 1,
  "updated": 0,
  "skipped": 0,
  "issues": [
    {
      "row": 3,
      "reason_code": "DUPLICATE_LEAD",
      "explanation": "Matching email or company/contact already exists"
    }
  ]
}
```

The contracts document describes HTTP 400 for invalid file/header formats, 413 for excessive file size and 422 for invalid policy/request data. The checked example environment file sets `MAX_CSV_BYTES=5000000` (5,000,000 bytes).

### CSV export

`GET /api/leads/export` accepts documented lead filters and returns a CSV attachment. The export uses a UTF-8 BOM, protects against spreadsheet formula injection and excludes `owner_id`. Sales users export their own leads; administrators can export across owners.

## 5. Lead intelligence

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/intelligence/{lead_id}/analyze` | Generate and save lead intelligence |
| GET | `/api/intelligence/{lead_id}` | Retrieve the latest saved analysis |

Documented response fields:

- `insight_id`, `lead_id`
- `company_summary`, `industry_context`
- `potential_needs[]`, `potential_opportunities[]`
- `observations[]`, `information_gaps[]`
- `qualification_score` (0–100)
- `qualification_band` (Very Low, Low, Medium, High, Very High)
- `contributing_factors[]`, `methodology`, `created_at`

A factor can contain `name`, `points`, `max_points` and `explanation`. The source documentation says this analysis is based on stored lead fields and general templates, not independently verified company research.

## 6. Outreach drafts

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/outreach/generate` | Generate an outreach draft |
| GET | `/api/outreach/leads/{lead_id}/drafts` | List drafts for a lead |

Generation request fields:

- `lead_id` (required)
- `tone`: Professional, Friendly, Concise or Persuasive
- `communication_goal`: Discovery call, Introduction, Follow-up, Meeting request or Re-engagement
- `email_length`: Short, Medium or Long

Example:

```json
{
  "lead_id": 1,
  "tone": "Professional",
  "communication_goal": "Discovery call",
  "email_length": "Medium"
}
```

The response can include `campaign_id`, `lead_id`, `email_subject`, `email_content`, `tone`, `communication_goal`, `email_length`, `provider`, `is_mock`, `campaign_status` and `created_at`. The documented campaign status is `DRAFT`; the list endpoint documents `limit=20` with a maximum of 100.

**There is no email-send endpoint.** Generating a draft does not send an email. A local template fallback may return `is_mock=true`.

## 7. Lead scoring

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/scoring/model/status` | Retrieve model status |
| POST | `/api/scoring/{lead_id}/score` | Calculate and save a lead score |
| GET | `/api/scoring/{lead_id}` | Retrieve the latest saved score |

A scoring response can contain:

- `score_id`, `lead_id`
- `score` (0–100)
- `priority_band` (Low, Medium, High, Critical)
- `factors[]`
- `conversion_probability` (0–1, when available)
- `prediction_mode` (`demo_ml`, `heuristic_not_ml`, `observed_converted`)
- `model_version`
- `recommended_action`, `recommendation_reason`
- `recommendation_priority`, `supporting_factors[]`
- `suggested_outreach_goal`, `created_at`

Model status can include `available`, `mode`, `model_version`, `metrics` and `notice`. Metrics may include accuracy, precision, recall, F1, ROC-AUC, row counts, split seed and provenance.

The separate methodology/test documentation reports 600 synthetic examples (450 training, 150 held-out) and held-out metrics: accuracy 0.6467, precision 0.4722, recall 0.3333, F1 0.3908 and ROC-AUC 0.6813. These results are not evidence of real-world conversion accuracy. The 0–100 priority score is distinct from ML conversion probability. A heuristic mode may be used when a trained model artifact is unavailable.

## 8. CRM integrations

### General CRM endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/crm/mappings/{provider}` | Retrieve provider field mappings |
| GET | `/api/crm/preview/{provider}/{lead_id}` | Preview a lead payload |
| POST | `/api/crm/sync/{provider}/{lead_id}` | Synchronize a lead |
| POST | `/api/crm/salesforce/pull` | Pull Salesforce records |
| GET | `/api/crm/logs/{lead_id}` | Retrieve synchronization logs |

Documented providers are `salesforce` and `hubspot`. Sync operations default to dry-run mode; live synchronization requires explicit confirmation, valid provider configuration and authorization. Salesforce pull documents `confirm_live=false` and a `limit` default of 200, range 1–1000. Sensitive operations/logs are administrator-restricted. Keep `X-CRM-Admin-Key` private.

### Conversation intelligence and interactions

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/conversations/summarize` | Summarize a conversation transcript |
| GET | `/api/interactions` | List saved interactions |
| GET | `/api/interactions/{interaction_id}` | Retrieve an interaction |

The documented transcript length is 10–50,000 characters. The request can include lead and meeting metadata and a save flag. The contracts document says saving defaults to false. Summary data may include summary text, key points, customer concerns, action items, next steps, processing engine and saved status.

### CRM activities

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/crm/activities/{lead_id}` | Create an activity for a lead |
| GET | `/api/crm/activities/{lead_id}` | List activities for a lead |
| POST | `/api/crm/activities/{activity_id}/sync/{provider}` | Synchronize an activity |

Documented activity types: `call`, `meeting`, `task`, `note`. Subject is required; description and due date are optional. Synchronization defaults to dry-run; live synchronization requires explicit confirmation and provider configuration.

### CRM deal stages

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/crm/deal-stages` | Retrieve deal-stage information |
| POST | `/api/crm/deal-stages/{lead_id}/sync/{provider}` | Synchronize deal-stage information |

Deal-stage synchronization defaults to dry-run. Live synchronization requires explicit confirmation and authorization.

### HubSpot integration endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/hubspot/connect` | Initiate/configure a HubSpot connection |
| GET | `/api/hubspot/oauth/callback` | Handle HubSpot OAuth callback |
| POST | `/api/hubspot/webhooks` | Receive HubSpot webhook events |
| PUT | `/api/hubspot/records/{kind}/{local_id}` | Update a HubSpot record |
| GET | `/api/hubspot/records/{kind}` | List integration records |
| GET | `/api/hubspot/status` | Retrieve integration status |
| GET | `/api/hubspot/jobs` | List synchronization jobs |
| POST | `/api/hubspot/jobs/{job_id}/retry` | Retry a synchronization job |
| POST | `/api/hubspot/reconcile` | Request reconciliation |

**Local environment limitation:** The source documentation states that local authentication mode disables the HubSpot router through `local_hubspot_disabled`. In this mode, these registered routes, including the webhook endpoint, return HTTP 503. Route registration does not prove live integration availability. HubSpot administrative endpoints also document the `X-CRM-Admin-Key` header.

## 9. Analytics

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/analytics/summary` | Retrieve lead/pipeline summary metrics |
| GET | `/api/analytics/response-time` | Retrieve response-time analytics |
| GET | `/api/analytics/lead-details` | Retrieve analytics for selected leads |

Documented query parameters:

- Summary: `active_only`, default false.
- Lead details: `lead_ids`, required list of 1–100 IDs.

Analytics endpoints require authentication and apply the caller's lead-access scope.

## 10. Security and operational guidance

- Never commit JWT secrets, CRM admin keys, OAuth secrets, provider tokens or database credentials.
- Do not share bearer tokens or session cookies.
- Use HTTPS outside local development.
- Use administrator privileges only for authorized operations.
- Keep CRM synchronization in dry-run mode until live execution is explicitly approved.
- Review generated intelligence, outreach and summaries before external use.
- Do not expose customer transcripts or CRM data in public logs.
- Some response payloads are dynamic/provider-specific and may be less completely represented in OpenAPI.
- CSV export returns a downloadable file; its OpenAPI schema may not fully describe the file content.

## 11. Source discrepancies and authoritative reference

The merged source documents contained these differences, which are intentionally disclosed rather than silently guessed:

1. **Lead email field:** API_DOCUMENTATION.md lists `contact_email`; API_CONTRACTS.md uses `email` in its create example. Check the live request schema for the actual field name.
2. **Health response:** API_CONTRACTS.md hard-coded `active_modules: 5`; this is runtime-dependent and is not treated as a fixed contract.
3. **Route count:** API_DOCUMENTATION.md claimed 50 registered paths. This count can become stale and is omitted.
4. **Status codes:** API_CONTRACTS.md describes 400, 409 and 413 for particular validation/import cases. Confirm exact current responses against the running operation.

For exact request fields, enums, response schemas and operation details for the running checkout, use Swagger UI at `/docs` or the OpenAPI schema at `/openapi.json`.
