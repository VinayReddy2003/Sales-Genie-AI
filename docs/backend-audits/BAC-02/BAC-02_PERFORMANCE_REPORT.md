# BAC-02: Performance and Load Testing — SalesGenie AI

**Status:** Completed

**Date:** 17 December 2026

**Branch:** `feature/secure-browser-session-auth`

**Database:** PostgreSQL 16

**Backend:** FastAPI, single Uvicorn worker

**Load testing:** Locust 2.48.0

## 1. Objective and Environment

BAC-02 focused on measuring API performance, identifying database bottlenecks, implementing justified indexes, and validating the results under concurrent load.

| Component | Configuration |
|---|---|
| Operating system | Windows 11 |
| Python | 3.12 |
| Database | PostgreSQL 16 |
| Backend | FastAPI, single Uvicorn worker |
| Host resources | 1 vCPU, approximately 8 GB RAM |
| Test dataset | 5,000 synthetic leads |
| Load testing | Locust with shared JWT authentication |
| Database connections | PostgreSQL maximum: 100 |

Testing was performed against a local Docker environment. The database was accessed through the internal Docker network by the backend and localhost port mapping by host-based benchmark scripts.

## 2. Testing Methodology

The following tests were performed:

1. **API benchmarking:** Measured response times for lead listing, pagination, search, status filtering, analytics, and lead details.
2. **5,000-lead A/B testing:** Compared database performance before and after migration `0010`, using the same benchmark scripts and dataset. Three warm runs were used to calculate medians.
3. **Concurrent load testing:** Used Locust with 1, 5, 10, 20, and 50 simulated users, with a 60-second test duration.
4. **Repeated testing:** Ran three paired trials at 20 users because of performance variability.
5. **Soak testing:** Ran a 300-second test with 20 concurrent users.
6. **Query analysis:** Used PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` to inspect query execution plans.
7. **Regression testing:** Executed the relevant backend, M4, and CRM test subset.

The older 50-request `perf_benchmark.py` harness is preserved as the historical baseline. It was not rerun for the final A/B because it writes to the historical results JSON and uses only 50 lead IDs for lead-details; the final 5,000-lead A/B used `perf_5000_leads.py`, and concurrent testing used Locust.

## 3. Database Optimization

Migration `0010_bac02_lead_search_indexes.py` introduced four composite B-tree indexes:

| Index | Purpose |
|---|---|
| `ix_leads_created_at_id` | Default ordered lead pagination |
| `ix_leads_status_created_at_id` | Status-filtered pagination |
| `ix_leads_owner_created_at_id` | Owner-scoped pagination |
| `ix_leads_owner_status_created_at_id` | Owner and status filtering |

These indexes complement the existing primary-key, email, company, industry, status, owner, and child-table indexes.

**Migration verification:**
- `alembic upgrade head` successfully applied revision `0010`.
- `alembic downgrade 0009` successfully removed all four indexes.
- A subsequent upgrade restored revision `0010` and all four indexes.

The migration uses non-concurrent `CREATE INDEX`, which can block writes on `leads` during construction. Production deployment should use an appropriate concurrent index-building procedure.

### Rejected optimizations

- **Trigram GIN search:** Tested using `pg_trgm`, but did not improve API performance at 5,000 rows. The extension and experimental indexes were removed.
- **Larger database connection pool:** Increasing the pool to `20/10` worsened performance under 50-user load. The original `5/10` configuration was restored.

## 4. Final 5,000-Lead Benchmark Results

The following table compares median API latency before and after adding the indexes.

| API operation | Before (ms) | After (ms) | Change |
|---|---:|---:|---:|
| Analytics summary | 53.07 | 32.75 | -38.2% |
| Lead list, page 1 | 44.60 | 45.90 | +2.9% |
| Lead list, page 100 | 61.89 | 40.30 | -34.9% |
| Lead details, 100 IDs | 48.48 | 33.70 | -30.5% |
| Search: North | 67.89 | 59.16 | -12.9% |
| Status filter: New | 48.64 | 34.58 | -28.9% |

**Key findings:**
- Page 100 and lead-details queries showed substantial improvements.
- Status filtering also improved after indexing.
- Page 1 remained effectively unchanged; its non-terminal `COUNT(*)` and request overhead contribute to the response time.
- Search still uses a sequential scan because leading-wildcard `LIKE` queries cannot efficiently use the new B-tree indexes.
- Analytics summary still requires a full-table aggregation; its measured improvement should not be attributed directly to index usage.

## 5. Locust Load Testing

The following results compare aggregate performance before and after indexing.

| Users | Before req/s | After req/s | Before avg / p95 (ms) | After avg / p95 (ms) |
|---:|---:|---:|---:|---:|
| 1 | 2.56 | 2.65 | 38.3 / 63 | 33.8 / 77 |
| 5 | 12.51 | 12.70 | 43.4 / 78 | 38.0 / 66 |
| 10 | 24.27 | 24.50 | 54.7 / 120 | 48.4 / 110 |
| 50 | 30.66 | 39.25 | 1,158.9 / 2,600 | 828.5 / 1,500 |

The 20-user results varied across three paired trials. Two trials favored the indexed configuration across average latency, p95, and throughput; one produced mixed results.

| Trial | Before avg / p95 / req/s | After avg / p95 / req/s | Result |
|---|---|---|---|
| final2 vs noindex2 | 173.0 / 490 / 36.86 | 205.1 / 450 / 34.79 | Mixed |
| index3 vs noindex3 | 219.8 / 460 / 34.29 | 165.4 / 390 / 37.63 | Improved |
| index4 vs noindex4 | 202.0 / 430 / 35.13 | 187.0 / 420 / 36.15 | Improved |

### 20-user soak test

| Metric | Result |
|---|---:|
| Duration | 300 seconds |
| Total requests | 11,932 |
| Failed requests | 0 |
| Average latency | 147 ms |
| p95 latency | 520 ms |
| Maximum latency | 2,040 ms |
| Throughput | 39.7 req/s |

All reported Locust runs completed with zero request failures.

**Overall result:** The clearest concurrency improvement occurred at 50 users, where throughput increased by approximately 28% and p95 latency decreased by approximately 42.3%.

## 6. Query Plan Findings

PostgreSQL query analysis confirmed the following:

| Operation | Execution plan | Finding |
|---|---|---|
| Default lead listing | Index Scan | Uses `ix_leads_created_at_id`; avoids sorting |
| Company search | Sequential Scan + top-N sort | Leading wildcard prevents B-tree index usage |
| Status filtering | Index Scan + filter | Planner selected the created-at index |
| Analytics summary | Sequential Scan + HashAggregate | Full-table aggregation remains necessary |
| Lead details | Indexed lookups | Benefits from indexed lead selection and related lookups |

The search query remains the main database optimization opportunity. The trigram experiment was rejected because its additional index and heap-access overhead did not improve the measured API response.

## 7. Limitations

1. Testing used a single Uvicorn worker and a 1-vCPU host.
2. The dataset contained synthetic leads rather than production records.
3. Concurrent database writes and index write amplification were not benchmarked.
4. Search continues to use sequential scans.
5. Non-terminal pagination still performs `COUNT(*)`.
6. Migration `0010` uses non-concurrent index creation, which can block writes during index construction. Production deployment should use an appropriate concurrent index-building procedure.
7. Production TLS, CDN, browser overhead, and external network latency were not tested.
8. The 20-user results were variable and should be interpreted cautiously.
9. The old 50-ID `perf_benchmark.py` was not rerun because it overwrites the historical results JSON and is not a true 5,000-lead benchmark; the final A/B used `perf_5000_leads.py` and Locust.

## 8. Verification and Test Results

| Verification | Result |
|---|---|
| Backend health check | Passed |
| 5,000-lead benchmark | Completed |
| Locust 1/5/10/20/50-user tests | Completed; zero failures |
| 20-user soak test | Completed; zero failures |
| Migration upgrade/downgrade | Verified |
| Four composite indexes | Verified |
| Query execution plans | Reviewed |
| Test-data cleanup | Completed; lead count verified as 0 |
| Relevant regression subset | 172 passed, 1 failed |

The failing test was `tests/test_crm_session_state.py::test_page_failed_refresh`, a Streamlit frontend session-state test involving a mocked 503 response. It does not exercise the BAC-02 database indexes or migration. It is documented as an unrelated, consistently reproducible failure.

Full root-wide pytest collection was not completed because of duplicate test-module basenames and missing Playwright dependencies in QA browser tests.

## 9. Reproduction

PowerShell uses `;` rather than `&&`. Run from the repository root.

```powershell
docker compose up -d postgres backend

