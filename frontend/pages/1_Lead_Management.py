"""Module 1: Prospect management and resilient CSV import."""
import pandas as pd
import streamlit as st
from frontend.components.api import call, ApiError, paginated_leads
from frontend.components.style import hero

is_admin = st.session_state.get("salesgenie_user_role") == "admin"

if not is_admin:
    st.session_state.pop("confirm_delete_id", None)


hero('Lead Management', 'Create, organize, and qualify the prospect records that power SalesGenie AI.')
try:
    summary = call('GET', '/api/analytics/summary')
except ApiError as exc:
    st.error(str(exc))
    st.stop()

k1, k2, k3 = st.columns(3)
k1.metric('Total prospects', summary['total_leads'])
k2.metric('Active leads', summary['active_leads'])
k3.metric(
    'Qualified / Converted',
    summary['qualified_leads'] + summary['converted_leads']
)
st.caption('Statistics cover all stored prospects.')

tab_list, tab_new, tab_import = st.tabs(['Prospect directory', 'Add lead', 'CSV import'])
with tab_list:
    st.subheader('Your lead directory')
    c1, c2, c3 = st.columns([2, 1, 1])
    query = c1.text_input('Search by company, contact, or email', placeholder='Search prospects…')
    status_filter = c2.selectbox('Lifecycle stage', ['All', 'New', 'Contacted', 'Qualified', 'Converted'])
    industry_filter = c3.text_input(
        "Industry", placeholder="All industries"
    )

    try:
        result = paginated_leads(
            "directory",
            search=query,
            lead_status=None if status_filter == "All" else status_filter,
            industry=industry_filter.strip() or None
        )
        filtered = result["items"]
    except ApiError as exc:
        st.error(str(exc))
        st.stop()

    if st.session_state.get("directory_pick") not in [
        lead["lead_id"] for lead in filtered
    ]:
        st.session_state.pop("directory_pick", None)
        st.session_state.pop("confirm_delete_id", None)

    if filtered:
        frame = pd.DataFrame(filtered)[['lead_id', 'company_name', 'contact_name', 'industry', 'email', 'lead_status', 'engagement_score']]
        frame.columns = ['ID', 'Company', 'Contact', 'Industry', 'Email', 'Stage', 'Engagement']
        st.dataframe(frame, use_container_width=True, hide_index=True)
        chosen_id = st.selectbox('View or edit a lead', [l['lead_id'] for l in filtered],
                                 format_func=lambda x: next(f"{l['company_name']} · #{x}" for l in filtered if l['lead_id'] == x),
                                 key='directory_pick')
        lead = next(l for l in filtered if l['lead_id'] == chosen_id)
        with st.expander('Lead details and editing', expanded=True):
            info, edit = st.columns([1, 2], gap='large')
            with info:
                st.markdown(f"### {lead['company_name']}")
                st.caption(f"Created: {lead['created_at'][:10]}")
                st.write(f"**Contact:** {lead['contact_name'] or 'Not supplied'}")
                st.write(f"**Email:** {lead['email'] or 'Not supplied'}")
                st.write(f"**Phone:** {lead['phone'] or 'Not supplied'}")
                st.write(f"**Source:** {lead['source'] or 'Not supplied'}")
                st.write(f"**Size:** {lead['company_size'] or 'Not supplied'}")
                st.write(f"**Notes:** {lead['notes'] or 'None'}")
                if is_admin:
                    if st.button('Delete this lead', type='secondary', key=f'delete_{chosen_id}'):
                        st.session_state.confirm_delete_id = chosen_id
                    if st.session_state.get('confirm_delete_id') == chosen_id:
                        st.warning('This also removes saved analysis, scores, and drafts.')
                        if st.button('Confirm permanent deletion', type='primary'):
                            try:
                                call('DELETE', f'/api/leads/{chosen_id}')
                                st.session_state.pop('confirm_delete_id', None)
                                st.success('Lead deleted.')
                                st.rerun()
                            except ApiError as exc:
                                st.error(str(exc))
            with edit:
                with st.form(f'edit_{chosen_id}'):
                    a, b = st.columns(2)
                    company = a.text_input('Company name *', lead['company_name'])
                    contact = b.text_input('Contact person', lead['contact_name'] or '')
                    industry = a.text_input('Industry', lead['industry'] or '')
                    email = b.text_input('Email address', lead['email'] or '')
                    phone = a.text_input('Phone', lead['phone'] or '')
                    size = b.text_input('Company size', lead['company_size'] or '')
                    stage = a.selectbox('Lead status', ['New', 'Contacted', 'Qualified', 'Converted'],
                                        index=['New', 'Contacted', 'Qualified', 'Converted'].index(lead['lead_status']))
                    engagement = b.slider('Engagement score', 0, 100, int(lead['engagement_score']), key=f'eng_{chosen_id}')
                    deal_value = st.number_input('Estimated deal value (INR)', min_value=0, max_value=1000000000, value=lead.get('estimated_deal_value_inr'), step=1000, format='%d', help='Leave blank if unknown. Whole rupees only.')
                    notes = st.text_area('Notes', lead['notes'] or '', height=90)
                    active = st.checkbox('Active lead', value=lead['is_active'])
                    submitted = st.form_submit_button('Save changes', type='primary')
                if submitted:
                    payload = {'company_name': company, 'contact_name': contact or None, 'industry': industry or None,
                               'email': email or None, 'phone': phone or None, 'company_size': size or None,
                               'lead_status': stage, 'engagement_score': engagement, 'notes': notes or None, 'is_active': active, 'estimated_deal_value_inr': deal_value}
                    try:
                        call('PATCH', f'/api/leads/{chosen_id}', json=payload)
                        st.success('Lead updated.')
                        st.rerun()
                    except ApiError as exc:
                        st.error(str(exc))
    else:
        st.info('No prospects match these filters. Try clearing the filters or add a lead.')

