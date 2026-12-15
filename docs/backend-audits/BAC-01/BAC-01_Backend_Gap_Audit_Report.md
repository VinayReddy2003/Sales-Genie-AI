# BAC-01 - Backend Gap Audit Report

## 1. Audit information

| Field | Value |
|---|---|
| Audit ID | BAC-01 |
| Audit date | 14 December 2026 |
| Repository | SalesGenie AI group repository |
| Branch | main |
| Source baseline | `9203561` |
| Documentation commit | `9162103` |
| Audit type | Backend gap and implementation review |

The documentation commit `9162103` has `9203561` as its parent.
The code findings in this report refer to the source snapshot at
`9203561`.

## 2. Objective

The objective was to investigate ten previously reported backend
findings against the actual source files and tests in the audited
snapshot.

The audit distinguishes confirmed implementation gaps from
unverified reports, findings not reproduced, and findings that
do not apply to the current snapshot.

This was a read-only audit. No application-code remediation is
claimed.

## 3. Test execution

Command:

`py -m pytest tests -q`

Result:

- 182 passed
- 0 failed
- 1 warning
- Duration: 124.32 seconds
- Exit code: 0

The warning was a Starlette deprecation warning involving
`httpx` and `starlette.testclient`.

A separate full-project test collection attempt encountered a
missing `playwright` dependency in a frontend automation test.
That collection issue is separate from the backend test run
reported above.

Passing tests do not establish that the application is free
from defects or security weaknesses.

## 4. Findings summary

| ID | Finding | Assessment |
|---|---|---|
| BAC-001 | Salesforce API version hardcoded | Confirmed |
| BAC-002 | PostgreSQL-specific LeadScore query | Not reproduced |
| BAC-003 | Reserved metadata column in stage history | Not applicable to snapshot |
| BAC-004 | Unauthenticated HubSpot bridge endpoint | Not applicable to snapshot |
| BAC-005 | Client-controlled changed_by value | Not verified |
| BAC-006 | SQLite fixture race | Not reproduced |
| BAC-007 | Duplicate analytics distinct query | Not reproduced |
| BAC-008 | No application-level login throttling | Confirmed code gap |
| BAC-009 | HubSpot webhook rejects query strings | Behavior confirmed; impact unverified |
| BAC-010 | Admin dashboard exposes per-user lead counts | Not verified |

## 5. Detailed findings

### BAC-001 - Salesforce API version is hardcoded

Assessment: Confirmed configuration defect
Severity: Low

The configuration defines `salesforce_api_version` as `v60.0`.
The live-sync implementation constructs its Salesforce Lead URL
using the literal path `/services/data/v60.0/`.

The configured value and hardcoded value currently match.
No current sync failure was demonstrated.

The defect is that changing the configuration value would not
change the URL used by this implementation.

Recommendation:
Use the configured API-version setting when constructing the
Salesforce URL and add a test using a non-default version.

Remediation status: Not performed in BAC-01.

### BAC-002 - PostgreSQL-specific LeadScore query

Assessment: Not reproduced

The reported database-specific distinct query was not found in
the inspected current source files.

Recommendation:
Reassess only if the specific expression or affected code path
is identified in the current implementation.

### BAC-003 - Reserved metadata column in stage history

Assessment: Not applicable to audited snapshot

The referenced stage-history model file was absent from the
audited source snapshot.

Recommendation:
Do not treat the earlier report as a current defect without
identifying the corresponding model and query.

### BAC-004 - Unauthenticated HubSpot bridge endpoint

Assessment: Not applicable to audited snapshot

The reported `/bridge/run` endpoint was not found.

The HubSpot router is registered in `app/main.py` with the
router-level dependency `Depends(local_hubspot_disabled)`.
The dependency uses admin authentication and disables the
local HubSpot router by returning HTTP 503.

Therefore, the reported unauthenticated bridge exposure was
not established in this snapshot.

