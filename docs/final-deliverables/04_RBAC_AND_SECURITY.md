# RBAC Matrix and Security Test Results

**Deliverable:** RBAC matrix and security test results  
**Owners:** Backend + QA  
**Prepared:** 18 December 2026  
**Evidence sources:** BAC-03 security audit and QA-03 manual security validation  
**Status:** Done — RBAC matrix and security test evidence consolidated. Production penetration testing is outside scope.

## 1. Executive summary

The BAC-03 audit reviewed the seven business-router groups (leads, intelligence, outreach, scoring, CRM, Module 5 and analytics), authentication/access-management protections, Google authentication flows and the local HubSpot integration guard.

Recorded results:
- **15/15** targeted lead-isolation and IDOR tests passed.
- **283** application regression tests passed in the BAC-03 audited local working tree.
- **9/9** manual security checklist cases passed in QA-03.
- QA-03 also recorded **28 Google authentication tests passed** and a historical full regression result of **273 passed** on its stated application baseline. This is a separate run and is not added to the BAC-03 count.
- No live CRM synchronization was performed. HubSpot live OAuth/webhook behavior in an enabled production deployment was not validated.

## 2. Roles and authorization model

| Role | Scope | Allowed capabilities | Restricted capabilities |
|---|---|---|---|
| Sales user | Records owned by the authenticated user | Create leads; view/update own leads; import records with server-assigned ownership; run intelligence, outreach and scoring for own leads; view own analytics and lead-linked interactions/activities; access authenticated mapping/status endpoints | Cannot read or modify another user's lead-linked resources; cannot delete leads; cannot perform admin-only CRM synchronization/log/access-management operations |
| Admin | Cross-owner administrative scope | Access all sales users' leads and associated records; perform lead deletion; access protected CRM synchronization and access-management functions subject to configuration, admin-key and live-write confirmation controls | Live integrations remain subject to configuration, secrets, provider-side controls and explicit live-write safeguards |
| Unauthenticated visitor | Public surface only | Health and API documentation endpoints | All protected business, user, CRM and access-management operations |

## 3. Endpoint-by-role matrix

| Endpoint group / operation | Sales user | Admin | Enforcement described by audit |
|---|---|---|---|
| Leads list / detail | Own leads | All leads | Owner scope |
| Lead create | Allowed; server assigns own identity | Allowed | Authenticated user |
| Lead import | Own records only | All records | Server-side owner assignment and duplicate protection |
| Lead update | Own leads | All leads | Owner scope |
| Lead delete | Denied (403) | Allowed | Admin only |
| Intelligence analysis / retrieval | Own leads | All leads | Owner scope |
| Outreach generation / drafts | Own leads | All leads | Owner scope |
| Scoring generation / retrieval | Own leads | All leads | Owner scope |
| Scoring model status | Authenticated | Authenticated | Router-level authentication |
| Analytics summary | Owner-scoped data | All data | Owner filtering |
| Analytics lead details | Own lead IDs | All lead IDs | Owner filtering |
| Analytics response-time endpoint | Authenticated | Authenticated | Router-level authentication |
| CRM mappings | Authenticated | Authenticated | Router-level authentication |
| CRM preview | Own leads | All leads | Owner scope |
| CRM synchronization | Denied (403) | Allowed subject to configuration and key | Admin-only |
| Salesforce pull | Denied (403) | Allowed subject to configuration and key | Admin-only |
| CRM logs | Denied (403) | Allowed with admin key | Admin-only |
| Conversation summarization | Own leads | All leads | Owner scope |
| Interaction list / retrieval | Own interactions | All interactions | Associated-lead ownership |
| CRM activity create / list | Own leads | All leads | Owner scope |
| CRM activity synchronization | Denied (403) | Allowed subject to configuration and key | Admin-only |
| Deal-stage mappings | Authenticated | Authenticated | Router-level authentication |
| Deal-stage synchronization | Denied (403) | Allowed subject to configuration and key | Admin-only |
| Access management | Denied (403) | Allowed | Admin-only |
| Authentication endpoints | Flow-dependent | Flow-dependent | Credential and session validation |
| Google OAuth endpoints | Flow-dependent | Flow-dependent | OAuth state, nonce and flow validation |
| HubSpot integration routes | Blocked in local demo mode | Blocked in local demo mode | Fail-closed local-mode guard |
| Health and API documentation | Public | Public | No authentication required |

## 4. IDOR and ownership-isolation coverage

The BAC-03 test setup uses two independent sales users and one administrator:
- Sales A owns Alpha Co.
- Sales B owns Beta Co.
- Admin can access both users' records.

The audit records verification of these attack/authorization cases:

1. Sales B cannot retrieve Sales A's lead by substituting a lead ID.
2. Sales B cannot update or delete Sales A's lead.
3. Sales B cannot score, analyze or generate outreach for Sales A's lead.
4. Sales B cannot retrieve Sales A's CRM preview, interactions or activities.
5. Sales B cannot create conversations or activities against Sales A's lead.
6. Sales B cannot retrieve an interaction using another user's interaction ID.
7. CSV import cannot take over another user's existing lead.
8. Forged owner IDs cannot transfer lead ownership.
9. Admin can access records belonging to both sales users.
10. Sales users cannot invoke protected CRM synchronization operations.

**Targeted automated result:** 15 passed. The 15-test count is the focused isolation suite, not the count of scenarios listed above.