.\.venv\Scripts\python.exe tests\perf_test_data.py --count 5000
.\.venv\Scripts\python.exe tests\perf_5000_leads.py

# Indexed 50-user Locust run
.\.venv\Scripts\python.exe -m locust -f tests\locustfile.py --headless --users 50 --spawn-rate 5 --run-time 60s --only-summary --csv docs\perf_index50 --html docs\perf_index50.html

# No-index A/B: downgrade, rerun, upgrade
docker compose exec backend alembic downgrade 0009
.\.venv\Scripts\python.exe -m locust -f tests\locustfile.py --headless --users 50 --spawn-rate 5 --run-time 60s --only-summary --csv docs\perf_noindex50 --html docs\perf_noindex50.html
docker compose exec backend alembic upgrade head

# 20-user / 300s soak (indexed)
.\.venv\Scripts\python.exe -m locust -f tests\locustfile.py --headless --users 20 --spawn-rate 5 --run-time 300s --only-summary --csv docs\perf_soak20 --html docs\perf_soak20.html

# Relevant regression subset
.\.venv\Scripts\python.exe -m pytest -q tests/test_leads.py tests/test_lead_isolation.py tests/test_lead_pagination.py tests/test_auth_local.py tests/test_access_management.py tests/test_m4_analytics.py tests/test_m4_api_latency.py tests/test_m4_dashboard_batch.py tests/test_m4_outreach_robustness.py tests/test_m4_pipeline_value.py tests/test_m4_prediction_robustness.py tests/test_m4_read_validation.py tests/test_m4_response_time.py tests/test_module5.py tests/test_crm.py tests/test_crm_bidirectional.py tests/test_crm_logging.py tests/test_crm_session_state.py

