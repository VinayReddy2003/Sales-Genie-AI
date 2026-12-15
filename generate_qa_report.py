import json, csv, xml.etree.ElementTree as ET
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
p=Path('QA_Final_Validation/01_Gap_Audit')
data=json.loads((p/'coverage.json').read_text()); t=data['totals']
root=ET.parse(p/'regression.xml').getroot(); cases=list(root.iter('testcase'))
n=len(cases); fail=sum(c.find('failure') is not None for c in cases); err=sum(c.find('error') is not None for c in cases); skip=sum(c.find('skipped') is not None for c in cases); passed=n-fail-err-skip
s=getSampleStyleSheet(); s['Title'].textColor=colors.HexColor('#12354B'); s['Heading2'].textColor=colors.HexColor('#126D80')
rows=[]
for name, f in data['files'].items():
 a=f['summary'];
 if a['num_statements'] and (a['missing_lines'] or a.get('missing_branches',0)):
  rows.append((name,a['missing_lines'],a.get('missing_branches',0),a['percent_covered'],','.join(map(str,f.get('missing_lines',[])))))
rows.sort(key=lambda r:-r[1]-r[2])
with (p/'Coverage_Gap_List.csv').open('w',newline='') as f:
 w=csv.writer(f); w.writerow(['File','Missing statements','Missing branches','Combined coverage %','Missing line numbers']); w.writerows(rows)
metrics=[('Tests executed',n),('Passed',passed),('Failed / errors',f'{fail} / {err}'),('Skipped',skip),('Statement coverage',f"{t['percent_statements_covered']:.2f}%"),('Branch coverage',f"{t['percent_branches_covered']:.2f}%"),('Combined coverage',f"{t['percent_covered']:.2f}%"),('Missing statements',t['missing_lines']),('Missing branches',t['missing_branches'])]
def table(rows,widths):
 a=Table(rows,colWidths=widths,repeatRows=1); a.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#12354B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#EFF5F7'),colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7)])); return a
story=[Paragraph('SALESGENIE AI | QUALITY ASSURANCE',s['Heading2']),Paragraph('Regression and Coverage Gap Report',s['Title']),Paragraph('QA-01 / Backend regression baseline',s['Normal']),Spacer(1,16),table([['Metric','Result']]+[[str(k),str(v)] for k,v in metrics],[300,190]),Spacer(1,16),Paragraph('Scope and interpretation',s['Heading2']),Paragraph('Results are extracted from local pytest JUnit XML and coverage JSON. Combined coverage includes statements and branches. Browser execution, Docker staging, live CRM and UAT are not established by this report. Coverage gaps are not confirmed defects.',s['BodyText']),Paragraph('Recommended next actions',s['Heading2']),Paragraph('Review worker and CRM failure paths, authentication and authorization boundaries, input validation and AI fallback. Confirm whether zero-coverage legacy files are active before adding tests. Review missing lines against existing test cases before implementing new scenarios.',s['BodyText']),PageBreak(),Paragraph('Coverage gap inventory',s['Title']),Paragraph('Sorted by total missing statements and branches. Full line numbers are available in Coverage_Gap_List.csv.',s['BodyText']),Spacer(1,8)]
story.append(table([['Source file','Missed lines','Missed branches','Coverage']]+[[Paragraph(escape(r[0]),s['Normal']),str(r[1]),str(r[2]),f'{r[3]:.1f}%'] for r in rows],[280,70,75,65]))
def footer(c,d):
 c.setFont('Helvetica',9); c.setFillColor(colors.HexColor('#526575')); c.drawString(52,30,'SalesGenie AI | QA-01'); c.drawRightString(543,30,str(d.page))
SimpleDocTemplate(str(p/'QA_01_Regression_and_Coverage_Gap_Report.pdf'),pagesize=A4,leftMargin=52,rightMargin=52,topMargin=45,bottomMargin=48).build(story,onFirstPage=footer,onLaterPages=footer)
(p/'README.md').write_text('# QA-01 — Regression and coverage gap audit\n\nLocal backend regression baseline.\n\n| Metric | Result |\n|---|---:|\n'+''.join(f'| {k} | {v} |\n' for k,v in metrics)+'\n[PDF report](QA_01_Regression_and_Coverage_Gap_Report.pdf) · [Coverage gap list](Coverage_Gap_List.csv)\n\nBrowser, Docker staging and UAT results are outside this baseline. Review uncovered paths before classifying defects.\n',encoding='utf-8')
print('Generated PDF, README and coverage gap CSV in',p)
