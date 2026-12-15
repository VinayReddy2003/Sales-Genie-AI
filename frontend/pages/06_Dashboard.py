"""Standalone, read-only presentation dashboard for SalesGenie AI."""
import pandas as pd
import requests
import streamlit as st
import altair as alt
from frontend.components.api import API_URL, request_api

BASE = API_URL
# Restrict this presentation utility to the local backend.
from urllib.parse import urlparse
if urlparse(BASE).hostname not in ('127.0.0.1', 'localhost', '::1') and BASE != 'http://backend:8000':
    st.error('Use a local backend URL for this read-only dashboard.'); st.stop()

st.title('SalesGenie AI · Sales Dashboard')
st.caption('Intelligent sales pipeline | Local demonstration data | Read-only overview')
with st.sidebar:
    st.header('Dashboard controls')
    st.caption(f'Backend: {BASE}')
    st.button('Refresh data', type='primary', width='stretch')
    st.caption('Only GET requests are used. No CRM writes or emails are sent.')

errors = []
def get(path, params=None, allow_missing=False):
    try:
        response = request_api('GET', path, params=params, timeout=5)
        if allow_missing and response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        errors.append(f'{path}: {exc}')
        return None

health = get('/health')
if not isinstance(health, dict) or health.get('status') != 'ok':
    st.error(f'Backend health check failed at {BASE}. Check the backend and refresh.'); st.stop()
st.success('Connected to local SalesGenie backend')
first = get('/api/leads', {'page': 1, 'page_size': 100})
if not isinstance(first, dict) or not isinstance(first.get('items'), list):
    st.error('Unable to retrieve lead records.'); st.stop()
leads = first['items']; total = int(first.get('total', len(leads)))
# Avoid large numbers of calls in a presentation; clearly label any truncation.
if total > len(leads):
    st.warning(f'Detailed views show the first {len(leads)} of {total} leads. Database-wide analytics are shown separately.')
if not leads:
    st.info('No leads yet. Create leads in the SalesGenie application and refresh.'); st.stop()
# Load detail data in one request rather than four per lead.
batch = get('/api/analytics/lead-details', {'lead_ids': [lead['lead_id'] for lead in leads]})
if not isinstance(batch, dict) or not isinstance(batch.get('items'), dict):
    st.error('Unable to retrieve batched analytics. Restart the updated backend and refresh.')
    st.stop()
if batch.get('missing_lead_ids'):
    errors.append('Some leads disappeared during dashboard refresh. Refresh again for a consistent view.')
rows = []
for lead in leads:
    lid = lead['lead_id']
    detail = batch['items'].get(str(lid), {})
    score = detail.get('score') or {}
    drafts = detail.get('drafts')
    conversations = detail.get('conversations')
    activities = detail.get('activities')
    rows.append({'Lead ID': lid, 'Company': lead.get('company_name', 'Unknown'),
        'Industry': lead.get('industry') or 'Unspecified', 'Status': lead.get('lead_status', 'Unspecified'),
        'Active': bool(lead.get('is_active', False)), 'Engagement': lead.get('engagement_score'),
        'Priority score': score.get('score'), 'Priority band': score.get('priority_band') or 'Not scored',
        'Conversion estimate (%)': round(score['conversion_probability'] * 100, 1) if isinstance(score.get('conversion_probability'), (int,float)) else None,
        'Prediction mode': score.get('prediction_mode') or 'Not scored', 'Next action': score.get('recommended_action') or 'Not scored',
        'Drafts': drafts,
        'Conversations': conversations,
        'Activities': activities})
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

analytics_summary = get('/api/analytics/summary', {'active_only': str(active_only).lower()})

if not isinstance(analytics_summary, dict):
    st.warning(
        'Database-wide analytics are unavailable. '
        'Statistics below cover displayed records only.'
    )

if (stage or industry) and total > len(leads):
    st.warning(
        'Stage and industry filters apply only to the '
        'loaded records, not the entire database.'
    )


overview_tab, pipeline_tab, activity_tab, details_tab = st.tabs([
    "Overview",
    "Pipeline",
    "AI & Activity",
    "Lead Details"
])