# Cleanup and verify
.\.venv\Scripts\python.exe tests\perf_test_data.py --cleanup
docker compose exec postgres psql -U salesgenie -d salesgenie -t -c "SELECT COUNT(*) FROM leads;"
```

Install Locust if needed: `.venv\Scripts\python.exe -m pip install locust==2.48.0`. `perf_test_data.py` defaults to `postgresql+psycopg://salesgenie:admin123@localhost:5433/salesgenie`.

## 10. Files Created or Modified

| File | Purpose |
|---|---|
| `migrations/versions/0010_bac02_lead_search_indexes.py` | Adds and removes four composite indexes |
| `tests/locustfile.py` | Locust user journey and load tests |
| `tests/perf_test_data.py` | Benchmark data generation and cleanup |
| `tests/perf_5000_leads.py` | 5,000-lead API benchmark |
| `tests/perf_benchmark.py` | Historical benchmark harness |
| `docs/BAC-02_PERFORMANCE_REPORT.md` | Detailed performance report |
| `docs/BAC-02_benchmark_results.json` | Benchmark results |
| `docs/BAC-02_baseline_results.json` | Historical baseline |
| `docs/perf_*` | Locust CSV and HTML reports |
| `docker-compose.yml` | Localhost-only PostgreSQL port mapping |

No application business logic, authentication, RBAC, CRM, or UI changes were made as part of BAC-02. Temporary database pool changes were reverted.

## 11. Conclusion

BAC-02 successfully completed database indexing, API benchmarking, concurrent load testing, query-plan analysis, and migration verification.

The four composite indexes improved ordered pagination, lead-details performance, and high-concurrency throughput. At 50 concurrent users, throughput increased from 30.66 to 39.25 requests per second, while p95 latency decreased from 2,600 ms to 1,500 ms.

Search performance, concurrent write behavior, and production-scale deployment remain areas for future evaluation. All benchmark data was cleaned up after testing, and the final database was verified at migration revision `0010`.

**Final status: BAC-02 completed within the defined scope.**