Recommendation:
Reassess the integration if its enablement or authentication
design changes. OAuth callbacks and webhooks require their
own appropriate machine-authentication and signature controls.

### BAC-005 - Client-controlled changed_by value

Assessment: Not verified

The previously reported schema path was absent from the
audited snapshot. The available evidence was insufficient to
establish whether the client can control this value.

Recommendation:
Identify the current route, schema, and persistence logic,
then verify whether the server derives the actor identity
from the authenticated user.

### BAC-006 - SQLite fixture race

Assessment: Not reproduced

The inspected test setup uses a temporary SQLite path for
each test client. The backend test execution completed with
182 passing tests and no failures.

This does not prove that intermittent concurrency problems
are impossible, but the reported race was not reproduced.

Recommendation:
Investigate again if repeatable intermittent failures occur.

### BAC-007 - Duplicate analytics distinct query

Assessment: Not reproduced

The reported duplicate distinct expression was not found in
the inspected current source files.

Recommendation:
Reassess if the specific query is located in the current code.

### BAC-008 - No application-level login throttling

Assessment: Confirmed application-code gap
Severity: Medium, provisional

The inspected login handler in `app/auth.py` validates
credentials and creates a session. No visible login-attempt
counter or throttling mechanism was identified in the
inspected implementation.

The inspected authentication tests cover invalid credentials
and ordinary login behavior. They do not establish repeated-
attempt throttling.

The search also found no matching login-rate-limit mechanism
in the inspected application and test files. The `429`
references identified during the search relate to CRM
synchronization, not login throttling.

This finding is limited to the inspected application code
and tests. Production gateway, reverse-proxy, WAF, and hosting
controls were not assessed.

Recommendation:
Determine whether an upstream control already protects the
login endpoint. If not, implement and test suitable
application-level throttling, including repeated failed
attempts and recovery behavior.

Remediation status: Not performed in BAC-01.

### BAC-009 - HubSpot webhook rejects query strings

Assessment: Behavior confirmed; impact unverified
Severity: Low, provisional interoperability risk

The inspected webhook handler returns HTTP 400 when the
request contains a nonempty query string.

However, the HubSpot router is registered with the
router-level `local_hubspot_disabled` dependency in
`app/main.py`. The operational effect of the handler
condition under the currently disabled router was not
established.

No provider delivery log or evidence showing that HubSpot
sends query strings to the registered webhook URL was
available.

Recommendation:
Verify the registered webhook URL and actual provider
delivery behavior before changing the handler. Preserve
webhook signature validation.

Remediation status: Impact verification pending.

### BAC-010 - Admin dashboard exposes per-user lead counts

Assessment: Not verified

The previously reported admin-dashboard path was not found
in the inspected location. The limited file search was not
sufficient to rule out all possible implementations.

Recommendation:
Locate the current admin analytics endpoint and verify its
authorization and data visibility before classifying this
as a defect.

## 6. Scope limitations

The audit did not include:

- Production gateway, reverse-proxy, WAF, or hosting settings.
- Penetration testing or external security assessment.
- Live CRM write operations.
- Load, stress, or performance testing.
- Full frontend browser automation.
- A complete review of every historical branch or commit.

## 7. Conclusion

The audit reviewed ten reported backend findings against the
source snapshot at commit `9203561`.

Two application-code gaps were confirmed: the hardcoded
Salesforce API version and the absence of visible
application-level login throttling in the inspected code.

The HubSpot webhook query-string behavior was observed, but
its operational impact was not demonstrated. The remaining
reported findings were not reproduced, not applicable, or
not verified against the audited snapshot.

The backend test suite completed with 182 passed tests,
zero failures, and one warning.

No application-code remediation or performance testing is
claimed as completed by this audit.

## 8. Evidence references

Supporting evidence is consolidated in [BAC-01_Evidence.md](BAC-01_Evidence.md). Original source captures are retained in the `evidence/` directory.