with overview_tab:
    st.subheader('Sales performance overview')
    count = len(view)
    qualified = int((view['Status'] == 'Qualified').sum())
    converted = int((view['Status'] == 'Converted').sum())

    # Keep KPIs consistent with charts when the loaded records are truncated or filtered.
    if isinstance(analytics_summary, dict) and not stage and not industry:
        count = analytics_summary['total_leads']
        active = analytics_summary['active_leads']
        qualified = analytics_summary['qualified_leads']
        converted = analytics_summary['converted_leads']
        engagement = analytics_summary['average_engagement']
        source = 'All matching stored leads — Analytics API'
    else:
        active = int(view['Active'].sum())
        engagement = view['Engagement'].mean() if count else None
        source = 'Displayed records only — not database-wide totals'

    cols = [*st.columns(3), *st.columns(2)]
    cols[0].metric('Total leads', count)
    cols[1].metric('Active leads', active)
    cols[2].metric('Qualified leads', qualified)
    cols[3].metric('Converted leads', converted)
    cols[4].metric('Average engagement', f'{engagement:.0f}/100' if engagement is not None else 'N/A')
    st.caption(source)

    st.subheader('Estimated open pipeline value')
    value_by_id = {lead['lead_id']: lead.get('estimated_deal_value_inr') for lead in leads}
    open_view = view[view['Active'] & (view['Status'] != 'Converted')]
    values = [value_by_id.get(lid) for lid in open_view['Lead ID']]
    known_values = [v for v in values if v is not None]
    value_total = sum(known_values) if known_values else None
    known_count = len(known_values)
    missing_count = len(values) - known_count
    scope = 'Displayed leads only, respecting dashboard filters'
    if isinstance(analytics_summary, dict) and not stage and not industry and 'open_pipeline_value_inr' in analytics_summary:
        value_total = analytics_summary['open_pipeline_value_inr']
        known_count = analytics_summary['open_pipeline_known_values']
        missing_count = analytics_summary['open_pipeline_missing_values']
        scope = 'All stored leads, from Analytics API'
    value_col, known_col, missing_col = st.columns(3)
    value_col.metric('Known estimated deal value', f'INR {value_total:,}' if value_total is not None else 'Not recorded')
    known_col.metric('Open leads with estimates', known_count)
    missing_col.metric('Open leads without estimates', missing_count)
    st.caption(f'{scope}. Active, non-converted leads only. Known subtotal, not realized revenue; missing values are excluded.')

    if count == 0:
        st.info('No leads found within the current data scope.'); st.stop()

    full_scope = (
        isinstance(analytics_summary, dict)
        and not stage and not industry
    )

    st.caption(
        'Distribution charts cover all matching stored leads.'
        if full_scope else
        'Distribution charts cover displayed records only.'
    )

    st.divider()
    chart1, chart2 = st.columns(2)

    with chart1:
        st.subheader("Lead status distribution")

        status_counts = (
            pd.Series(analytics_summary["pipeline_distribution"], dtype=int)
            if full_scope else view["Status"].value_counts()
        )
        status_data = status_counts[status_counts > 0].rename_axis(
            "Status"
        ).reset_index(name="Leads")

        status_data["Percentage"] = (
            status_data["Leads"] / status_data["Leads"].sum()
        )

        status_order = ["New", "Contacted", "Qualified", "Converted"]

        status_data["Order"] = status_data["Status"].map(
            {status: i for i, status in enumerate(status_order)}
        )

        base = alt.Chart(status_data).encode(
            theta=alt.Theta("Leads:Q", stack=True),
            order=alt.Order("Order:Q", sort="ascending")
        )

        donut = base.mark_arc(
            innerRadius=50, outerRadius=95
        ).encode(
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(
                    domain=status_order,
                    range=["#60A5FA", "#F59E0B", "#0D9488", "#15803D"]
                )
            ),
            tooltip=[
                "Status:N",
                "Leads:Q",
                alt.Tooltip("Percentage:Q", format=".1%")
            ]
        )

        labels = base.mark_text(
            radius=72,
            fontSize=13,
            fontWeight="bold",
            color="white"
        ).encode(
            text=alt.Text("Percentage:Q", format=".1%")
        )

        st.altair_chart(
            (donut + labels).properties(height=240),
            width="stretch"
        )

    with chart2:
        st.subheader("Leads by industry")

        industry_counts = (
            pd.Series(analytics_summary["industry_distribution"], dtype=int)
            if full_scope else view["Industry"].value_counts()
        )
        industry_data = industry_counts.rename_axis(
            "Industry"
        ).reset_index(name="Leads")

        bar = alt.Chart(industry_data).mark_bar(
            color="#176F8E", cornerRadiusEnd=5
        ).encode(
            x="Leads:Q",
            y=alt.Y("Industry:N", sort="-x", title=None),
            tooltip=["Industry:N", "Leads:Q"]
        ).properties(height=220)

        st.altair_chart(bar, width='stretch')




