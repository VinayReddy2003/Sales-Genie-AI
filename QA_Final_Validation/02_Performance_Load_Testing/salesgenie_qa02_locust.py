"""Run from the SalesGenie repository root with Python and Locust installed.
Uses fresh migrated SQLite databases, disposable QA users, and loopback HTTP.
Run: python QA_Final_Validation/02_Performance_Load_Testing/salesgenie_qa02_locust.py
"""
import os
import sys
import json
import csv
import time
import secrets
import socket
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

if __name__ != '__main__':
    from locust import HttpUser, task, between
    from locust.exception import StopUser

    class SalesGenieUser(HttpUser):
        wait_time = between(0.5, 1.5)

        def on_start(self):
            with self.client.post('/api/auth/login', name='POST Login', json={
                'username': 'qa_load_admin', 'password': os.environ['SG_LOAD_QA_PASSWORD']
            }, catch_response=True) as response:
                try:
                    assert response.status_code == 200
                    token = response.json()['access_token']
                    assert token
                except (AssertionError, ValueError, KeyError, TypeError):
                    response.failure('QA login failed')
                    raise StopUser()
            self.client.headers.update({'Authorization': 'Bearer ' + token})

        def checked(self, method, path, name, status, validate=lambda body: True, **kwargs):
            with self.client.request(method, path, name=name, catch_response=True, timeout=30, **kwargs) as response:
                if response.status_code != status:
                    response.failure(f'Expected HTTP {status}; received {response.status_code}')
                    return None
                try:
                    body = response.json()
                    if not validate(body):
                        response.failure('Response content validation failed')
                        return None
                    return body
                except (ValueError, KeyError, TypeError, AttributeError):
                    response.failure('Invalid response JSON or missing fields')
                    return None

        @task(3)
        def lead_workflow(self):
            suffix = secrets.token_hex(8)
            lead = self.checked('POST', '/api/leads', 'POST Create lead', 201,
                lambda b: isinstance(b.get('lead_id'), int), json={
                    'company_name': 'Load QA ' + suffix, 'industry': 'Technology',
                    'email': f'qa-{suffix}@example.org', 'contact_name': 'Synthetic QA',
                    'company_size': '11-50', 'lead_status': 'Qualified', 'engagement_score': 65
                })
            if lead is None:
                return
            lid = lead['lead_id']
            if self.checked('POST', f'/api/intelligence/{lid}/analyze', 'POST Lead intelligence', 201,
                            lambda b: isinstance(b, dict)) is None:
                return
            if self.checked('POST', f'/api/scoring/{lid}/score', 'POST Lead scoring (ML)', 201,
                            lambda b: b.get('prediction_mode') == 'demo_ml' and 0 <= b['conversion_probability'] <= 1) is None:
                return
            if self.checked('GET', f'/api/scoring/{lid}', 'GET Latest score', 200,
                            lambda b: b.get('prediction_mode') == 'demo_ml' and 0 <= b['conversion_probability'] <= 1) is None:
                return
            self.checked('POST', '/api/outreach/generate', 'POST Mock outreach', 201,
                lambda b: b.get('is_mock') is True and bool(b.get('email_content')), json={
                    'lead_id': lid, 'tone': 'Professional', 'communication_goal': 'Introduction', 'email_length': 'Medium'
                })

        @task(1)
        def list_leads(self):
            self.checked('GET', '/api/leads', 'GET Lead list', 200,
                         lambda b: isinstance(b.get('items'), list), params={'page_size': 20})


