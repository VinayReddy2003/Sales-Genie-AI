# UAT round 2 report with exact score and raw data

**Deliverable:** #2 — UAT round 2 report with exact score and raw data  
**Owner:** Project Lead + QA  
**Status:** Done  
**Evidence source:** `QA_Final_Validation/06_UAT_Round_2/` from the QA-06 UAT Round 2 evidence revision  
**Test date:** Not recorded in the source evidence  
**Execution environment:** Not recorded in the source evidence  
**Build / application commit tested:** Not recorded in the source evidence

---

## 1. Executive summary

The QA-06 UAT Round 2 evidence records feedback from **one QA tester using two newly created sales-role test accounts**. Six feedback categories were each rated **5/5**, giving a recorded aggregate of **30/30 (100%)**.

The authentication evidence records **18 checks passed, 0 failed, out of 18** across the two accounts. The checks cover login, identity and role, access to four application API routes, restriction of administrator access, logout, and session revocation.

Two UAT lead records were inspected through workflow snapshots. The initial and final snapshots show the recorded intelligence, scoring, outreach, conversation, and activity counts for both leads. The application health check returned `status: ok`.

The feedback also records a CRM lead-selection concern and a detailed-view limit: detailed views showed the first 100 of 103 leads, while database-wide analytics were shown separately. The evidence explicitly states that independent participant acceptance remained pending.

**Interpretation:** the 30/30 score is the feedback score recorded by one QA tester. It is not a multi-participant satisfaction result or independent user-acceptance sign-off. The evidence does not establish a test date, execution environment, tested build identifier, or independent participant approval.

## 2. Scope and evidence reviewed

The report is based on these QA-06 source files:

| Source file | Evidence captured |
|---|---|
| `UAT_Feedback.txt` | Tester method, six ratings, usability observations, acceptance caveat |
| `UAT_Account_Verification.txt` | Two active sales-role QA accounts |
| `UAT_Authentication_Validation.txt` | Per-account authentication and authorization checks; aggregate result |
| `UAT_Workflow_Verification.txt` | Initial lead workflow counts and application health |
| `UAT_Final_Workflow_Verification.txt` | Final lead workflow counts |

The source files are retained in the QA evidence directory. Their material contents are reproduced in the raw-data appendix below so the reported values can be reviewed without relying only on this summary.

## 3. UAT feedback score

### 3.1 Recorded ratings

| # | Feedback category | Recorded score | Maximum |
|---:|---|---:|---:|
| 1 | Ease of login | 5 | 5 |
| 2 | Dashboard usability | 5 | 5 |
| 3 | Lead management | 5 | 5 |
| 4 | AI/ML features | 5 | 5 |
| 5 | CRM usability | 5 | 5 |
| 6 | Overall experience | 5 | 5 |
| | **Total** | **30** | **30** |

### 3.2 Calculation

- Number of scored categories: 6
- Maximum score per category: 5
- Maximum possible total: 6 × 5 = 30
- Recorded total: 5 + 5 + 5 + 5 + 5 + 5 = 30
- Percentage: (30 ÷ 30) × 100 = **100%**

**Recorded UAT feedback score: 30/30 (100%).**

This calculation reproduces the six category ratings in the source feedback. Because the source identifies one QA tester, the result must not be represented as an average across multiple independent participants.

## 4. Test accounts

The account-verification evidence lists the following accounts:

| Username | Role | Active |
|---|---|---|
| `qa06_user1` | sales | true |
| `qa06_user2` | sales | true |

The source records two active accounts. No passwords, tokens, or other authentication secrets are included in this report.

## 5. Authentication and authorization results

Each account was subjected to the same nine recorded checks.