with pipeline_tab:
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
    ).properties(height=220)

    st.altair_chart(line, width='stretch')

    st.caption(
        "Cumulative counts in creation order, based on "
        "current lead statuses, not historical conversion events."
    )

    st.divider()

    left,right = st.columns(2)
    with left:
        st.subheader('Pipeline by stage')
        stages = pd.DataFrame({'Stage':['New','Contacted','Qualified','Converted']})
        stages['Leads'] = stages['Stage'].map(status_counts).fillna(0).astype(int)
        bars = alt.Chart(stages).mark_bar(cornerRadiusTopLeft=5,cornerRadiusTopRight=5).encode(
            x=alt.X('Stage:N',sort=['New','Contacted','Qualified','Converted'],title=None),
            y=alt.Y('Leads:Q',axis=alt.Axis(tickMinStep=1),title='Lead count'),
            color=alt.Color('Stage:N',scale=alt.Scale(domain=['New','Contacted','Qualified','Converted'],range=['#64748b','#3b82f6','#d97706','#059669']),legend=None),tooltip=['Stage','Leads'])
        st.altair_chart(bars.properties(height=220), width='stretch')
    with right:
        st.subheader('Engagement by company')
        bar = alt.Chart(view).mark_bar(color='#0d9488',cornerRadiusEnd=4).encode(
            y=alt.Y('Company:N',sort='-x',title=None), x=alt.X('Engagement:Q',scale=alt.Scale(domain=[0,100]),title='Engagement / 100'),tooltip=['Company','Engagement','Status'])
        with st.container(height=280, border=True):
            st.altair_chart(
                bar.properties(height=max(200, 25 * view['Company'].nunique())),
                width='stretch'
            )

    # BEGIN M4 KANBAN
    st.subheader('Kanban sales pipeline')
    st.caption('Leads grouped by current lifecycle stage. Follows dashboard filters; scroll each column to see more leads. Change stages in Lead Management.')
    kanban_stages = ['New', 'Contacted', 'Qualified', 'Converted']
    kanban_columns = st.columns(4)
    for lane, stage_name in zip(kanban_columns, kanban_stages):
        stage_leads = view.loc[view['Status'] == stage_name].sort_values(
            ['Engagement', 'Lead ID'], ascending=[False, True], na_position='last'
        )
        with lane:
            st.markdown(f'**{stage_name} · {len(stage_leads)}**')
            with st.container(height=260, border=True):
                if stage_leads.empty:
                    st.caption('No leads in this stage')
                for _, lead in stage_leads.iterrows():
                    with st.container(border=True):
                        st.write(str(lead['Company']))
                        st.caption(f"Lead #{lead['Lead ID']} · {lead['Industry']}")
                        score = lead['Engagement']
                        st.caption(f'Engagement: {score:.0f}/100' if pd.notna(score) else 'Engagement: N/A')
    # END M4 KANBAN


with activity_tab:
    # Live backend response-time analytics (not a static benchmark).
    response_time_data = get('/api/analytics/response-time')
    if isinstance(response_time_data, dict) and 'sample_count' in response_time_data:
        st.subheader('API response time')
        average_ms = response_time_data['average_ms']
        p95_ms = response_time_data['p95_ms']
        timing_col, timing_info = st.columns([1, 2])
        timing_col.metric('Average API response time',
                          f'{average_ms:.2f} ms' if average_ms is not None else 'No samples')
        with timing_info:
            st.caption(f"Successful API requests sampled: {response_time_data['sample_count']} / {response_time_data['sample_limit']}")
            st.caption(f'95th percentile: {p95_ms:.2f} ms' if p95_ms is not None else '95th percentile: unavailable')
            st.caption('Server-side processing; rolling in-memory sample, reset on backend restart. Excludes login, failed requests and this metrics endpoint. Not a network or load-test measurement.')
    else:
        st.caption('Live API response-time metrics unavailable. Restart the updated backend.')

    st.subheader('Sales activity & AI usage')
    def safe_sum(col):
        return 'Unavailable' if view[col].isna().any() else int(view[col].sum())
    a,b,c,d = st.columns(4)
    a.metric('Leads with saved scores', int(view['Priority score'].notna().sum()))
    b.metric('Saved outreach drafts', safe_sum('Drafts'))
    c.metric('Saved conversations', safe_sum('Conversations'))
    d.metric('Local CRM activities', safe_sum('Activities'))
    st.caption('Counts include all saved records for displayed leads, not only the latest history page. Drafts are not sent emails. Local activities do not demonstrate external CRM synchronization.')

    st.subheader('Lead prioritization')
    scored = view[view['Priority score'].notna()].copy()
    if not scored.empty:
        with st.container(height=300, border=True):
            st.altair_chart(alt.Chart(scored).mark_bar(color='#2563eb',cornerRadiusEnd=4).encode(
                y=alt.Y('Company:N',sort='-x',title=None),x=alt.X('Priority score:Q',scale=alt.Scale(domain=[0,100]),title='Rules-based priority / 100'),tooltip=['Company','Priority score','Priority band','Prediction mode']).properties(height=max(100,25*len(scored))),width='stretch')
    else:
        st.info('No saved scores. Calculate scores in Lead Scoring to populate this chart.')

with details_tab:
    st.dataframe(view[['Lead ID','Company','Industry','Status','Engagement','Priority score','Priority band','Conversion estimate (%)','Prediction mode','Drafts','Conversations','Activities','Next action']], hide_index=True,width='stretch')
    st.caption('Unscored leads remain blank. Heuristic estimates are not ML predictions; synthetic-demo ML estimates are not validated sales forecasts. A converted lead represents its recorded status.')
    st.download_button('Download displayed lead overview (CSV)',view.to_csv(index=False).encode('utf-8'),'salesgenie_lead_overview.csv','text/csv')
