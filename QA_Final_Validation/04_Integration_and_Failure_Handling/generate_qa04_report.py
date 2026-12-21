from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, Rect, String, Line, PolyLine, Circle

parser=argparse.ArgumentParser()
parser.add_argument('--output', default='QA_Final_Validation/04_Integration_and_Failure_Handling/QA_04_Integration_and_Failure_Handling_Report.pdf')
a=parser.parse_args(); out=Path(a.output)
folder=out.parent
# Require the actual final local QA evidence before generating this report.
try:
    cov=json.loads((folder/'Final_Coverage.json').read_text())['totals']
    root=ET.parse(folder/'Final_Regression.xml').getroot()
    suites=[root] if root.tag=='testsuite' else root.findall('testsuite')
    counts={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
except (OSError, ValueError, KeyError, ET.ParseError) as exc:
    raise SystemExit(f'Cannot read final evidence: {exc}')
if (counts != {'tests':461,'failures':0,'errors':0,'skipped':0}
    or round(cov['percent_covered'],2)!=87.33
    or cov['covered_lines']!=2742 or cov['num_statements']!=3046
    or cov['covered_branches']!=561 or cov['num_branches']!=736):
    raise SystemExit('Evidence differs from the documented final QA-04 results. Report not generated.')
print('Final regression evidence verified: 461 passed; 87.33% coverage.')
ink=colors.HexColor('#1E293B'); teal=colors.HexColor('#0E7490'); pale=colors.HexColor('#F1F5F9'); grey=colors.HexColor('#475569')
s=getSampleStyleSheet()
s.add(ParagraphStyle(name='BodyQA',fontName='Helvetica',fontSize=10,leading=14,textColor=ink,spaceAfter=7))
s.add(ParagraphStyle(name='HeadQA',fontName='Helvetica-Bold',fontSize=16,leading=20,textColor=teal,spaceBefore=12,spaceAfter=8))
s.add(ParagraphStyle(name='TitleQA',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=ink,spaceAfter=10))
s.add(ParagraphStyle(name='SmallQA',fontName='Helvetica',fontSize=8.5,leading=11,textColor=grey,spaceAfter=5))
s.add(ParagraphStyle(name='CellQA',fontName='Helvetica',fontSize=9,leading=12,textColor=ink))
s.add(ParagraphStyle(name='THQA',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=colors.white))
story=[]
def p(t,style='BodyQA'): story.append(Paragraph(t,s[style]))
def h(t): p(t,'HeadQA')
def table(rows,widths):
    data=[[Paragraph(str(v),s['THQA' if i==0 else 'CellQA']) for v in r] for i,r in enumerate(rows)]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),teal),('ROWBACKGROUNDS',(0,1),(-1,-1),[pale,colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,-1),(-1,-1),0.5,colors.HexColor('#CBD5E1'))]))
    story.append(t); story.append(Spacer(1,8))
def page(c,d):
    w,ht=A4; c.setStrokeColor(teal); c.setLineWidth(2); c.line(42,ht-35,w-42,ht-35)
    c.setFont('Helvetica',8); c.setFillColor(grey); c.drawString(42,ht-25,'SALESGENIE AI  /  QUALITY ASSURANCE'); c.drawRightString(w-42,ht-25,'TASK 44  |  QA-04')
    c.setStrokeColor(colors.HexColor('#CBD5E1')); c.setLineWidth(.5); c.line(42,40,w-42,40); c.drawString(42,27,'17 December 2026  |  Final local regression evidence'); c.drawRightString(w-42,27,f'Page {d.page}')
p('Integration and failure handling','SmallQA'); p('QA-04: Integration and Failure Handling','TitleQA')
p('Task 44 | SalesGenie AI | 17 December 2026 | Final regression completed; review and merge pending','SmallQA')
p('Objective: add integration tests for CRM failure, bulk import and AI fallback, and extend recovery validation for account initialization, OAuth, synchronization workers and ML artifacts.')
h('1. Executive summary')
p('All 461 automated tests passed in 44.41 seconds. The eleven new batches contributed 188 passing tests. Combined statement and branch coverage increased from 69.17% to 87.33% (+18.16 percentage points), exceeding the mandatory 85% threshold by 2.33 points. The last recorded Git status before the final rerun showed only untracked QA artifacts and test files.')
table([['Metric','Baseline','Final'],['Regression tests passed','273','461'],['Failed tests','0','0'],['Statement coverage','2,233 / 3,046 (73.31%)','2,742 / 3,046 (90.02%)'],['Branch coverage','383 / 736 (52.04%)','561 / 736 (76.22%)'],['Combined coverage','69.17%','87.33%']],[177,167,167])
h('2. Coverage progression')
vals=[69.17,70.10,71.92,73.22,73.82,74.59,75.54,75.57,80.99,81.33,84.16,87.33]
d=Drawing(510,154); x0=35; y0=22; ww=457; hh=110
for v in [65,70,75,80,85,90]:
    yy=y0+(v-65)/25*hh; d.add(Line(x0,yy,x0+ww,yy,strokeColor=colors.HexColor('#D5DEE7'),strokeWidth=.6)); d.add(String(0,yy-3,str(v)+'%',fontSize=8,fillColor=grey))
pts=[]
for i,v in enumerate(vals):
    x=x0+ww*i/11; y=y0+(v-65)/25*hh; pts.append((x,y)); d.add(String(x,7,'Base' if i==0 else str(i),fontSize=8,fillColor=grey,textAnchor='middle'))
