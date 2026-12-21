# Latency and AI Fallback Performance Report

**Deliverable:** Latency report with p95 and fallback times  
**Owners:** Backend + AI/ML  
**Prepared:** 18 December 2026  
**Evidence sources:** BAC-02 performance audit and QA-02 performance/load run  
**Status:** Existing performance evidence consolidated; real external-LLM failover timing remains unmeasured.

## 1. Executive summary

Two independent performance exercises are available and are reported separately because they used different environments, revisions, databases, workloads and request mixes.

- The BAC-02 PostgreSQL/5,000-lead Locust exercise recorded **1,500 ms p95 at 50 concurrent users**, compared with **2,600 ms** before the four composite indexes.
- The QA-02 local SQLite exercise recorded **11 ms aggregate p95 and 24 ms aggregate p99 at 50 virtual users**, with zero request failures across the 10-, 25- and 50-user runs.
- In the 50-user QA-02 run, the mock outreach endpoint recorded **3.923 ms average, 10 ms p95 and 22 ms p99** over 4,642 requests.
- These mock-outreach measurements are not measurements of a real external LLM provider or of a provider-failure-to-local-fallback transition. The available evidence does not record a separate external-provider timeout, fallback trigger duration, or end-to-end failover latency. Those values are intentionally marked **Not measured**, not estimated.

## 2. Evidence and environment boundaries

| Evidence set | Environment | Dataset / workload | Revision or baseline |
|---|---|---|---|
| BAC-02 | Windows 11, Python 3.12, PostgreSQL 16, Docker, single Uvicorn worker, 1 vCPU / ~8 GB RAM | 5,000 synthetic leads; Locust 1/5/10/20/50 users; 300-second 20-user soak | BAC-02 report dated 17 Dec 2026; migration 0010 |
| QA-02 | macOS, Python 3.12.16, FastAPI/Uvicorn, fresh temporary SQLite per scenario, local loopback HTTP | 10/25/50 virtual users; actual demo ML inference; mock outreach; shared QA admin account | `2e7f1cb11de02e5a5a67da369d27a53ac92f4fd6`; run `Run_20261214_120030_UTC` |

Do not combine the latency figures from these two environments into one percentile or average. Percentiles are calculated from each run's own request population.

## 3. BAC-02 PostgreSQL performance results

### 3.1 Concurrent load results

| Concurrent users | Before avg (ms) | Before p95 (ms) | After avg (ms) | After p95 (ms) | After throughput (req/s) |
|---:|---:|---:|---:|---:|---:|
| 1 | 38.3 | 63 | 33.8 | 77 | 2.65 |
| 5 | 43.4 | 78 | 38.0 | 66 | 12.70 |
| 10 | 54.7 | 120 | 48.4 | 110 | 24.50 |
| 50 | 1,158.9 | 2,600 | 828.5 | 1,500 | 39.25 |

At 50 users, the indexed configuration improved throughput from 30.66 to 39.25 requests/second (about 28%) and reduced p95 from 2,600 ms to 1,500 ms (about 42.3%).

### 3.2 20-user soak test

| Metric | Recorded result |
|---|---:|
| Duration | 300 seconds |
| Requests | 11,932 |
| Failures | 0 |
| Average latency | 147 ms |
| p95 latency | 520 ms |
| Maximum latency | 2,040 ms |
| Throughput | 39.7 req/s |

### 3.3 5,000-lead API A/B results

| API operation | Before (ms) | After (ms) |
|---|---:|---:|
| Analytics summary | 53.07 | 32.75 |
| Lead list, page 1 | 44.60 | 45.90 |
| Lead list, page 100 | 61.89 | 40.30 |
| Lead details, 100 IDs | 48.48 | 33.70 |
| Search: North | 67.89 | 59.16 |
| Status filter: New | 48.64 | 34.58 |

The four composite B-tree indexes were verified through migration upgrade/downgrade and query-plan review. Search still uses sequential scans for leading-wildcard LIKE queries; page 1 was effectively unchanged. The 20-user paired trials showed variability and should not be over-interpreted.

## 4. QA-02 local API latency results

### 4.1 Aggregate results by concurrency

