# BAC-01 - Backend Gap Audit

## Audit details

- Audit date: 14 December 2026
- Source repository: SalesGenie AI group repository
- Source branch: `main`
- Audited source baseline: `9203561`
- Documentation commit: `9162103`
- Test command: `py -m pytest tests -q`
- Result: 182 passed, 0 failed, 1 warning

The documentation commit is a direct child of the audited baseline.
The source-code findings refer to the baseline, not to a claim that
the audit was performed against later application changes.

## Objective

Review ten previously reported backend findings against the
audited source snapshot, classify each finding using available
code and test evidence, and record recommendations.

## Deliverables

- [Backend Gap Audit Report](BAC-01_Backend_Gap_Audit_Report.md)
- [Issue Register](BAC-01_Issue_Register.csv)
- [Consolidated Evidence](BAC-01_Evidence.md)
- [Original Evidence Captures](evidence/README.md)

## Main outcome

The audit identified two confirmed application-code gaps:

1. Salesforce API version is configured but hardcoded in the
   live-sync URL.
2. No application-level login throttling was visible in the
   inspected authentication implementation.

A HubSpot webhook query-string rejection was also observed.
Its operational impact was not established.

The other reported findings were classified as not reproduced,
not applicable, or not verified against the audited snapshot.

## Limitations

- No production gateway, reverse-proxy, or WAF review.
- No penetration test or external security assessment.
- No live CRM write validation.
- No performance or load testing.
- No application-code remediation performed as part of this audit.

## Separate work

BAC-02 performance and load testing remain pending.
QA regression and test-coverage results are separate from BAC-01.
