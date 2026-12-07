"""Standalone, read-only presentation dashboard for SalesGenie AI."""
import os
import pandas as pd
import requests
import streamlit as st
import altair as alt

BASE = os.getenv('SALES_API_URL', 'http://127.0.0.1:8000').rstrip('/')
# Restrict this presentation utility to the local backend.
from urllib.parse import urlparse
if urlparse(BASE).hostname not in ('127.0.0.1', 'localhost', '::1'):
    st.error('Use a local backend URL for this read-only dashboard.'); st.stop()

st.title('SalesGenie AI · Sales Dashboard')
st.caption('Intelligent sales pipeline | Local demonstration data | Read-only overview')
with st.sidebar:
    st.header('Dashboard controls')
    st.caption(f'Backend: {BASE}')
    st.button('Refresh data', type='primary', use_container_width=True)
    st.caption('Only GET requests are used. No CRM writes or emails are sent.')

errors = []
def get(path, params=None, allow_missing=False):
    try:
        response = requests.get(BASE + path, params=params, timeout=5)
        if allow_missing and response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        errors.append(f'{path}: {exc}')
        return None

health = get('/health')
if not isinstance(health, dict) or health.get('status') != 'ok':
    st.error('Backend health check failed. Start the SalesGenie backend at the configured URL and refresh.'); st.stop()
st.success('Connected to local SalesGenie backend')
first = get('/api/leads', {'page': 1, 'page_size': 100})
if not isinstance(first, dict) or not isinstance(first.get('items'), list):
    st.error('Unable to retrieve lead records.'); st.stop()
leads = first['items']; total = int(first.get('total', len(leads)))
# Avoid large numbers of calls in a presentation; clearly label any truncation.
if total > len(leads):
    st.warning(f'Showing the first {len(leads)} of {total} leads returned by the API.')
if not leads:
    st.info('No leads yet. Create leads in the SalesGenie application and refresh.'); st.stop()
spec = get('/openapi.json') or {}
paths = spec.get('paths', {})
has_conversations = '/api/interactions' in paths
has_activities = '/api/crm/activities/{lead_id}' in paths

if not has_conversations or not has_activities:
    st.info('Some Module 5 statistics are unavailable on this backend.')

rows = []
for lead in leads:
    lid = lead['lead_id']
    score = get(f'/api/scoring/{lid}', allow_missing=True)
    drafts = get(f'/api/outreach/leads/{lid}/drafts')
    conversations = get('/api/interactions', {'lead_id': lid}) if has_conversations else None
    activities = get(f'/api/crm/activities/{lid}') if has_activities else None
    score = score if isinstance(score, dict) else {}
    rows.append({'Lead ID': lid, 'Company': lead.get('company_name', 'Unknown'),
        'Industry': lead.get('industry') or 'Unspecified', 'Status': lead.get('lead_status', 'Unspecified'),
        'Active': bool(lead.get('is_active', False)), 'Engagement': lead.get('engagement_score'),
        'Priority score': score.get('score'), 'Priority band': score.get('priority_band') or 'Not scored',
        'Conversion estimate (%)': round(score['conversion_probability'] * 100, 1) if isinstance(score.get('conversion_probability'), (int,float)) else None,
        'Prediction mode': score.get('prediction_mode') or 'Not scored', 'Next action': score.get('recommended_action') or 'Not scored',
        'Drafts': len(drafts) if isinstance(drafts, list) else None,
        'Conversations': len(conversations) if isinstance(conversations, list) else None,
        'Activities': len(activities) if isinstance(activities, list) else None})
df = pd.DataFrame(rows)
with st.sidebar:
    stage = st.multiselect('Lead status', ['New','Contacted','Qualified','Converted'], default=[])
    industry = st.multiselect('Industry', sorted(df['Industry'].unique()), default=[])
    active_only = st.checkbox('Active leads only')
view = df.copy()
if stage: view = view[view['Status'].isin(stage)]
if industry: view = view[view['Industry'].isin(industry)]
if active_only: view = view[view['Active']]
if errors:
    st.warning('Some API requests failed. Missing values are not counted as zero. Totals affected by missing data are shown as unavailable.')
    with st.expander('Data retrieval details'):
        for err in errors: st.text(err)

st.subheader('Sales performance overview')
count = len(view)
qualified = int((view['Status'] == 'Qualified').sum())
converted = int((view['Status'] == 'Converted').sum())
cols = [*st.columns(3), *st.columns(3)]
cols[0].metric('Total leads in view', count)
cols[1].metric('Active leads', int(view['Active'].sum()))
cols[2].metric('Qualified leads', qualified)
cols[3].metric('Converted leads', converted)
cols[4].metric('Recorded conversion rate', f'{100*converted/count:.1f}%' if count else '—')
cols[5].metric(
    'Average engagement',
    f"{view['Engagement'].mean():.1f}/100" if count else '—'
)
st.caption('Recorded conversion rate = leads marked Converted ÷ leads in view; not a forecast.')

if view.empty:
    st.info('No leads match the selected filters.'); st.stop()

st.divider()
chart1, chart2 = st.columns(2)

with chart1:
    st.subheader("Lead status distribution")

    status_data = view["Status"].value_counts().rename_axis(
        "Status"
    ).reset_index(name="Leads")

    donut = alt.Chart(status_data).mark_arc(
        innerRadius=65, outerRadius=105
    ).encode(
        theta="Leads:Q",
        color=alt.Color(
            "Status:N",
            scale=alt.Scale(
                domain=["New", "Contacted", "Qualified", "Converted"],
                range=["#60A5FA", "#F59E0B", "#0D9488", "#15803D"]
            )
        ),
        tooltip=["Status:N", "Leads:Q"]
    ).properties(height=280)

    st.altair_chart(donut, use_container_width=True)