d.add(PolyLine(pts,strokeColor=teal,strokeWidth=2))
for x,y in pts:d.add(Circle(x,y,3,fillColor=teal,strokeColor=teal))
d.add(String(pts[0][0]+4,pts[0][1]+9,'69.17%',fontSize=9,fillColor=ink)); d.add(String(pts[-1][0],pts[-1][1]+9,'87.33%',fontSize=9,fillColor=ink,textAnchor='end')); story.append(d)
p('Scope: app/ and frontend.components, branch coverage enabled. The recorded command does not specify additional coverage exclusions. The 75%, 80% and mandatory 85% checkpoints were achieved. The final regression enforced --cov-fail-under=85 and passed by 2.33 percentage points.','SmallQA')
story.append(PageBreak())
h('3. Test execution and scenario evidence')
table([['Batch / test area','Passed','Verified behavior'],['1. CRM provider failures','19','Mocked HTTP failures, timeouts, missing credentials and live-write confirmation guards.'],['2. Module 5 API','16','Activity/stage dry runs, audit logs, sequential duplicate rejection and invalid lead/mapping handling.'],['3. HubSpot client','20','Token refresh, retry limits, HTTP errors, pagination and upsert validation.'],['4. HubSpot OAuth','17','Portal/scope validation, encrypted token storage, refresh and rollback.'],['5. Account initialization','17','Username/password boundaries, hashing, roles and duplicate rejection.'],['6. CSV and database','20','Invalid CSV, upload size, required fields, uniqueness and transaction recovery.'],['7. Sync worker','15','Retry scheduling, permanent failures, retry exhaustion and preservation of pending edits.'],['8. Lead bridge','21','Baseline protection, inbound/outbound edits, historical exclusions and conflict handling.'],['9. AI, ML and bulk import','11','Mock AI fallback, invalid training input, missing/corrupt metrics and 503-row CSV recovery.'],['10. Frontend failures','20','Logout recovery, Google sign-in, session and cookie failures, API response validation.'],['11. HubSpot frontend panel','12','Access checks, HTTP errors, timeouts, incomplete pagination, confirmation and import safeguards.'],['Total','188','All targeted tests and final combined regression passed.']],[151,57,303])
h('4. Bulk import and AI fallback')
p('The 503-row CSV test inserted 501 valid records and rejected two rows (one invalid email and one duplicate). Valid records continued to be imported after invalid rows. AI tests verified fenced JSON parsing, invalid field types, simulated timeouts and HTTP 503 fallback. ML tests verified rejected incomplete or unsuitable training data and safe fallback when evaluation artifacts were missing or invalid.')
p('All external provider calls were simulated. Database recovery tests used temporary SQLite databases; the optional bridge used separate temporary local and CRM databases. No live CRM account or production database was used.','SmallQA')
story.append(PageBreak())
h('5. Component coverage and original gap audit')
table([['Component','Final combined coverage'],['Account initialization / conversation service / ML evaluation / lead API','100% each'],['HubSpot client','98.77%'],['Lead service / input validation','98.39% / 97.56%'],['HubSpot OAuth / Module 5 API','94.74% / 93.75%'],['ML training','86.54%'],['HubSpot sync service / lead bridge','81.03% / 78.24%'],['Sync worker','68.33%'],['Session authentication / Google sign-in / browser login','100% each'],['Frontend API / HubSpot live panel','90.08% / 57.69%'],['Frontend style / HubSpot API routes','83.33% / 56.16%']],[375,136])
p('GAP-05, 06, 07, 08, 09, 10, 11 and 19: targeted scenarios extended; remaining paths are not certified as fully tested. GAP-04 account seed was also covered. GAP-16: normal imports resolve to app/schemas/__init__.py and app/services/__init__.py; standalone files are likely legacy, not conclusively unused. Both remain in coverage (74 statements and 12 branches uncovered).')
h('6. Open findings and limitations')
p('<b>Deferred CRM response validation:</b> prior mocked probes showed malformed Salesforce success flags and object-shaped IDs may be accepted, a malformed HubSpot result may raise AttributeError, and whitespace-only IDs may be accepted. These four findings remain open; no backend fix is included in this QA branch. Revalidate with the backend owner before live use.')
p('Live CRM writes, external OAuth behavior, simultaneous production workers, real-world ML accuracy and PostgreSQL recovery are not established by this local suite. Worker lifecycle/locking and optional integration route paths remain partly uncovered. The HubSpot frontend panel and API routes retain coverage gaps; session authentication, Google sign-in and browser login reached 100% measured coverage. This does not establish end-to-end browser behavior; browser testing and Docker staging regression belong to Task 49. Coverage is not a defect-free or production-readiness guarantee.')
h('7. Evidence and handoff')
p('Branch: feature/qa-04-failure-testing; source baseline: ab21393. Evidence directory: QA_Final_Validation/04_Integration_and_Failure_Handling/. Files: Baseline_Coverage.json, Final_Coverage.json, Final_Regression.txt, Final_Regression.xml. Eleven new tests/test_qa04_*.py files accompany the evidence. HTML coverage was generated locally in /tmp/qa04-final-coverage.')
p('Result: PASS - planned local Task 44 regression and failure-handling tests passed, including the mandatory 85% combined coverage gate. Final review, commit, push and merge remain pending. Next: Task 49 Docker staging regression and UAT round 2 with new users.','BodyQA')
SimpleDocTemplate(str(out),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=49,bottomMargin=49,title='QA-04 Integration and Failure Handling Report',author='SalesGenie AI QA').build(story,onFirstPage=page,onLaterPages=page)
print(f'Report generated: {out.resolve()}')
