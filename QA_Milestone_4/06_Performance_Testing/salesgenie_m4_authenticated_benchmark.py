"""Sequential authenticated local API benchmark. Run from SalesGenie repo root."""
import csv
import json
import math
import os
from pathlib import Path
import secrets
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path.cwd()
assert (ROOT / 'app/auth.py').is_file(), 'Run from the authenticated project root.'
assert (ROOT / 'alembic.ini').is_file()
N = int(sys.argv[1])
assert N in (10, 100)
OUT = ROOT / 'QA_Milestone_4/06_Performance_Testing'
OUT.mkdir(parents=True, exist_ok=True)
rows, workflows = [], []
commit = subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()

with tempfile.TemporaryDirectory(prefix='salesgenie-bench-') as tmp:
    os.environ.update({
        'DATABASE_URL': f'sqlite:///{tmp}/benchmark.db',
        'HUBSPOT_DATABASE_URL': f'sqlite:///{tmp}/hubspot.db',
        'SALESGENIE_JWT_SECRET': secrets.token_hex(32),
        'LLM_PROVIDER': 'mock', 'LLM_API_KEY': '', 'GROQ_API_KEY': '',
        'CRM_LIVE_SYNC_ENABLED': 'false', 'CRM_ADMIN_KEY': '',
        'SALESFORCE_ACCESS_TOKEN': '', 'HUBSPOT_ACCESS_TOKEN': '',
        'HUBSPOT_CLIENT_ID': '', 'HUBSPOT_CLIENT_SECRET': '',
    })
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], check=True)
    sys.path.insert(0, str(ROOT))
    from fastapi.testclient import TestClient
    from app.main import app
    from app.database import SessionLocal, get_engine
    from app.auth import passwords
    from app.auth_models import AuthUser

    password = secrets.token_urlsafe(24)
    with SessionLocal(bind=get_engine()) as db:
        db.add(AuthUser(username='benchmark_admin', password_hash=passwords.hash(password), role='admin', active=True))
        db.commit()

    with TestClient(app) as client:
        response = client.post('/api/auth/login', json={'username':'benchmark_admin','password':password})
        assert response.status_code == 200, 'Temporary QA login failed'
        client.headers.update({'Authorization': 'Bearer ' + response.json()['access_token']})
        assert client.get('/api/auth/me').status_code == 200
        assert client.get('/api/leads').json()['total'] == 0

        def measured(name, method, path, expected, lead_no, record, payload=None):
            start = time.perf_counter()
            response = client.request(method, path, **({'json':payload} if payload is not None else {}))
            elapsed = (time.perf_counter() - start) * 1000
            mode = ''
            valid = response.status_code == expected
            body = response.json() if response.content else None
            if valid and name == 'Create lead':
                valid = isinstance(body, dict) and isinstance(body.get('lead_id'), int)
            if valid and name in ('Lead scoring', 'Latest score'):
                mode = body.get('prediction_mode', '')
                prob = body.get('conversion_probability')
                valid = isinstance(prob, (float,int)) and math.isfinite(prob) and 0 <= prob <= 1
            if record:
                rows.append({'lead_no': lead_no, 'endpoint':name, 'method':method, 'status':response.status_code,
                             'expected_status':expected, 'elapsed_ms':round(elapsed,4), 'passed':bool(valid), 'prediction_mode':mode})
            if not valid:
                raise RuntimeError(f'{name} failed for lead {lead_no}: HTTP {response.status_code}, expected {expected}')
            return body

        def workflow(i, record=True):
            start = time.perf_counter()
            payload = {'company_name':f'QA Performance Lead {i:03d}', 'email':f'qa-perf-{i}@example.org',
                       'industry':['Technology','Retail','Healthcare','Manufacturing'][i%4],
                       'company_size':'11-50','lead_status':'Qualified','engagement_score':20+i%81}
            lid = measured('Create lead','POST','/api/leads',201,i,record,payload)['lead_id']
            measured('Lead intelligence','POST',f'/api/intelligence/{lid}/analyze',201,i,record)
            measured('Lead scoring','POST',f'/api/scoring/{lid}/score',201,i,record)
            measured('Latest score','GET',f'/api/scoring/{lid}',200,i,record)
            if record:
                workflows.append({'lead_no':i,'lead_id':lid,'workflow_ms':round((time.perf_counter()-start)*1000,4)})
            return lid

        warm_id = workflow(0, False)
        assert client.delete(f'/api/leads/{warm_id}').status_code == 204
        error = None
        start = time.perf_counter()
        try:
            for i in range(1,N+1):
                workflow(i)
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'
        batch_ms = (time.perf_counter()-start)*1000
        count = client.get('/api/leads',params={'page_size':100}).json()['total']
        client.post('/api/auth/logout')

    get_engine().dispose()


def stats(values):
    if not values:
        return {}
    ordered = sorted(values)
    # Nearest-rank empirical percentile.
    return {'count':len(values),'average_ms':round(statistics.mean(values),4),
            'median_ms':round(statistics.median(values),4),'p95_ms':round(ordered[math.ceil(.95*len(values))-1],4),
            'min_ms':round(min(values),4),'max_ms':round(max(values),4)}

prefix = OUT / f'Authenticated_{N}_Leads'
for suffix, data, fields in [('_Individual.csv',rows,['lead_no','endpoint','method','status','expected_status','elapsed_ms','passed','prediction_mode']),
                             ('_Workflows.csv',workflows,['lead_no','lead_id','workflow_ms'])]:
    with Path(str(prefix)+suffix).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(data)
endpoint_stats = {name:stats([r['elapsed_ms'] for r in rows if r['endpoint']==name and r['passed']]) for name in ['Create lead','Lead intelligence','Lead scoring','Latest score']}
summary = {'commit':commit,'method':'Sequential FastAPI TestClient; authenticated requests; fresh migrated SQLite database; one excluded warm-up workflow; no network transport or concurrent load',
           'target_leads':N,'stored_leads':count,'expected_requests':N*4,'executed_requests':len(rows),
           'passed_requests':sum(r['passed'] for r in rows),'failed_requests':sum(not r['passed'] for r in rows),
           'batch_ms':round(batch_ms,4),'overall':stats([r['elapsed_ms'] for r in rows if r['passed']]),
           'workflow':stats([r['workflow_ms'] for r in workflows]),'endpoints':endpoint_stats,
           'prediction_modes':sorted({r['prediction_mode'] for r in rows if r['prediction_mode']}),'error':error,
           'target_ms':5,'successful_calls_over_5ms':sum(r['passed'] and r['elapsed_ms']>5 for r in rows)}
Path(str(prefix)+'_Summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
print('Evidence saved in:',OUT)
assert not error and count==N and len(rows)==N*4 and all(r['passed'] for r in rows), 'Benchmark incomplete or failed; inspect report.'