| Metric | 10 users | 25 users | 50 users |
|---|---:|---:|---:|
| Requests | 4,696 | 12,166 | 24,790 |
| Failures | 0 | 0 | 0 |
| Average (ms) | 5.013 | 4.516 | 4.414 |
| p95 (ms) | 9 | 10 | 11 |
| p99 (ms) | 14 | 15 | 24 |
| Throughput (req/s) | 38.53 | 97.36 | 190.82 |

Across the three runs: 41,652 requests, zero recorded failures, and 100% observed request success. The run durations were 122, 125 and 130 seconds. The 5 ms reference in the QA evidence is not a formally approved SLA.

### 4.2 Endpoint-level results at 50 users

| Endpoint | Requests | Average (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|---:|
| Latest score retrieval | 4,642 | 2.737 | 8 | 14 |
| Lead list | 1,530 | 4.519 | 11 | 19 |
| Lead creation | 4,642 | 5.266 | 11 | 26 |
| Lead intelligence | 4,642 | 3.750 | 10 | 20 |
| ML lead scoring | 4,642 | 5.567 | 11 | 22 |
| Login | 50 | 78.133 | 95 | 130 |
| Mock outreach | 4,642 | 3.923 | 10 | 22 |

Login has a materially higher response time because password verification is intentionally computationally expensive. Do not weaken password hashing to improve the general API latency number; define a separate authentication target.

## 5. AI provider and fallback timing

The architecture describes outreach as attempting a configured live LLM provider and using a deterministic local template when the provider is unavailable or not configured. The QA-02 workload explicitly used `mock_outreach: true`; it therefore measures the mock/local outreach path, not a live provider failover.

| Measurement | Result | Evidence status |
|---|---:|---|
| Mock outreach average at 50 users | 3.923 ms | Measured |
| Mock outreach p95 at 50 users | 10 ms | Measured |
| Mock outreach p99 at 50 users | 22 ms | Measured |
| Real provider normal-response latency | Not measured | No live LLM load run in QA-02 |
| Provider timeout threshold | Not established in supplied run evidence | Must be read from active provider configuration/code |
| Provider error to local fallback duration | Not measured | No instrumented failover timing captured |
| End-to-end fallback p95 / p99 | Not measured | Requires dedicated fault-injection benchmark |

**Interpretation:** The 3.923 ms average / 10 ms p95 values are valid for the recorded mock outreach endpoint only. They must not be relabelled as external LLM latency or as a measured provider-failure fallback time.

## 6. Recommendations to close the remaining measurement gap

1. Instrument provider attempts with monotonic elapsed-time measurements and record provider, outcome, timeout/error category, and whether local fallback was used. Do not log API keys, prompts, or sensitive lead content.
2. Run a dedicated test with the configured provider available, then inject connection failure, HTTP 5xx, invalid response, and timeout conditions.
3. Record separate distributions for provider success, fallback success, and total request latency. Report request count, average, p50, p95, p99, maximum and failure count for each path.
4. Verify fallback is deterministic and does not make a second network request after a terminal provider failure.
5. Repeat in a staging-like environment with PostgreSQL and representative concurrency; capture CPU, memory, database pool saturation and external network conditions.
6. Agree endpoint-specific SLOs before treating the existing 5 ms reference as a pass/fail target.

## 7. Reproduction and source evidence

Existing QA-02 evidence:
- `QA_Final_Validation/02_Performance_Load_Testing/README.md`
- `QA_Final_Validation/02_Performance_Load_Testing/Run_20261214_120030_UTC/Load_Summary.json`
- `QA_Final_Validation/02_Performance_Load_Testing/Run_20261214_120030_UTC/50_Users/Locust_stats.csv`
- `QA_Final_Validation/02_Performance_Load_Testing/salesgenie_qa02_locust.py`
- `QA_Final_Validation/02_Performance_Load_Testing/generate_qa02_report.py`

Existing BAC-02 evidence:
- `docs/backend-audits/BAC-02/BAC-02_PERFORMANCE_REPORT.md`
- `tests/perf_5000_leads.py`
- `tests/locustfile.py`
- `migrations/versions/0010_bac02_lead_search_indexes.py`

## 8. Conclusion

The existing evidence establishes API p95/p99 results for the PostgreSQL load test and the separate local QA load test. It also establishes mock outreach endpoint timing. It does **not** establish real external-LLM provider latency or measured provider-failure fallback duration. That is the remaining evidence gap for the AI fallback portion of this deliverable.
