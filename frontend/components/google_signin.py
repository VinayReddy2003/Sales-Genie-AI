import os
import json
import streamlit as st

from frontend.components.api import BROWSER_API_URL

GOOGLE_AUTH_URL = os.getenv(
    "SALES_GOOGLE_AUTH_URL",
    "http://localhost:8000/api/auth/google/start",
)


def render_google_signin():
    st.markdown("""
    <div style="display:flex;align-items:center;
                gap:14px;margin:16px 0;">
        <div style="flex:1;border-top:1px solid;
                    opacity:0.2;"></div>
        <span style="font-size:13px;opacity:0.7;">OR</span>
        <div style="flex:1;border-top:1px solid;
                    opacity:0.2;"></div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(
        f'<a href="{GOOGLE_AUTH_URL}" target="_self" rel="noopener" '
        'style="display:flex;align-items:center;justify-content:center;gap:10px;'
        'width:100%;padding:0.55rem 1rem;border:1px solid #dadce0;border-radius:8px;'
        'background:#ffffff;color:#1f1f1f;text-decoration:none;font-weight:600;">'
        '<img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" '
        'width="20" height="20" alt="" />'
        '<span>Continue with Google</span></a>',
        unsafe_allow_html=True,
    )

def handle_google_signin():
    status = st.query_params.get("google_status")

    if not status:
        return

    del st.query_params["google_status"]

    if status == "approved":
        render_google_browser_exchange()

    elif status == "pending":
        st.warning("Your access request is pending approval.")
        st.info(
            "Please wait for administrator approval "
            "before accessing SalesGenie AI."
        )

    elif status == "rejected":
        st.error("Your access request has been rejected.")

    elif status == "revoked":
        st.error("Your access has been revoked.")

    elif status == "cancelled":
        st.info("Google sign-in was cancelled.")

    else:
        st.error("Google authentication failed. Please try again.")


def render_google_browser_exchange():
    endpoint = json.dumps(
        BROWSER_API_URL + "/api/auth/google/exchange/browser"
    ).replace("<", "\\u003c")

    html = """
    <div id="status" role="status"
         style="font:14px system-ui;padding:8px;">
        Completing Google sign-in...
    </div>

    <script>
    (async () => {
        const status = document.getElementById("status");

        try {
            const app = window.parent.document.querySelector(
                '[data-testid="stApp"]'
            );

            if (app) {
                const theme = window.parent.getComputedStyle(app);
                document.body.style.background = theme.backgroundColor;
                document.body.style.color = theme.color;
            }

            const endpoint = new URL(__ENDPOINT__);
            const page = new URL(window.parent.location.href);

            if (endpoint.hostname !== page.hostname ||
                endpoint.protocol !== page.protocol ||
                endpoint.username || endpoint.password ||
                (endpoint.protocol !== "https:" &&
                 !["localhost", "127.0.0.1"].includes(endpoint.hostname))) {
                throw new Error("Configuration mismatch");
            }

            const response = await fetch(endpoint.href, {
                method: "POST",
                credentials: "include",
                redirect: "error",
                headers: {"Content-Type": "application/json"},
                body: "{}"
            });

            if (response.ok) {
                page.searchParams.delete("google_status");
                window.parent.location.replace(page.href);
            } else if (response.status === 429) {
                status.textContent = "Too many attempts. Try again later.";
            } else {
                status.textContent = "Google sign-in failed. Please try again.";
            }
        } catch (_) {
            status.textContent = "Unable to complete Google sign-in.";
        }
    })();
    </script>
    """

    st.iframe(
        html.replace("__ENDPOINT__", endpoint),
        height=55,
    )
