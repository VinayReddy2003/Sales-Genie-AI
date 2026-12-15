# BAC-01 Backend Audit - Evidence Record



**Audit date:** 14 December 2026

**Audit owner:** BANKA VARUN

**Source baseline:** `9203561`

**Purpose:** Record the evidence inspected for the ten backend audit findings.



## 1. Evidence summary



| Evidence ID | Subject | Evidence available | Assessment |

|---|---|---|---|

| BAC-001 | Salesforce API version | Configuration and live-sync source excerpts | Confirmed configuration defect |

| BAC-002 | PostgreSQL-specific LeadScore query | Reported expression not found in inspected source | Not reproduced |

| BAC-003 | Reserved metadata column | Referenced model not identified in audited snapshot | Not applicable to snapshot |

| BAC-004 | HubSpot bridge authentication | Reported bridge endpoint not found; local HubSpot restriction inspected | Not applicable to inspected snapshot |

| BAC-005 | Client-controlled `changed_by` | Current route/schema/persistence evidence unavailable | Not verified |

| BAC-006 | SQLite fixture race | Backend test output available; no dedicated concurrency test captured | Not reproduced |

| BAC-007 | Duplicate analytics query | Reported expression not found in inspected source | Not reproduced |

| BAC-008 | Login throttling | Login implementation and test-search excerpts | Confirmed application-code gap |

| BAC-009 | HubSpot webhook query strings | Webhook handler source excerpt | Behavior confirmed; impact unverified |

| BAC-010 | Admin dashboard per-user lead counts | Current endpoint evidence unavailable | Not verified |



**Important:** A finding marked "not reproduced" or "not verified" is not proof that the issue does not exist. It means the available evidence was insufficient to confirm it.



---



## 2. BAC-001 - Salesforce API version hardcoded



**Assessment:** Confirmed configuration defect

**Severity:** Low



**Configuration excerpt**



File: `app/config.py`



```python

salesforce_api_version: str = 'v60.0'

```



**Live-sync implementation excerpt**



File: `app/services/crm_service.py`



```python

if preview.provider == CRMProvider.salesforce:

    base = _salesforce_base_url(settings.salesforce_instance_url)



    if not settings.salesforce_access_token:

        raise HTTPException(

            503, 'Salesforce access token is not configured'

        )



    url = base + '/services/data/v60.0/sobjects/Lead/'



    status, data = _post_json(

        url,

        settings.salesforce_access_token,

        preview.payload

    )

```



**Finding**



The API version is defined in application configuration, but the live-sync URL uses the literal value `v60.0` instead of reading the configured setting.



The values currently match, so this inspection does not demonstrate a current Salesforce API failure. However, changing the configuration value would not change this hardcoded URL.



**Recommended action:** Use the configured API version in the URL and add a test using a non-default version.



---



## 3. BAC-002 - PostgreSQL-specific LeadScore query



**Assessment:** Not reproduced



The reported query expression was not found in the inspected current source files.



No source excerpt demonstrating the reported defect was available in the evidence captures.



**Recommended action:** Reassess if the specific query is located. Verify the current LeadScore query and database compatibility before making a code change.



---



## 4. BAC-003 - Reserved metadata column in stage history



**Assessment:** Not applicable to the inspected snapshot



The stage-history model referenced in the original report was not identified in the audited source snapshot.



No current model or query excerpt was available to establish the reported reserved-column issue.



**Recommended action:** Identify the current stage-history model and its database query before reassessing this finding.



---



## 5. BAC-004 - Unauthenticated HubSpot bridge endpoint



**Assessment:** Not applicable to the inspected snapshot



The reported `/bridge/run` endpoint was not found in the inspected source.



The inspected authentication implementation contains the following local HubSpot restriction:



File: `app/auth.py`



```python

def local_hubspot_disabled(who: Identity = Depends(require_admin)):

    # OAuth callbacks/webhooks need a separate, reviewed machine-authentication design.

    raise HTTPException(

        503,

        'Live HubSpot integration disabled in the local authentication demo'

    )

```



The audit report records that the HubSpot router is registered with this dependency in the inspected application setup.



**Limitation:** The evidence capture in this document does not include the corresponding `app/main.py` router-registration excerpt or a live deployment test.



**Recommended action:** Recheck the actual router registration and deployed configuration if the HubSpot integration is enabled. OAuth callbacks and webhooks require their own appropriate machine-authentication or signature-validation controls.



---



## 6. BAC-005 - Client-controlled `changed_by` value



**Assessment:** Not verified



The previously reported schema path was not identified in the inspected snapshot.



The available evidence does not establish:



- Which current route accepts the `changed_by` value.

- Which request schema defines the field.

- Whether the persisted identity comes from the authenticated user or client input.



**Recommended action:** Locate the current route, request schema and persistence logic. Verify that the server derives the audit identity from the authenticated session rather than trusting client-supplied identity.



---



## 7. BAC-006 - SQLite fixture race



**Assessment:** Not reproduced



The backend test run completed successfully:



```text

182 passed, 1 warning in 124.32s (0:02:04)

```



Exit code:



```text

0

```



**Limitation:** The available evidence does not include a dedicated concurrency test demonstrating or ruling out the reported race. A passing test run alone does not prove that concurrent database access can never produce a race condition.



**Recommended action:** Investigate if intermittent failures recur. Add a focused concurrency test if the application uses shared test database resources.



---



## 8. BAC-007 - Duplicate analytics distinct query



**Assessment:** Not reproduced



