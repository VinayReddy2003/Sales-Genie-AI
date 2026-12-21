# BAC-04 — Backend Integration and Failure Handling Audit Report

**Task ID:** BAC-04  
**Task:** Integration Failure Handling — Salesforce Transport, HubSpot Transport, Retry, Timeout and Backoff  
**Owner:** BANKA VARUN  
**Date:** 18 December 2026  
**Audit Type:** Backend Implementation Audit and Regression Testing  
**Status:** Audit performed.


## 1. Executive Summary

This audit reviewed SalesGenie AI's Salesforce and HubSpot integrations, including outbound synchronization, inbound data handling, retry mechanisms, webhook processing, and failure recovery.

The code review identified several protective controls:

- Configurable request timeouts.
- Sanitized provider error responses.
- HubSpot token refresh and background retry handling.
- Webhook signature validation and timestamp checks.
- Admin authorization and explicit confirmation for live CRM operations.
- Database transaction isolation and duplicate-prevention mechanisms.

However, code inspection does not prove that every failure scenario works at runtime. Live provider failure simulation, timeout injection, and retry-exhaustion behavior were not independently established.

## 2. Audit Scope

The following areas were reviewed:

- Salesforce outbound and inbound synchronization.
- HubSpot REST client and synchronization service.
- Background synchronization worker.
- HubSpot webhook gateway and processing.
- Local HubSpot lead synchronization bridge.
- CRM router and configuration controls.

**Key files inspected:**

- `app/routers/crm.py`
- `app/services/crm_service.py`
- `app/services/salesforce_inbound.py`
- `app/integrations/hubspot/client.py`
- `app/integrations/hubspot/sync_service.py`
- `app/workers/sync_worker.py`
- `app/api/hubspot_routes.py`
- `hubspot_webhook_gateway.py`
- `app/workers/lead_hubspot_bridge.py`
- `app/config.py`
- `app/integrations/hubspot/webhooks.py`

## 3. Salesforce Failure Handling

The outbound Salesforce client uses a 12-second HTTP timeout and validates the configured Salesforce URL.

- Missing access tokens produce a 503 response.
- Network request errors are converted into sanitized 502 responses.
- Successful creation requires the expected HTTP status and a valid Salesforce record ID.
- Existing remote records are updated rather than recreated.
- Redirect following and environment proxy trust are disabled.

The inbound Salesforce process uses a 20-second timeout. It handles unsuccessful responses and invalid JSON with sanitized errors. Individual record processing uses nested database transactions to isolate failures.

**Limitation:** Automatic retries for transient Salesforce outbound failures, such as HTTP 429 and 5xx responses, were not identified.

## 4. HubSpot Failure Handling

The HubSpot REST client uses a 20-second timeout.

- HTTP 401 triggers one forced token-refresh retry.
- HTTP 404 during GET operations returns `None`.
- Provider errors retain status and retry information internally.
- Upsert operations verify the returned response and record ID.
- Provider details are not intended to be exposed directly to users.

The background worker implements exponential retry handling:

- Maximum attempts: 8.
- Backoff: `max(min(3600, 2^attempts * 5), retry_after)`.
- Permanent failures include validation errors and most non-retryable 4xx responses.
- Transient failures are eligible for retry.
- PostgreSQL advisory locking helps prevent concurrent processing conflicts.

The worker tracks synchronization status and records sanitized failure information.

## 5. Webhook and Synchronization Reliability

The HubSpot webhook gateway includes:

- HMAC-SHA256 signature validation.
- Five-minute timestamp tolerance.
- Maximum request body size of 2 MB.
- Maximum event batch size of 1,000.
- Portal and application ID filtering.
- Bounded background processing.
- Failed-job retry and reconciliation endpoints.

The local lead synchronization bridge also includes safeguards such as explicit live-sync opt-in, baseline validation, duplicate prevention, and protection against conflicting lead updates.

## 6. Security and Fail-Closed Controls

The reviewed implementation includes:

- `crm_live_sync_enabled` disabled by default.
- Empty admin key by default.
- Explicit `confirm_live=true` for live CRM operations.
- Admin authorization on protected CRM endpoints.
- Constant-time comparison for the CRM admin key.
- Webhook signature and timestamp validation.
- HubSpot integration configuration validation.
- Protection against automatic outbound synchronization during inbound imports.

These controls reduce the risk of accidental live writes and unauthorized synchronization.

## 7. Timeout and Retry Summary

| Component | Configuration |
|---|---|
| Salesforce outbound | 12 seconds |
| Salesforce inbound | 20 seconds |
| HubSpot REST client | 20 seconds |
| HubSpot processing deadline | 20 seconds |
| Webhook timestamp tolerance | 5 minutes |
| HubSpot token refresh | One retry after 401 |
| HubSpot worker | Maximum 8 attempts |
| Worker backoff | Exponential, capped at 1 hour, respecting Retry-After |

## 8. Findings and Recommendations

| ID | Finding | Recommendation |
|---|---|---|
| F01 | Salesforce outbound transient failures have no identified automatic retry. | Consider bounded retries for safe transient failures. |
| F02 | HubSpot worker supports retry and backoff. | Add runtime tests for retry exhaustion and recovery. |
| F03 | HubSpot client retries once after 401. | Test token refresh failure and recovery. |
| F04 | Provider errors are sanitized. | Continue preventing token and response-body leakage. |
| F05 | Webhook signature and timestamp checks are implemented. | Test invalid signatures and expired timestamps. |
| F06 | No circuit breaker was identified. | Consider one to prevent repeated calls to an unhealthy provider. |
| F07 | Some HubSpot diagnostics use stdout. | Prefer structured application logging. |
| F08 | Live provider behavior was not fully verified. | Perform controlled sandbox integration tests. |

## 9. Regression Test Evidence

The following test results were reported during the audit:

| Test file | Reported result |
|---|---:|
| `test_crm_session_state.py` | 15 passed |
| `test_sync.py` | 17 passed |
| `test_intelligence_scoring.py` | 17 passed |
| `test_crm_bidirectional.py` | 17 passed |
| `test_frontend_auth_navigation.py` | 6 passed |
| `test_lead_isolation.py` | Included; individual count not supplied |
| `test_google_status.py` | Included; individual count not supplied |

**Reported aggregate:** 68 passed.

The explicitly listed counts total 55. The remaining 13 tests were not individually broken down in the supplied evidence. Therefore, the aggregate is recorded as reported and is not independently reconciled in this report.

## 10. Audit Limitations

This audit primarily evaluates implementation and available regression-test evidence.

The following were not established as independently verified runtime results:

- Actual Salesforce and HubSpot provider outage simulations.
- Injected network timeout behavior.
- Complete retry-exhaustion and recovery scenarios.
- Production live-sync behavior.
- Circuit-breaker behavior, as no circuit breaker was identified.

## 11. Overall Assessment

The reviewed SalesGenie AI integration code contains meaningful failure-handling and security controls, particularly in HubSpot retry processing, webhook validation, Salesforce response handling, and live-sync authorization.

The main improvement areas are Salesforce transient-failure retries, structured diagnostics, circuit-breaker protection, and broader runtime integration testing.

**Final status:** Local code audit completed. Further controlled integration testing is recommended before treating all provider failure scenarios as production-verified.

---

**Audit:** BAC-04 — Backend Integration and Failure Handling  
**Owner:** BANKA VARUN  
**Date:** 18 December 2026
