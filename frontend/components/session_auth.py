import streamlit as st
from frontend.components.api import call, ApiError
from frontend.components.style import hero
from frontend.components.google_signin import (
    render_google_signin,
    handle_google_signin,
)


def login_page():
    st.markdown("""
        <style>
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"] {
            display: none !important;
        }
        </style>
        """, unsafe_allow_html=True)

    hero('◈ SalesGenie AI', 'Intelligent Sales & Predictive Analytics')
    _, panel, _ = st.columns([1, 2, 1])
    with panel:
        st.subheader('Welcome back')
        st.caption('Sign in to your sales workspace')
        handle_google_signin()
        with st.form('salesgenie_login', clear_on_submit=True):
            username = st.text_input('Username', placeholder='Username')
            password = st.text_input('Password', type='password', placeholder='Password')
            submitted = st.form_submit_button('Sign in', type='primary', use_container_width=True)
        if submitted:
            if not username.strip() or not password:
                st.warning('Enter your username and password.')
            else:
                try:
                    result = call('POST', '/api/auth/login', json={'username': username, 'password': password})
                    st.session_state['salesgenie_token'] = result['access_token']
                    st.rerun()
                except ApiError as exc:
                    if str(exc).startswith('HTTP 401'):
                        st.error('Invalid username or password.')
                    elif exc.status_code == 429:
                        try:
                            seconds = int(exc.retry_after or 0)
                        except (TypeError, ValueError):
                            seconds = 0

                        if seconds > 0:
                            minutes = (seconds + 59) // 60
                            unit = 'minute' if minutes == 1 else 'minutes'
                            st.warning(
                                'Too many login attempts. '
                                f'Please try again in approximately {minutes} {unit}.'
                            )
                        else:
                            st.warning(
                                'Too many login attempts. Please try again later.'
                            )
                    else:
                        st.error('Sign-in unavailable. Check the backend and try again.')
        render_google_signin()
        st.caption('Local demonstration · authenticated access')

def require_login():
    if st.session_state.get('salesgenie_token'):
        try:
            return call('GET', '/api/auth/me')
        except ApiError as exc:
            if str(exc).startswith('HTTP 401'):
                st.session_state.clear()
            else:
                st.error('Cannot verify your session. Check the backend, then refresh.')
                st.stop()
    st.navigation([st.Page(login_page, title='Sign in', default=True)], position='hidden').run()
    st.stop()

def account_sidebar(user):
    username = user["username"]
    display_name = user.get("display_name") or username
    email = user.get("email")
    authentication = user.get("authentication")
    role = user["role"]

    role_label = {
        "admin": "Administrator",
        "sales": "Sales User",
    }.get(role, role.title())

    with st.sidebar:
        st.divider()
        st.markdown("### Account")
        st.markdown("""
        <style>
        .st-key-account_card {
            background: color-mix(
                in srgb, currentColor 5%, transparent
            );
            border-radius: 13px;
        }

        .st-key-account_card [data-testid="stExpander"] details {
            border: none !important;
        }

        .st-key-account_card [data-testid="stButton"] button {
            border: none !important;
            background: transparent !important;
            justify-content: flex-start !important;
        }

        .st-key-account_card [data-testid="stPageLink"] a {
            border-radius: 8px;
        }

        .st-key-account_card hr {
            margin: 2px 0 !important;
        }

        .st-key-account_card [data-testid="stVerticalBlock"] {
            gap: 0.35rem !important;
        }

        .st-key-account_card [data-testid="stButton"] button {
            display: flex !important;
            justify-content: flex-start !important;
            padding-left: 10px !important;
            min-height: 36px !important;
        }

        .st-key-account_card [data-testid="stButton"] button > div {
            flex: 0 1 auto !important;
            width: auto !important;
        }

        .st-key-account_card [data-testid="stMarkdownContainer"] p {
            margin-bottom: 0 !important;
        }
        </style>
        """, unsafe_allow_html=True)


        with st.container(border=True, key="account_card"):
            avatar, details = st.columns([1, 3])

            with avatar:
                st.markdown("""
                <div style="
                    background:#176F8E;
                    width:42px;height:42px;
                    border-radius:50%;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    color:white;">
                    <svg width="23" height="23" viewBox="0 0 24 24"
                         fill="none" stroke="white" stroke-width="1.8">
                        <circle cx="12" cy="8" r="4"/>
                        <path d="M4 21v-2a8 8 0 0 1 16 0v2"/>
                    </svg>
                </div>
                """, unsafe_allow_html=True)

            with details:
                st.text(display_name)
                st.caption(role_label)

            st.divider()

            with st.expander(
                "My Profile",
                icon=":material/person:"
            ):
                if authentication == "Google":
                    st.caption("Full name")
                    st.text(display_name)
                    st.caption("Email address")
                    st.text(email or "Not available")
                    st.caption("Authentication")
                    st.text("Google")
                else:
                    st.caption("Username")
                    st.text(username)
                st.caption("Role")
                st.text(role_label)
                st.caption("Account status")
                st.success("Active")

            if role == "admin":
                st.page_link(
                    "pages/07_Access_Management.py",
                    label="Access Management",
                    icon=":material/admin_panel_settings:",
                )

            st.divider()

            if st.button(
                "Sign Out",
                key="salesgenie_logout",
                icon=":material/logout:",
                use_container_width=True,
            ):
                try:
                    call("POST", "/api/auth/logout")
                except ApiError as exc:
                    if not str(exc).startswith("HTTP 401"):
                        st.error("Sign out failed. Try again.")
                        st.stop()

                st.session_state.clear()
                st.rerun()