The reported duplicate query expression was not found in the inspected current source snapshot.



No finding-specific source excerpt was available to demonstrate the reported defect.



**Recommended action:** Reassess if the specific query is located. Do not modify analytics queries based only on the unverified report.



---



## 9. BAC-008 - No application-level login throttling



**Assessment:** Confirmed application-code gap

**Severity:** Medium - provisional



**Login implementation excerpt**



File: `app/auth.py`



```python

@router.post('/login')

def login(body: LoginRequest, db: Session = Depends(get_db)):

    username = body.username.strip().lower()

    password = body.password.get_secret_value()

    if len(password) > 256:

        raise unauthorized()

    user = db.scalar(select(AuthUser).where(AuthUser.username == username))

    try:

        valid = passwords.verify(user.password_hash if user else DUMMY_HASH, password)

    except (VerificationError, InvalidHashError):

        valid = False

    if not valid or not user or not user.active:

        raise unauthorized()

    return create_session(db, user)

```



**Login test-search excerpt**



```text

33:def login(client, password, username='admin'):

34:    response = client.post('/api/auth/login',json={'username':username,'password':password})

43:def test_login_and_logout(auth_client):

45:    assert client.post('/api/auth/login',json={'username':'admin','password':'incorrect'}).status_code == 401

46:    assert client.post('/api/auth/login',json={'username':'missing','password':'incorrect'}).status_code == 401

47:    h = login(client,pw)

55:    sales = login(client,pw,'sales')

56:    admin = login(client,pw)

```



**Finding**



The inspected login handler validates credentials and rejects invalid login attempts. However, the inspected implementation does not show an application-level failed-attempt counter, account lockout or login throttling mechanism.



The inspected login tests cover invalid credentials and ordinary login behavior. They do not establish protection against repeated failed login attempts.



**Limitation:** Production gateway, reverse-proxy, hosting-provider or WAF-level protections were not assessed. Therefore, this finding concerns the inspected application code, not every possible production security layer.



**Recommended action:** Check whether upstream login throttling exists. If it does not, implement and test application-level rate limiting or another appropriate failed-login protection.



---



## 10. BAC-009 - HubSpot webhook rejects query strings



**Assessment:** Handler behavior confirmed; provider impact unverified

**Severity:** Low - provisional interoperability risk



**Webhook implementation excerpt**



File: `app/api/hubspot_routes.py`



```python

@router.post('/webhooks',status_code=202)

async def webhooks(

    request: Request,

    background_tasks: BackgroundTasks

):

    ready()

    # Read exact bytes for signature; fixed registered URL avoids proxy Host spoofing.

    if request.url.query:

        raise HTTPException(400,'Unexpected query string')

    body=await request.body()

```



**Finding**



The inspected webhook handler rejects requests containing a non-empty query string with HTTP 400.



However, the available evidence does not establish that HubSpot actually sends query parameters to the registered webhook URL. No provider delivery logs or live webhook test were included.



**Recommended action:** Verify the registered webhook URL and provider delivery behavior. Preserve the existing signature-validation checks when reviewing any change.



---



## 11. BAC-010 - Admin dashboard exposes per-user lead counts



**Assessment:** Not verified



The previously reported endpoint was not identified in the inspected source location.



The available evidence does not establish whether the current admin endpoint exposes per-user lead counts or whether access is correctly restricted.



**Recommended action:** Locate the current admin analytics endpoint and verify both its authorization checks and the data returned to each user role.



---



## 12. Backend test execution evidence



**Command executed:**



```cmd

py -m pytest tests -q

```



**Captured result:**



```text

........................................................................ [ 39%]

........................................................................ [ 79%]

......................................                                   [100%]

============================== warnings summary ===============================

..\..\..\..\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\fastapi\testclient.py:1

  C:\Users\varun\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.

    from starlette.testclient import TestClient as TestClient  # noqa



-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html

182 passed, 1 warning in 124.32s (0:02:04)

```



**Exit code:**



```text

0

```



The backend test suite passed. One deprecation warning was reported for the use of `httpx` with `starlette.testclient`.



---



## 13. Evidence limitations



The following limitations apply to this audit:



1. The available captures do not contain direct source evidence for every reported finding.

2. Production gateway, reverse-proxy and WAF configurations were not assessed.

3. No live HubSpot provider delivery logs were supplied.

4. No live Salesforce or HubSpot CRM write was performed as part of this audit.

5. No performance or load test was performed.

6. No penetration test was performed.

7. The full frontend browser-automation test suite was not validated as part of the backend test result.

8. The login source capture ends partway through the `create_session()` function. The relevant login-handler excerpt is present, but the capture is not a complete copy of `app/auth.py`.

9. The evidence captures do not include dedicated source excerpts for every finding marked not reproduced or not verified.



## 14. Final audit conclusion



The available evidence supports two confirmed application-code findings:



- **BAC-001:** Salesforce API version is hardcoded in the live-sync URL instead of using the configured setting.

- **BAC-008:** No application-level login throttling mechanism was visible in the inspected login implementation.



One additional behavior was observed:



- **BAC-009:** The HubSpot webhook handler rejects non-empty query strings, but the practical provider impact has not been established.



The remaining findings are classified as not reproduced, not applicable to the inspected snapshot or not verified. They should not be represented as confirmed defects without further evidence.



The backend test run completed with **182 passed, 0 failed and 1 warning**.



**Audit status:** Evidence review completed for BAC-01. No application-code remediation is claimed in this audit document.