| Check | QA user 1 | QA user 2 | Expected / recorded result |
|---|---|---|---|
| New user login | PASS | PASS | HTTP 200 |
| Identity and sales role | PASS | PASS | Identity and role confirmed |
| `GET /api/leads` | PASS | PASS | HTTP 200 |
| `GET /api/analytics/summary` | PASS | PASS | HTTP 200 |
| `GET /api/scoring/model/status` | PASS | PASS | HTTP 200 |
| `GET /api/crm/deal-stages` | PASS | PASS | HTTP 200 |
| Administrator access restricted | PASS | PASS | HTTP 403 |
| Logout | PASS | PASS | Completed |
| Session revoked | PASS | PASS | HTTP 401 |

### 5.1 Aggregate authentication result

| Metric | Result |
|---|---:|
| Checks recorded | 18 |
| Passed | 18 |
| Failed | 0 |
| Pass rate | 100% |

The pass rate is calculated as 18 ÷ 18 × 100. These results apply to the two accounts and checks listed above; they should not be generalized to untested roles, routes, or authorization scenarios.

## 6. Lead workflow verification

The evidence contains an initial workflow snapshot and a final workflow snapshot for two UAT leads.

### 6.1 Initial snapshot

| Lead ID | Company | Status | Engagement score | Intelligence | Scores | Outreach | Conversations | Activities |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 104 | UAT Alpha Technologies | New | 75 | 1 | 2 | 1 | 0 | 0 |
| 105 | UAT Beta Solutions | Qualified | 85 | 1 | 2 | 1 | 0 | 0 |

### 6.2 Final snapshot

| Lead ID | Company | Intelligence | Scores | Outreach | Conversations | Activities |
|---:|---|---:|---:|---:|---:|---:|
| 104 | UAT Alpha Technologies | 1 | 2 | 1 | 2 | 2 |
| 105 | UAT Beta Solutions | 1 | 2 | 1 | 1 | 1 |

### 6.3 Recorded count changes

| Lead | Conversation count | Activity count |
|---|---:|---:|
| UAT Alpha Technologies (104) | 0 → 2 | 0 → 2 |
| UAT Beta Solutions (105) | 0 → 1 | 0 → 1 |

The initial and final snapshots show these count changes. The source evidence does not provide individual event IDs or a step-by-step trace for each conversation and activity; this report therefore treats the values as recorded database snapshots, not as independently reconstructed action logs.

## 7. Application health

The UAT workflow evidence records this health response:

```json
{
  "status": "ok",
  "application": "SalesGenie AI",
  "active_modules": 5,
  "integrations": [
    "crm"
  ]
}
```

This is the health result captured in the supplied UAT evidence. It is not a claim of production availability or a comprehensive operational health assessment.

## 8. Feedback observations and limitations

The tester recorded the following improvement observation:

> CRM lead selection should be improved to prevent incorrect record assignment.

The source also records this detailed-view observation:

- Detailed views showed the first 100 of 103 leads.
- Database-wide analytics were shown separately.

These observations should remain visible as follow-up considerations. The supplied evidence does not establish that either item was fixed or retested after UAT Round 2.

### Acceptance limitation

The source feedback explicitly states:

> Independent participant acceptance remains pending.

Accordingly:
- The feedback score is attributable to one QA tester.
- Two test accounts were used; they do not represent two independent UAT participants.
- Independent participant acceptance is not evidenced by this report.
- No signed participant acceptance or formal sign-off is inferred.

## 9. Overall result

| Area | Evidence-backed result |
|---|---|
| Recorded feedback | 30/30 (100%), one QA tester |
| Authentication and authorization checks | 18 passed, 0 failed |
| Test accounts | 2 active sales-role accounts |
| Workflow records | 2 UAT leads present in initial and final snapshots |
| Application health | `status: ok` in captured response |
| CRM usability observation | Lead-selection improvement requested |
| Detailed-view observation | First 100 of 103 leads displayed; database-wide analytics separate |
| Independent participant acceptance | Pending in source evidence |

