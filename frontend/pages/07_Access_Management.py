import streamlit as st
from datetime import datetime

from frontend.components.api import call, ApiError
from frontend.components.style import hero

try:
    user = call("GET", "/api/auth/me")
except ApiError:
    st.error("Unable to verify your account.")
    st.stop()

if user["role"] != "admin":
    st.error("Administrator access required.")
    st.stop()

hero(
    "Access Management",
    "Manage Google sign-in requests and user permissions."
)

try:
    items = call("GET", "/api/access/requests")["items"]
except ApiError:
    st.error("Unable to load access requests.")
    st.stop()

statuses = ["pending", "approved", "rejected", "revoked"]

columns = st.columns(4)

for col, status in zip(columns, statuses):
    col.metric(
        status.title(),
        sum(item["status"] == status for item in items)
    )

st.divider()

selected = st.selectbox(
    "Filter by status",
    ["All", "Pending", "Approved", "Rejected", "Revoked"]
)

filtered = [
    item for item in items
    if selected == "All"
    or item["status"] == selected.lower()
]

if not filtered:
    st.info("No access requests found.")

for item in filtered:
    request_id = item["id"]
    status = item["status"]

    with st.container(border=True):
        left, right = st.columns([3, 2])

        with left:
            st.text(item["name"])
            st.text(item["email"])
            st.caption(
                "Requested: " +
                datetime.fromtimestamp(
                    item["requested_at"]
                ).strftime("%d %b %Y, %I:%M %p")
            )

        with right:
            if status == "pending":
                st.warning("Pending approval")
            elif status == "approved":
                st.success("Approved")
            else:
                st.error(status.title())

        actions = {
            "pending": ["Approve", "Reject"],
            "approved": ["Revoke"],
            "rejected": ["Approve"],
            "revoked": ["Approve"],
        }.get(status, [])

        for action in actions:
            if st.button(
                action,
                key=f"{action}_{request_id}",
                type="primary" if action == "Approve" else "secondary",
            ):
                try:
                    call(
                        "POST",
                        f"/api/access/requests/{request_id}/{action.lower()}"
                    )
                    st.rerun()
                except ApiError:
                    st.error("Unable to update access. Try again.")
