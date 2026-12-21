# BAC-03: Security Hardening and RBAC Audit

**Task ID:** BAC-03
**Task:** Security hardening – re-audit RBAC on every endpoint; test IDOR
**Owner:** BANKA VARUN
**Date:** 18 December 2026
**Status:** Local security audit and regression testing completed; report prepared for publication. Application security changes are not included in this report-only publication.

## 1. Objective

Re-audit endpoint authorization, verify role-based access control (RBAC), test insecure direct object reference (IDOR) scenarios involving modified lead and resource IDs, and document the endpoint-by-role authorization matrix.

## 2. Audit Scope

The business-router audit covered:

- `app/routers/leads.py`
- `app/routers/intelligence.py`
- `app/routers/outreach.py`
- `app/routers/scoring.py`
- `app/routers/crm.py`
- `app/routers/module5.py`
- `app/routers/analytics.py`

The wider application authorization architecture was also reviewed, including authentication dependencies, access-management protections, Google authentication flows, and the local HubSpot integration guard.

## 3. Endpoint-by-Role Authorization Matrix

| Endpoint group | Sales user | Admin | Authorization |
|---|---|---|---|
| Leads list | Own leads | All leads | Owner scope |
| Leads create | Allowed; assigned own ID | Allowed | Authenticated user |
| Leads import | Own records only | All records | Owner assignment and duplicate protection |
| Lead detail | Own leads | All leads | Owner scope |
| Lead update | Own leads | All leads | Owner scope |
| Lead delete | Denied (403) | Allowed | Admin only |
| Intelligence analysis | Own leads | All leads | Owner scope |
| Intelligence retrieval | Own leads | All leads | Owner scope |
| Outreach generation | Own leads | All leads | Owner scope |
| Outreach drafts | Own leads | All leads | Owner scope |
| Scoring generation | Own leads | All leads | Owner scope |
| Scoring retrieval | Own leads | All leads | Owner scope |
| Scoring model status | Authenticated | Authenticated | Router-level authentication |
| Analytics summary | Scoped data | All data | Owner filtering |
| Analytics lead details | Own lead IDs only | All lead IDs | Owner filtering |
| Analytics response time | Authenticated | Authenticated | Router-level authentication |
| CRM mappings | Authenticated | Authenticated | Router-level authentication |
| CRM preview | Own leads | All leads | Owner scope |
| CRM synchronization | Denied (403) | Allowed subject to configuration and key | Admin only |
| Salesforce pull | Denied (403) | Allowed subject to configuration and key | Admin only |
| CRM logs | Denied (403) | Allowed with admin key | Admin only |
| Conversation summarization | Own leads | All leads | Owner scope |
| Interaction listing | Own leads | All leads | Owner scope |
| Interaction retrieval by ID | Own interactions | All interactions | Associated lead ownership |
| CRM activity creation | Own leads | All leads | Owner scope |
| CRM activity listing | Own leads | All leads | Owner scope |
| CRM activity synchronization | Denied (403) | Allowed subject to configuration and key | Admin only |
| Deal-stage mappings | Authenticated | Authenticated | Router-level authentication |
| Deal-stage synchronization | Denied (403) | Allowed subject to configuration and key | Admin only |
| Access management | Denied (403) | Allowed | Admin only |
| Authentication endpoints | Flow-dependent | Flow-dependent | Credentials and session validation |
| Google OAuth endpoints | Flow-dependent | Flow-dependent | OAuth state, nonce, and flow validation |
| HubSpot integration | Blocked in local demo mode | Blocked in local demo mode | Global local-mode guard |
| Health and documentation | Public | Public | No authentication required |

## 4. IDOR Security Verification

The tests use two independent sales users:

- Sales A owns Alpha Co.
- Sales B owns Beta Co.
- An administrator has access to both users' records.

Verified scenarios:

1. Sales B cannot retrieve Sales A's lead by changing the lead ID.
2. Sales B cannot update or delete Sales A's lead.
3. Sales B cannot score, analyze, or generate outreach for Sales A's lead.
4. Sales B cannot retrieve Sales A's CRM preview, interactions, or activities.
5. Sales B cannot create conversations or activities against Sales A's lead.
6. Sales B cannot retrieve an interaction by using another user's interaction ID.
7. CSV import cannot take over another user's existing lead.
8. Forged owner IDs cannot transfer lead ownership.
9. Administrators can access records belonging to both sales users.
10. Sales users cannot invoke protected CRM synchronization operations.

## 5. Security Controls Reviewed

- JWT authentication and session validation.
- Active-user and session checks.
- Role-based admin dependencies.
- Lead ownership enforcement through `lead_owner_scope`.
- Owner assignment during lead creation and import.
- Admin-only destructive and CRM synchronization operations.
- CRM live-write confirmation and admin-key validation.
- HubSpot OAuth state handling and encrypted token storage.
- HubSpot webhook signature validation.
- HubSpot v1 webhook compatibility disabled by default.
- Local authentication demo guard for live HubSpot integration.

## 6. Findings and Limitations

### Verified controls

The seven business routers consistently apply authentication and lead ownership checks to lead-specific operations. Admin-only operations have explicit authorization dependencies.

The IDOR tests verify both lead-ID and interaction-ID access boundaries.

### Configuration observation

The CORS configuration in `app/main.py` allows GET, POST, PATCH, and DELETE, while the HubSpot records router defines a PUT operation. If that integration is enabled for browser-based cross-origin access, the CORS method list should be reviewed.

### Local integration limitation

HubSpot integration routes are deliberately blocked by the local authentication demo guard. This is a fail-closed configuration, not evidence that live OAuth callbacks and webhooks have been fully security-validated in an enabled production deployment.

### Scope limitation

This report documents the inspected application routes and authorization architecture. It does not claim an independent penetration test, production deployment assessment, or external security certification.

## 7. Regression Test Evidence

Targeted lead-isolation suite:

**15 passed**

Full application test suite:

**283 passed**

The 15 targeted IDOR and isolation tests passed against the audited local working tree. The corresponding application security changes have not yet been published to origin/main.

## 8. Conclusion

The BAC-03 RBAC and IDOR verification work is complete for the inspected application routes.

The tests confirm that sales users cannot access another sales user's lead-associated records through modified resource identifiers, while administrators retain cross-owner access where permitted.

Admin-only CRM operations remain restricted, and the full regression suite passes.

**Final verification:** 283 tests passed.

**BAC-03 status:** Audit and testing completed; report prepared.
