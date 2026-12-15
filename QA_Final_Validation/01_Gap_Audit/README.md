# QA-01 — Regression and Coverage Gap Audit

## Objective

Validate the latest backend application following Google
OAuth and administrator access management integration.
Identify uncovered code paths and prioritize subsequent
quality assurance activities.

## Validation Scope

- Application baseline: 9203561
- Backend regression suite: tests/
- Coverage scope: app/
- Statement and branch coverage enabled
- No application source files excluded

## Regression Results

| Metric | Previous | Current |
|---|---:|---:|
| Tests passed | 151 | 182 |
| Tests failed | 0 | 0 |
| Total statements | 2279 | 2511 |
| Covered statements | 1726 | 1940 |
| Missing statements | 553 | 571 |
| Statement coverage | 75.73% | 77.26% |
| Total branches | 564 | 606 |
| Covered branches | 291 | 325 |
| Missing branches | 273 | 281 |
| Branch coverage | 51.60% | 53.63% |
| Combined coverage | 70.95% | 72.67% |

Latest regression execution: 182 passed in 21.78 seconds.

## Key Findings

- All 182 backend regression tests passed.
- 31 additional authentication and access tests passed.
- Combined coverage increased by 1.72 percentage points.
- 30 source files contain uncovered statements or branches.
- Google authentication coverage: 89.02%.
- Administrator access management coverage: 91.18%.
- Local authentication coverage: 93.16%.

## Scenario-Level Coverage Extension Plan

| ID | Component | Remaining validation | Priority | Task |
|---|---|---|---|---|
| GAP-01 | Local Authentication | Invalid session claims, inactive accounts, oversized passwords and JWT configuration | High | QA-03 |
| GAP-02 | Authorization | Additional role restrictions and object-level access policy verification | High | QA-03 |
| GAP-03 | Input Validation | Injection resistance and malicious input handling | High | QA-03 |
| GAP-04 | Authentication Seed | Account creation, duplicate accounts and invalid credentials | Medium | QA-03 |
| GAP-05 | HubSpot Client | HTTP errors, rate limits, malformed responses and pagination | High | QA-04 |
| GAP-06 | HubSpot OAuth | Token exchange failures, invalid portals and missing scopes | High | QA-04 |
| GAP-07 | Bridge Worker | Baseline creation, synchronization and failure recovery | High | QA-04 |
| GAP-08 | Sync Worker | Worker lifecycle, locking and recovery paths | High | QA-04 |
| GAP-09 | Conversation Service | AI provider success, invalid responses and fallback | High | QA-04 |
| GAP-10 | CRM Integration | Module 5 activity and stage synchronization, provider errors and audit logs | High | QA-04 |
| GAP-11 | Bulk Import | Large datasets, normalization and partial failure recovery | High | QA-04 |
| GAP-12 | Performance | Load testing with 10, 25 and 50 concurrent users | High | QA-02 |
| GAP-13 | Docker Staging | Complete staging regression and environment validation | High | QA-05 |
| GAP-14 | Frontend | Browser regression, Google sign-in and protected navigation | High | QA-05 |
| GAP-15 | User Acceptance | New-user workflows, administrator approval and feedback | High | QA-06 |
| GAP-16 | Legacy Components | Confirm standalone schemas.py and services.py usage | Medium | QA-04 |
| GAP-17 | Google Authentication | Invalid OAuth configuration, provider exceptions and concurrent state changes | High | QA-03 |
| GAP-18 | Access Management | Invalid linked accounts and transaction rollback | High | QA-03 |
| GAP-19 | ML Validation | Remaining training and evaluation paths | Medium | QA-04 |

## Component Classification

The standalone lead_hubspot_bridge.py worker and auth_seed.py
utility require dedicated testing.

The standalone schemas.py and services.py files are potential
legacy components shadowed by their respective packages.
They remain included in the official coverage calculation
pending further verification.

## Evidence

- regression.xml: Machine-readable regression results.
- regression_coverage.txt: Regression execution and coverage.
- coverage.json: Detailed statement and branch coverage.
- Coverage_Gap_List.csv: File-level uncovered code inventory.
- QA_01_Regression_and_Coverage_Gap_Report.pdf: Summary report.

## Validation Approach

- Review existing tests before implementing additional tests.
- Prioritize authentication, authorization and integration risks.
- Use isolated databases and mocked external providers.
- Record execution evidence and confirmed defects.
- Retest resolved defects during subsequent regression.

## Limitations

Backend regression success does not establish complete
application security, browser compatibility, production
readiness or performance under concurrent load.

Uncovered code paths are testing gaps, not confirmed defects.
Scenario-level extensions remain subject to existing test
and access policy review.

## Conclusion

The latest backend regression passed successfully.
Coverage gaps have been identified and prioritized for
QA-02 through QA-06.