with tab_new:
    st.subheader('Create a new prospect')
    with st.form('create_lead', clear_on_submit=True):
        c1, c2 = st.columns(2)
        company = c1.text_input('Company name *', placeholder='Example: Northstar Retail')
        contact = c2.text_input('Contact name')
        industry = c1.text_input('Industry')
        email = c2.text_input('Email address')
        phone = c1.text_input('Phone')
        size = c2.text_input('Company size', placeholder='e.g. 11-50')
        stage = c1.selectbox('Lifecycle stage', ['New', 'Contacted', 'Qualified', 'Converted'])
        source = c2.text_input('Lead source', placeholder='e.g. Webinar')
        engagement = st.slider('Engagement score (0–100)', 0, 100, 20)
        deal_value = st.number_input('Estimated deal value (INR)', min_value=0, max_value=1000000000, value=None, step=1000, format='%d', help='Leave blank if unknown. Whole rupees only.')
        notes = st.text_area('Notes', height=85)
        submitted = st.form_submit_button('Add prospect', type='primary')
    if submitted:
        try:
            call('POST', '/api/leads', json={'company_name': company, 'contact_name': contact or None,
                'industry': industry or None, 'email': email or None, 'phone': phone or None,
                'company_size': size or None, 'lead_status': stage, 'engagement_score': engagement,
                'notes': notes or None, 'source': source or None, 'estimated_deal_value_inr': deal_value})
            st.success('Prospect created successfully.')
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))

with tab_import:
    st.subheader('Import prospects from CSV')
    st.caption('Rows are checked individually. One invalid row will not prevent valid rows from importing.')
    st.code('company_name,industry,contact_name,email,phone,lead_status,company_size,engagement_score,source,estimated_deal_value_inr', language='text')
    uploaded = st.file_uploader('Choose a UTF-8 CSV file', type=['csv'])
    policy = st.radio('When a duplicate is found', ['reject', 'skip', 'update_existing'], horizontal=True,
                      help='A duplicate matches by email or company + contact name.')
    if st.button('Import CSV', disabled=uploaded is None, type='primary'):
        with st.spinner('Validating and importing records…'):
            try:
                report = call('POST', '/api/leads/import', params={'duplicate_policy': policy},
                              files={'file': (uploaded.name, uploaded.getvalue(), 'text/csv')})
                columns = st.columns(5)
                for c, field in zip(columns, ['inserted', 'rejected', 'duplicate', 'updated', 'skipped']):
                    c.metric(field.replace('_', ' ').title(), report[field])
                if report['issues']:
                    st.dataframe(pd.DataFrame(report['issues']), hide_index=True, use_container_width=True)
                else:
                    st.success('Import complete; no rejected rows.')
            except ApiError as exc:
                st.error(str(exc))
