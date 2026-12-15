# QA-02 - Performance and Load Testing

## Objective

Validate SalesGenie AI backend performance under
10, 25 and 50 concurrent virtual users using Locust.

## Execution Status

- Load testing: Completed
- Evidence verification: Completed
- Final PDF report: Generated
- Recorded request failures: Zero

## Performance Results

| Metric | 10 Users | 25 Users | 50 Users |
|---|---:|---:|---:|
| Requests | 4,696 | 12,166 | 24,790 |
| Failures | 0 | 0 | 0 |
| Average latency (ms) | 5.013 | 4.516 | 4.414 |
| P95 latency (ms) | 9 | 10 | 11 |
| P99 latency (ms) | 14 | 15 | 24 |
| Requests/sec | 38.53 | 97.36 | 190.82 |
| Configured duration (s) | 122 | 125 | 130 |

## Overall Results

- Total requests: 41,652
- Successful requests: 41,652
- Failed requests: 0
- Observed success rate: 100%
- Weighted average latency: 4.512 ms
- Maximum tested concurrency: 50 virtual users

## Tested Operations

1. Authentication
2. Lead creation
3. Lead listing
4. Lead intelligence
5. ML lead scoring
6. Latest score retrieval
7. Mock outreach generation

## Evidence

- QA_02_Performance_and_Load_Testing_Report.pdf
- salesgenie_qa02_locust.py
- generate_qa02_report.py
- Run_20261214_120030_UTC/
  - Load_Summary.json
  - 10_Users/
  - 25_Users/
  - 50_Users/

Each scenario contains a Locust HTML report,
statistics CSV, history CSV, failure CSV,
exception CSV and backend log.

## Reproduction

Run from the repository root using the configured
Python virtual environment.

Load testing:

    python QA_Final_Validation/02_Performance_Load_Testing/salesgenie_qa02_locust.py

Regenerate the report for the recorded evidence:

    python QA_Final_Validation/02_Performance_Load_Testing/generate_qa02_report.py

The report generator reads the recorded run directory.
New benchmark runs create separate evidence directories.

## Tested Revision

2e7f1cb11de02e5a5a67da369d27a53ac92f4fd6

## Findings

- All three load scenarios completed successfully.
- No request failures or Locust exceptions were recorded.
- The 5 ms aggregate reference was met in two scenarios.
- Lead creation and ML scoring exceeded the 5 ms
  reference across all three scenarios.
- Tail latency increased with concurrency.
- The 5 ms reference is not a formally approved SLA.

## Limitations

Testing used local HTTP, temporary SQLite databases,
a shared QA administrator account, actual demo ML
inference and mock outreach generation.

Production infrastructure, PostgreSQL, live CRM,
real LLM services, Google OAuth load and independent
account isolation were not validated.

CPU and memory utilization were not measured.

## Conclusion

QA-02 load execution passed within the tested scope.
Remaining performance observations require further
validation in a production-like staging environment.
