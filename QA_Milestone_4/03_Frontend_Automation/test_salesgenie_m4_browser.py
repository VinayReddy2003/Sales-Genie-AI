"""Browser QA for SalesGenie integrated build; run from the repository root."""
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests
from playwright.sync_api import expect

ROOT = Path.cwd()
REPORT = Path(os.environ.get('SALESGENIE_QA_REPORT_DIR', str(ROOT.parent / 'M4_Final_QA_Reports'))).resolve()


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def wait_ready(url, proc, logfile):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f'Server stopped; see {logfile}')
        try:
            if requests.get(url, timeout=2).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(.3)
    raise RuntimeError(f'Server not ready; see {logfile}')


@pytest.fixture(scope='session')
def system(tmp_path_factory):
    assert (ROOT / 'frontend/Home.py').is_file(), 'Run from the integrated project root.'
    REPORT.mkdir(parents=True, exist_ok=True)
    directory = tmp_path_factory.mktemp('salesgenie-browser')
    password = secrets.token_urlsafe(24)
    api_port, ui_port = free_port(), free_port()
    while api_port == ui_port:
        ui_port = free_port()
    api = f'http://127.0.0.1:{api_port}'
    ui = f'http://127.0.0.1:{ui_port}'
    env = dict(os.environ, DATABASE_URL=f'sqlite:///{directory / "qa.db"}',
               HUBSPOT_DATABASE_URL=f'sqlite:///{directory / "hubspot.db"}',
               SALESGENIE_JWT_SECRET=secrets.token_hex(32), LLM_PROVIDER='mock',
               LLM_API_KEY='', GROQ_API_KEY='', CRM_LIVE_SYNC_ENABLED='false',
               SALESFORCE_ACCESS_TOKEN='', HUBSPOT_ACCESS_TOKEN='',
               HUBSPOT_CLIENT_ID='', HUBSPOT_CLIENT_SECRET='', CRM_ADMIN_KEY='',
               SALES_API_URL=api, QA_TEMP_PASSWORD=password)
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], env=env, check=True)
    subprocess.run([sys.executable, '-c', '''import os
from app.database import SessionLocal, get_engine
from app.auth import passwords
from app.auth_models import AuthUser
with SessionLocal(bind=get_engine()) as db:
    db.add(AuthUser(username='qa_admin', password_hash=passwords.hash(os.environ['QA_TEMP_PASSWORD']), role='admin', active=True))
    db.commit()
'''], env=env, check=True)
    env.pop('QA_TEMP_PASSWORD')
    procs = []
    try:
        for name, args, health in [
            ('Browser_Backend', ['-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(api_port)], api+'/health'),
            ('Browser_Frontend', ['-m','streamlit','run','frontend/Home.py','--server.address','127.0.0.1','--server.port',str(ui_port),'--server.headless','true','--browser.gatherUsageStats','false'], ui+'/_stcore/health')]:
            log = REPORT / f'{name}.log'
            with log.open('w') as f:
                proc = subprocess.Popen([sys.executable, *args], env=env, stdout=f, stderr=subprocess.STDOUT)
            procs.append(proc)
            wait_ready(health, proc, log)
        yield {'api':api, 'ui':ui, 'password':password}
    finally:
        for proc in reversed(procs):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def login(page, system):
    page.goto(system['ui'])
    expect(page.get_by_text('Welcome back', exact=True)).to_be_visible(timeout=30000)
    page.get_by_label('Username', exact=True).fill('qa_admin')
    page.get_by_label('Password', exact=True).fill(system['password'])
    page.get_by_role('button', name='Sign in', exact=True).click()
    expect(page.get_by_text('Your lead directory', exact=True)).to_be_visible(timeout=30000)


def navigate(page, label, heading):
    sidebar = page.get_by_test_id('stSidebar')
    sidebar.get_by_text(label, exact=True).click()
    expect(page.get_by_role('heading', name=heading, exact=True)).to_be_visible(timeout=30000)


def auth_header(system):
    r = requests.post(system['api']+'/api/auth/login', json={'username':'qa_admin','password':system['password']}, timeout=10)
    r.raise_for_status()
    return {'Authorization':'Bearer '+r.json()['access_token']}


def test_invalid_login(page, system):
    page.goto(system['ui'])
    expect(page.get_by_text('Welcome back', exact=True)).to_be_visible(timeout=30000)
    page.get_by_label('Username', exact=True).fill('qa_admin')
    page.get_by_label('Password', exact=True).fill('incorrect-password')
    page.get_by_role('button', name='Sign in', exact=True).click()
    expect(page.get_by_text('Invalid username or password.', exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text('Your lead directory', exact=True)).to_have_count(0)


def test_browser_end_to_end(page, system):
    login(page, system)
    name = 'QA Northstar ' + secrets.token_hex(4)
    page.get_by_role('tab', name='Add lead', exact=True).click()
    form = page.get_by_test_id('stForm').filter(has=page.get_by_placeholder('Example: Northstar Retail'))
    form.get_by_placeholder('Example: Northstar Retail').fill(name)
    form.get_by_label('Contact name', exact=True).fill('QA Contact')
    form.get_by_label('Industry', exact=True).fill('Technology')
    form.get_by_label('Email address', exact=True).fill('qa@example.org')
    form.get_by_role('button', name='Add prospect', exact=True).click()
    h = auth_header(system)
    leads = None
    for _ in range(40):
        response = requests.get(system['api']+'/api/leads', headers=h, params={'search':name}, timeout=10)
        response.raise_for_status()
        leads = response.json()['items']
        if leads:
            break
        time.sleep(.25)
    assert len(leads) == 1 and leads[0]['company_name'] == name
    lid = leads[0]['lead_id']
    navigate(page, 'Lead Intelligence', 'Lead Intelligence')
    page.get_by_role('button', name='Analyze lead', exact=True).click()
    expect(page.get_by_text('Company snapshot', exact=True)).to_be_visible(timeout=30000)
    navigate(page, 'Lead Scoring', 'Lead Scoring & Recommendations')
    page.get_by_role('button', name='Calculate score', exact=True).click()
    expect(page.get_by_text('Recommended next action', exact=True)).to_be_visible(timeout=30000)
    score = requests.get(system['api']+f'/api/scoring/{lid}', headers=h, timeout=10)
    score.raise_for_status()
    assert 0 <= score.json()['conversion_probability'] <= 1
    page.screenshot(path=str(REPORT/'Browser_Lead_Scoring.png'), full_page=True)
    navigate(page, 'AI Outreach', 'Compose a personalized draft')
    page.get_by_role('button', name='Generate email draft', exact=True).click()
    expect(page.get_by_text('Generated draft', exact=True)).to_be_visible(timeout=30000)
    drafts = requests.get(system['api']+f'/api/outreach/leads/{lid}/drafts', headers=h, timeout=10)
    drafts.raise_for_status()
    assert drafts.json() and drafts.json()[0]['is_mock'] is True
    navigate(page, 'CRM', 'Summarize a sales conversation')
    navigate(page, 'Dashboard', 'Sales performance overview')
    page.get_by_role('tab', name='Overview', exact=True).click()
    expect(page.get_by_text('Lead status distribution', exact=True)).to_be_visible(timeout=30000)

    page.get_by_role('tab', name='Pipeline', exact=True).click()
    expect(page.get_by_text('Cumulative lead growth', exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text('Kanban sales pipeline', exact=True)).to_be_visible(timeout=30000)

    page.get_by_role('tab', name='AI & Activity', exact=True).click()
    expect(page.get_by_text('Lead prioritization', exact=True)).to_be_visible(timeout=30000)

    page.get_by_role('tab', name='Lead Details', exact=True).click()
    expect(page.get_by_role('button', name='Download displayed lead overview (CSV)', exact=True)).to_be_visible(timeout=30000)

    page.get_by_role('tab', name='Overview', exact=True).click()
    page.screenshot(path=str(REPORT/'Browser_Dashboard.png'), full_page=True)


def test_logout_and_protected_page(page, system):
    login(page, system)
    page.get_by_test_id('stSidebar').get_by_text('Dashboard', exact=True).click()
    expect(page.get_by_text('SalesGenie AI · Sales Dashboard', exact=True)).to_be_visible(timeout=30000)
    protected_url = page.url
    page.get_by_role('button', name='Sign Out', exact=True).click()
    expect(page.get_by_text('Welcome back', exact=True)).to_be_visible(timeout=30000)
    page.goto(protected_url)
    expect(page.get_by_text('Welcome back', exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text('Sales performance overview', exact=True)).to_have_count(0)