## 5. Manual security test results (QA-03)

| Test ID | Scenario | Result |
|---|---|---|
| SEC-M01 | Unauthenticated access | PASS |
| SEC-M02 | Invalid login credentials | PASS |
| SEC-M03 | Administrator login | PASS |
| SEC-M04-A | Local session persistence | FIXED AND PASS |
| SEC-M04-B | Google session persistence | FIXED AND PASS |
| SEC-M05 | Logout security | PASS |
| SEC-M06 | Sales user login | PASS |
| SEC-M07 | Role-based UI restrictions | PASS |
| SEC-M08 | Backend CRM authorization | PASS |

**Manual checklist:** 9 total, 9 passed, 0 pending.

Additional QA-03 evidence:
- Google authentication tests: 28 passed.
- Historical full regression: 273 passed in 29.10 seconds on the QA-03 record.
- Valid Google Sales User could access `GET /api/auth/me`.
- Sales user could access `GET /api/crm/mappings/salesforce`.
- Sales user was denied `GET /api/crm/logs/1`.
- Sales user was denied `POST /api/crm/sync/salesforce/999999999` with HTTP 403 and response `Administrator access required`.
- The CRM request was a dry run (`dry_run: true`, `confirm_live: false`). no live CRM synchronization occurred.

## 6. Automated regression and audit results

| Evidence run | Result | Interpretation |
|---|---:|---|
| BAC-03 focused IDOR / lead-isolation suite | 15 passed | Focused ownership boundary verification |
| BAC-03 full application regression | 283 passed | Audited local working tree; not proof of zero vulnerabilities |
| QA-03 Google authentication tests | 28 passed | Separate QA baseline |
| QA-03 full regression record | 273 passed in 29.10 s | Separate historical QA run; do not add to 283 |
| QA-03 manual security checklist | 9/9 passed | Manual UI/session/CRM checks |

The BAC-03 report states that the 15 targeted tests and 283-test regression were run against the audited local working tree. It also states that the corresponding application security changes had not yet been published to `origin/main` at the time of that audit. Verify the current target branch before treating the report as proof of the deployed branch state.

## 7. Security controls reviewed

- JWT authentication and session validation.
- Active-user and session checks.
- Admin-role dependencies for protected operations.
- Lead ownership enforcement through `lead_owner_scope`.
- Server-side owner assignment on lead creation and import.
- Admin-only destructive and CRM synchronization operations.
- CRM live-write confirmation and admin-key validation.
- HubSpot OAuth state handling and encrypted token storage.
- HubSpot webhook signature validation.
- HubSpot v1 webhook compatibility disabled by default.
- Local authentication demo guard for live HubSpot integration.

## 8. Findings, caveats and residual risks

### 8.1 Verified authorization behavior

The BAC-03 report states that the seven business routers consistently apply authentication and lead ownership checks to lead-specific operations. It records explicit admin authorization dependencies for protected administrative operations. The focused IDOR tests cover both lead IDs and interaction IDs.

### 8.2 CORS method observation

The audit observed that the CORS configuration in `app/main.py` allows GET, POST, PATCH and DELETE, while the HubSpot records router defines a PUT operation. If that integration is enabled for browser-based cross-origin access, review the allowed methods. CORS is not an authorization control.

### 8.3 HubSpot production enablement

HubSpot routes are blocked by the local authentication demo guard. This is a fail-closed local configuration; it does not establish that live OAuth callbacks and webhooks have been fully security-validated in an enabled production deployment. Preserve webhook signature verification and independently validate machine authentication before enabling.

### 8.4 Login throttling needs explicit confirmation

The earlier BAC-01 source audit identified no visible application-level failed-login counter or throttling mechanism in the inspected login handler/tests. Production gateway, reverse-proxy, WAF and hosting protections were not assessed. Confirm whether an upstream control protects login; if not, implement and test an appropriate limit. Do not claim login brute-force protection based solely on invalid-credential tests.

### 8.5 Documentation drift

The current `docs/ARCHITECTURE.md` security section says the API has no authentication/RBAC. That statement conflicts with the later BAC-03 audit and QA-03 evidence. Treat the architecture security section as stale and update it against the actual current code before using it as the authoritative security description.

### 8.6 Scope limitations

This evidence is not an independent penetration test, external security certification, production deployment assessment or proof that every possible attack path is absent. Live CRM writes, enabled production HubSpot callbacks/webhooks, infrastructure controls and external security testing were not covered.

## 9. Evidence references

- `docs/backend-audits/BAC03/BAC-03_SECURITY_AUDIT_REPORT.md`
- `QA_Final_Validation/03_Security_Testing/Manual_Security_Results.txt`
- `docs/backend-audits/BAC-01/BAC-01_Backend_Gap_Audit_Report.md`
- `docs/ARCHITECTURE.md`

## 10. Conclusion

The available evidence supports completion of the documented RBAC matrix, targeted IDOR verification and QA-03 manual security checklist. The report records 15 focused isolation tests passed, 283 BAC-03 regression tests passed, and 9/9 manual security checks passed. QA-03's separate 273-test and 28-Google-authentication-test results are retained as separate evidence, not combined with BAC-03.

The remaining security actions are to reconcile the stale architecture security statement, verify login throttling at the deployed edge/application layers, review the CORS PUT observation if HubSpot is enabled, and validate live integration machine-authentication controls before production enablement.