**Conclusion:** The available QA-06 evidence supports the recorded feedback score, the 18 successful authentication/authorization checks, the two lead workflow snapshots, and the captured application health response. It does not support a claim of independent multi-participant acceptance, a signed UAT approval, or verification that the recorded usability observations were resolved.

## 10. Raw evidence appendix

The following transcriptions preserve the material contents of the QA-06 source files. Minor presentation formatting (such as Markdown tables) has been applied; recorded values and outcomes are unchanged.

### Appendix A — UAT feedback

Source: `UAT_Feedback.txt`

```text
QA-06 UAT Round 2 Feedback
Testing method: One QA tester using two new test accounts.
Ease of login: 5/5
Dashboard usability: 5/5
Lead management: 5/5
AI/ML features: 5/5
CRM usability: 5/5
Overall experience: 5/5

CRM lead selection should be improved to prevent incorrect
record assignment.

Additional observation:
Detailed views show the first 100 of 103 leads.
Database-wide analytics are shown separately.

Independent participant acceptance remains pending.
```

### Appendix B — Account verification

Source: `UAT_Account_Verification.txt`

| username | role | active |
|---|---|---|
| qa06_user1 | sales | t |
| qa06_user2 | sales | t |

### Appendix C — Authentication validation

Source: `UAT_Authentication_Validation.txt`

```text
===== QA06_USER1 =====
PASS | New user login | HTTP 200
PASS | Identity and sales role |
PASS | /api/leads | HTTP 200
PASS | /api/analytics/summary | HTTP 200
PASS | /api/scoring/model/status | HTTP 200
PASS | /api/crm/deal-stages | HTTP 200
PASS | Administrator access restricted | HTTP 403
PASS | Logout |
PASS | Session revoked | HTTP 401

===== QA06_USER2 =====
PASS | New user login | HTTP 200
PASS | Identity and sales role |
PASS | /api/leads | HTTP 200
PASS | /api/analytics/summary | HTTP 200
PASS | /api/scoring/model/status | HTTP 200
PASS | /api/crm/deal-stages | HTTP 200
PASS | Administrator access restricted | HTTP 403
PASS | Logout |
PASS | Session revoked | HTTP 401

===== FINAL AUTHENTICATION RESULTS =====
Passed: 18
Failed: 0
Total: 18
```

### Appendix D — Initial workflow verification

Source: `UAT_Workflow_Verification.txt`

| lead_id | company_name | lead_status | engagement_score | intelligence | scores | outreach | conversations | activities |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 104 | UAT Alpha Technologies | New | 75 | 1 | 2 | 1 | 0 | 0 |
| 105 | UAT Beta Solutions | Qualified | 85 | 1 | 2 | 1 | 0 | 0 |

Application health:

```json
{"status":"ok","application":"SalesGenie AI","active_modules":5,"integrations":["crm"]}
```

The source ends with: `UAT VERIFICATION COMPLETE`.

### Appendix E — Final workflow verification

Source: `UAT_Final_Workflow_Verification.txt`

| lead_id | company_name | intelligence | scores | outreach | conversations | activities |
|---:|---|---:|---:|---:|---:|---:|
| 104 | UAT Alpha Technologies | 1 | 2 | 1 | 2 | 2 |
| 105 | UAT Beta Solutions | 1 | 2 | 1 | 1 | 1 |

---

## 11. Evidence provenance and reporting boundaries

- Evidence directory: `QA_Final_Validation/06_UAT_Round_2/`
- Evidence revision inspected: `f85e9935031ade054fffa9348fed8fe078c73571`
- Source report file also present in that evidence directory: `QA06_UAT_Round_2_Report.pdf`
- Test date, environment, and tested application build identifier: not recorded in the text evidence reviewed.
- No independent participant sign-off is claimed.
- No remediation or retest is claimed for the CRM lead-selection or detailed-view observations.

**Deliverable status:** Done, as recorded in the project deliverables tracker. The acceptance limitation above remains explicitly disclosed.