def main():
    import requests
    root = Path.cwd().resolve()
    script = Path(__file__).resolve()
    if not (root / 'app/main.py').is_file() or not (root / 'alembic.ini').is_file():
        raise SystemExit('Run from the SalesGenie repository root.')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.run(['git','diff','--quiet','HEAD','--','app','frontend','migrations','data','requirements.txt','requirements-hubspot.txt']).returncode != 0:
        raise SystemExit('Tracked application changes detected. Review before benchmarking.')
    model = root / 'artifacts/conversion_model.joblib'
    metrics = root / 'artifacts/model_metrics.json'
    if not model.is_file() or not metrics.is_file():
        raise SystemExit('ML artifacts missing. Run python -m app.ml.train first.')
    report = root / 'QA_Final_Validation/02_Performance_Load_Testing' / datetime.now(timezone.utc).strftime('Run_%Y%m%d_%H%M%S_UTC')
    report.mkdir(parents=True, exist_ok=False)
    summaries = []
    seed = '''import os
from app.auth import passwords
from app.auth_models import AuthUser
from app.database import SessionLocal, get_engine
with SessionLocal(bind=get_engine()) as db:
    db.add(AuthUser(username='qa_load_admin', password_hash=passwords.hash(os.environ['SG_LOAD_QA_PASSWORD']), role='admin', active=True))
    db.commit()
'''
    for users in (10, 25, 50):
        duration = 120 + users // 5
        out = report / f'{users}_Users'
        out.mkdir()
        with tempfile.TemporaryDirectory(prefix='sg-locust-') as temp:
            env = os.environ.copy()
            env.update(DATABASE_URL=f'sqlite:///{temp}/load.db', HUBSPOT_DATABASE_URL=f'sqlite:///{temp}/hubspot.db',
                       SALESGENIE_JWT_SECRET=secrets.token_hex(32), SG_LOAD_QA_PASSWORD=secrets.token_urlsafe(24),
                       MODEL_PATH=str(model), METRICS_PATH=str(metrics), LLM_PROVIDER='mock', LLM_API_KEY='',
                       GROQ_API_KEY='', CRM_LIVE_SYNC_ENABLED='false', CRM_ADMIN_KEY=secrets.token_hex(24),
                       SALESFORCE_ACCESS_TOKEN='', HUBSPOT_ACCESS_TOKEN='', HUBSPOT_CLIENT_ID='', HUBSPOT_CLIENT_SECRET='',
                       HUBSPOT_ENABLED='false', GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='')
            subprocess.run([sys.executable,'-m','alembic','upgrade','head'], env=env, check=True)
            subprocess.run([sys.executable,'-c',seed], env=env, check=True)
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0))
                port = sock.getsockname()[1]
            base = f'http://127.0.0.1:{port}'
            with (out/'Backend.log').open('w') as log:
                server = subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],env=env,stdout=log,stderr=subprocess.STDOUT)
                try:
                    for _ in range(120):
                        if server.poll() is not None:
                            raise RuntimeError('Backend exited; inspect Backend.log')
                        try:
                            if requests.get(base+'/health',timeout=1).status_code == 200:
                                break
                        except requests.RequestException:
                            pass
                        time.sleep(0.25)
                    else:
                        raise RuntimeError('Backend did not become healthy')
                    with requests.Session() as pre:
                        pre.trust_env = False
                        r = pre.post(base+'/api/auth/login',json={'username':'qa_load_admin','password':env['SG_LOAD_QA_PASSWORD']},timeout=10)
                        r.raise_for_status()
                        pre.headers['Authorization'] = 'Bearer '+r.json()['access_token']
                        r = pre.get(base+'/api/scoring/model/status', timeout=10)
                        r.raise_for_status()
                        if r.json().get('mode') != 'demo_ml':
                            raise RuntimeError('ML model unavailable during preflight')
                        r = pre.post(base+'/api/leads', json={'company_name':'QA warmup', 'industry':'Technology','email':'warmup@example.org','engagement_score':65}, timeout=10)
                        r.raise_for_status()
                        lid = r.json()['lead_id']
                        r = pre.post(base+f'/api/intelligence/{lid}/analyze', timeout=10); r.raise_for_status()
                        r = pre.post(base+f'/api/scoring/{lid}/score', timeout=30); r.raise_for_status()
                        if r.json().get('prediction_mode') != 'demo_ml':
                            raise RuntimeError('Actual ML inference failed during warm-up')
                        pre.post(base+'/api/auth/logout', timeout=10).raise_for_status()
                    print(f'\n=== {users} concurrent users | {duration} seconds including ramp-up ===',flush=True)
                    result = subprocess.run([sys.executable,'-m','locust','-f',str(script),'--headless','--host',base,
                        '-u',str(users),'-r','5','-t',f'{duration}s','--stop-timeout','15','--only-summary','--exit-code-on-error','1',
                        '--csv',str(out/'Locust'),'--csv-full-history','--html',str(out/'Locust_Report.html')],env=env)
                    stats = out/'Locust_stats.csv'
                    if not stats.is_file():
                        raise RuntimeError('Locust did not produce statistics; inspect terminal output.')
                    with stats.open(newline='') as f:
                        rows = list(csv.DictReader(f))
                    aggregate = next((r for r in rows if r.get('Name') == 'Aggregated'), None)
                    if aggregate is None:
                        raise RuntimeError('Aggregate Locust statistics missing')
                    summaries.append({'users':users,'run_seconds':duration,'spawn_rate':5,'exit_code':result.returncode,'aggregate':aggregate})
                    (report/'Load_Summary.json').write_text(json.dumps({'commit':commit,'mode':'demo_ml','mock_outreach':True,
                         'method':'Authenticated loopback HTTP; fresh SQLite per run; one warmup excluded; login included in Locust statistics; 120s target sustained load plus planned ramp-up; up to 15s graceful stop; no live CRM',
                         'runs':summaries},indent=2))
                finally:
                    if server.poll() is None:
                        server.terminate()
                        try: server.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            server.kill(); server.wait()
    print('\n=== Load summary ===')
    for run in summaries:
        a=run['aggregate']
        print(f"{run['users']} users: requests={a.get('Request Count')}, failures={a.get('Failure Count')}, average={a.get('Average Response Time')} ms, p95={a.get('95%')} ms, RPS={a.get('Requests/s')}, exit={run['exit_code']}")
    print('Evidence folder:', report)
    if any(r['exit_code'] != 0 for r in summaries):
        raise SystemExit('One or more load scenarios reported errors. Review the saved evidence.')

if __name__ == '__main__':
    main()
