"""Four-page app shell. Modules 5–6 are intentionally NOT exposed."""
import streamlit as st
from frontend.components.style import apply_style
from frontend.components.theme_switch import render_theme_switch
from frontend.components.session_auth import require_login, account_sidebar

st.set_page_config(page_title='SalesGenie AI', page_icon='◈', layout='wide', initial_sidebar_state='expanded')
apply_style()
render_theme_switch()
user = require_login()
st.session_state["salesgenie_user_role"] = user.get("role")
with st.sidebar:
    st.markdown('### ◈ SalesGenie AI')
    st.divider()

pages = [
    st.Page('pages/1_Lead_Management.py', title='Lead Management', icon=':material/contacts:'),
    st.Page('pages/2_Lead_Intelligence.py', title='Lead Intelligence', icon=':material/psychology:'),
    st.Page('pages/3_AI_Outreach.py', title='AI Outreach', icon=':material/mail:'),
    st.Page('pages/4_Lead_Scoring.py', title='Lead Scoring', icon=':material/insights:'),
    st.Page('pages/05_CRM_Integration.py', title='CRM', icon=':material/sync:'),
    st.Page('pages/06_Dashboard.py', title='Dashboard', icon=':material/dashboard:'),
]

if user["role"] == "admin":
    pages.append(
        st.Page(
            "pages/07_Access_Management.py",
            title="Access Management",
            icon=":material/admin_panel_settings:",
        )
    )

nav = st.navigation(pages, position="hidden")


with st.sidebar:
    for page in pages:
        if page.title != "Access Management":
            st.page_link(page, label=page.title, icon=page.icon)


account_sidebar(user)
nav.run()
