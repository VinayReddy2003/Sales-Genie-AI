"""All UI/backend interaction passes through HTTP. No direct DB access in UI."""

import os
import requests
import streamlit as st

API_URL = os.getenv(
    'SALES_API_URL',
    'http://127.0.0.1:8000'
).rstrip('/')

BROWSER_API_URL = os.getenv(
    'SALES_BROWSER_API_URL',
    'http://localhost:8000'
).rstrip('/')


class ApiError(Exception):
    def __init__(self, message, status_code=None, retry_after=None):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def get_session_token():
    token = st.session_state.get('salesgenie_token')
    if token:
        return token
    try:
        return st.context.cookies.get('salesgenie_session')
    except Exception:
        return None


def auth_headers():
    token = get_session_token()
    return {'Authorization': f'Bearer {token}'} if token else {}


def request_api(method, path, *, timeout=None, **kwargs):
    """Shared authenticated HTTP transport."""
    if not path.startswith('/') or path.startswith('//'):
        raise ValueError("API path must be relative to the configured backend.")

    headers = dict(kwargs.pop('headers', {}) or {})
    headers.update(auth_headers())
    kwargs.pop('allow_redirects', None)

    if timeout is None:
        timeout = 120 if path.startswith('/api/outreach') else 25

    return requests.request(
        method,
        API_URL + path,
        timeout=timeout,
        headers=headers,
        allow_redirects=False,
        **kwargs
    )


def call(method, path, **kwargs):
    try:
        response = request_api(method, path, **kwargs)
    except requests.RequestException as exc:
        raise ApiError(
            f'Backend unavailable at {API_URL}. '
            'Check that the configured SalesGenie backend is running.'
        ) from exc

    if not response.ok:
        try:
            body = response.json()
            detail = body.get('detail', body)

            if isinstance(detail, list):
                detail = '; '.join(
                    f'{".".join(map(str, e.get("loc", [])))}: '
                    f'{e.get("msg", "invalid")}'
                    for e in detail
                )

        except ValueError:
            detail = response.text[:240]

        raise ApiError(
            f'HTTP {response.status_code}: {detail}',
            status_code=response.status_code,
            retry_after=response.headers.get('Retry-After'),
        )

    return response.json() if response.content else None


def get_leads(page_size=100):
    return call(
        'GET',
        '/api/leads',
        params={'page_size': page_size}
    )['items']


def paginated_leads(key, search="", lead_status=None,
                    industry=None, default_size=25):
    page_key = f"{key}_page"
    filters_key = f"{key}_filters"

    page_size = st.selectbox(
        "Records per page",
        [10, 25, 50, 100],
        index=[10, 25, 50, 100].index(default_size),
        key=f"{key}_size"
    )

    filters = (search, lead_status, industry, page_size)

    if st.session_state.get(filters_key) != filters:
        st.session_state[page_key] = 1
        st.session_state[filters_key] = filters

    page = max(1, st.session_state.get(page_key, 1))

    params = {
        "page": page,
        "page_size": page_size,
        "search": search.strip() or None,
        "lead_status": lead_status,
        "industry": industry
    }

    params = {k: v for k, v in params.items() if v is not None}

    result = call("GET", "/api/leads", params=params)
    total = result["total"]
    total_pages = max(1, (total + page_size - 1) // page_size)

    if page > total_pages:
        page = total_pages
        st.session_state[page_key] = page
        params["page"] = page
        result = call("GET", "/api/leads", params=params)
        total = result["total"]
        total_pages = max(1, (total + page_size - 1) // page_size)

    st.session_state[page_key] = page

    first = (page - 1) * page_size + 1 if result["items"] else 0
    last = first + len(result["items"]) - 1 if result["items"] else 0

    st.caption(f"Showing {first}-{last} of {total} prospects")

    previous, indicator, following = st.columns([1, 2, 1])

    if previous.button(
        "Previous", key=f"{key}_previous", disabled=page <= 1
    ):
        st.session_state[page_key] = page - 1
        st.rerun()

    indicator.caption(f"Page {page} of {total_pages}")

    if following.button(
        "Next", key=f"{key}_next", disabled=page >= total_pages
    ):
        st.session_state[page_key] = page + 1
        st.rerun()

    return result


def lead_picker(key="selected_lead"):
    search = st.text_input(
        "Search prospects",
        placeholder="Company, contact, or email",
        key=f"{key}_search"
    )

    try:
        result = paginated_leads(
            f"{key}_pagination", search=search
        )
        leads = result["items"]
    except ApiError as exc:
        st.error(str(exc))
        st.stop()

    if not leads:
        st.info("No prospects found. Try another search or add a lead.")
        st.stop()

    name_map = {
        lead["lead_id"]:
        f"{lead['company_name']} · "
        f"{lead.get('contact_name') or 'Contact not added'} "
        f"(#{lead['lead_id']})"
        for lead in leads
    }

    ids = list(name_map)

    if st.session_state.get(key) not in ids:
        st.session_state.pop(key, None)

    chosen = st.selectbox(
        "Select prospect",
        ids,
        format_func=lambda value: name_map[value],
        key=key
    )

    return next(lead for lead in leads if lead["lead_id"] == chosen)


def show_factors(items):
    for item in items:
        left, right = st.columns([4, 1])

        with left:
            st.markdown(f"**{item['name']}**")
            st.caption(item['explanation'])

        with right:
            st.markdown(
                f"**{item['points']:g} / "
                f"{item['max_points']:g}**"
            )

        st.progress(
            min(
                1.0,
                max(
                    0.0,
                    item['points'] / item['max_points']
                )
            )
        )