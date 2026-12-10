import streamlit as st
from frontend.components.api import call, ApiError
from frontend.components.style import hero

def login_page():
    hero('◈ SalesGenie AI', 'Intelligent Sales & Predictive Analytics')
    _, panel, _ = st.columns([1, 2, 1])
    with panel:
        st.subheader('Welcome back')
        st.caption('Sign in to your sales workspace')
        with st.form('salesgenie_login', clear_on_submit=True):
            username = st.text_input('Username')
            password = st.text_input('Password', type='password')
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
                    else:
                        st.error('Sign-in unavailable. Check the backend and try again.')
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
    with st.sidebar:
        st.divider()
        st.caption(f"Signed in as {user['username']} · {user['role']}")
        if st.button('Log out', key='salesgenie_logout', use_container_width=True):
            try:
                call('POST', '/api/auth/logout')
            except ApiError as exc:
                if not str(exc).startswith('HTTP 401'):
                    st.error('Logout could not be confirmed. Retry when the backend is running.')
                    st.stop()
            st.session_state.clear()
            st.rerun()