with chart2:
    st.subheader("Leads by industry")

    industry_data = view["Industry"].value_counts().rename_axis(
        "Industry"
    ).reset_index(name="Leads")

    bar = alt.Chart(industry_data).mark_bar(
        color="#176F8E", cornerRadiusEnd=5
    ).encode(
        x="Leads:Q",
        y=alt.Y("Industry:N", sort="-x", title=None),
        tooltip=["Industry:N", "Leads:Q"]
    ).properties(height=280)

    st.altair_chart(bar, use_container_width=True)



st.subheader("Cumulative lead growth")

trend = pd.DataFrame(leads)
trend = trend[trend["lead_id"].isin(view["Lead ID"])].copy()

trend["Created"] = pd.to_datetime(
    trend["created_at"], errors="coerce", utc=True
)

trend = trend.sort_values(
    ["Created", "lead_id"]
).reset_index(drop=True)

trend["Lead sequence"] = range(1, len(trend) + 1)
trend["Total leads"] = trend["Lead sequence"]

trend["Currently converted"] = (
    trend["lead_status"] == "Converted"
).astype(int).cumsum()

chart_data = trend.melt(
    id_vars=["Lead sequence", "company_name"],
    value_vars=["Total leads", "Currently converted"],
    var_name="Metric",
    value_name="Leads"
)

line = alt.Chart(chart_data).mark_line(
    point=True,
    strokeWidth=3
).encode(
    x=alt.X(
        "Lead sequence:Q",
        title="Lead creation order",
        axis=alt.Axis(tickMinStep=1)
    ),
    y=alt.Y(
        "Leads:Q",
        title="Cumulative lead count",
        axis=alt.Axis(tickMinStep=1)
    ),
    color=alt.Color(
        "Metric:N",
        scale=alt.Scale(
            domain=["Total leads", "Currently converted"],
            range=["#2563EB", "#16A34A"]
        )
    ),
    tooltip=[
        "Lead sequence:Q",
        "company_name:N",
        "Metric:N",
        "Leads:Q"
    ]
).properties(height=300)

st.altair_chart(line, use_container_width=True)

st.caption(
    "Cumulative counts in creation order, based on "
    "current lead statuses, not historical conversion events."
)

st.divider()

left,right = st.columns(2)
with left:
    st.subheader('Pipeline by stage')
    stages = pd.DataFrame({'Stage':['New','Contacted','Qualified','Converted']})
    stages['Leads'] = stages['Stage'].map(view['Status'].value_counts()).fillna(0).astype(int)
    bars = alt.Chart(stages).mark_bar(cornerRadiusTopLeft=5,cornerRadiusTopRight=5).encode(
        x=alt.X('Stage:N',sort=['New','Contacted','Qualified','Converted'],title=None),
        y=alt.Y('Leads:Q',axis=alt.Axis(tickMinStep=1),title='Lead count'),
        color=alt.Color('Stage:N',scale=alt.Scale(domain=['New','Contacted','Qualified','Converted'],range=['#64748b','#3b82f6','#d97706','#059669']),legend=None),tooltip=['Stage','Leads'])
    st.altair_chart(bars.properties(height=270), use_container_width=True)
with right:
    st.subheader('Engagement by company')
    bar = alt.Chart(view).mark_bar(color='#0d9488',cornerRadiusEnd=4).encode(
        y=alt.Y('Company:N',sort='-x',title=None), x=alt.X('Engagement:Q',scale=alt.Scale(domain=[0,100]),title='Engagement / 100'),tooltip=['Company','Engagement','Status'])
    st.altair_chart(bar.properties(height=270),use_container_width=True)

st.subheader('Sales activity & AI usage')
def safe_sum(col):
    return 'Unavailable' if view[col].isna().any() else int(view[col].sum())
a,b,c,d = st.columns(4)
a.metric('Leads with saved scores', int(view['Priority score'].notna().sum()))
b.metric('Saved outreach drafts', safe_sum('Drafts'))
c.metric('Saved conversations', safe_sum('Conversations'))
d.metric('Local CRM activities', safe_sum('Activities'))
st.caption('Drafts are not sent emails. Local activities do not demonstrate external CRM synchronization.')

st.subheader('Lead prioritization')
scored = view[view['Priority score'].notna()].copy()
if not scored.empty:
    st.altair_chart(alt.Chart(scored).mark_bar(color='#2563eb',cornerRadiusEnd=4).encode(
        y=alt.Y('Company:N',sort='-x',title=None),x=alt.X('Priority score:Q',scale=alt.Scale(domain=[0,100]),title='Rules-based priority / 100'),tooltip=['Company','Priority score','Priority band','Prediction mode']).properties(height=max(100,45*len(scored))),use_container_width=True)
else:
    st.info('No saved scores. Calculate scores in Lead Scoring to populate this chart.')
st.dataframe(view[['Lead ID','Company','Industry','Status','Engagement','Priority score','Priority band','Conversion estimate (%)','Prediction mode','Drafts','Conversations','Activities','Next action']], hide_index=True,use_container_width=True)
st.caption('Unscored leads remain blank. Heuristic estimates are not ML predictions; synthetic-demo ML estimates are not validated sales forecasts. A converted lead represents its recorded status.')
st.download_button('Download displayed lead overview (CSV)',view.to_csv(index=False).encode('utf-8'),'salesgenie_lead_overview.csv','text/csv')
