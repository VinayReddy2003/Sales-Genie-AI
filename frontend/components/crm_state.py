"""Keep CRM session data consistent with the selected context."""

LEAD_STATE_KEYS = (
    "m5_interactions",
    "m5_activities",
    "m5_logs",
    "m5_last_summary",
    "m5_last_activity_id",
    "m5_last_sync",
    "m5_activity_id",
    "m5_live_activity_id",
    "m5_interaction_id",
)

LIVE_CONFIRMATION_KEYS = (
    "m5_ack_live",
    "m5_confirm_phrase",
)


def reset_live_confirmation(state):
    for key in LIVE_CONFIRMATION_KEYS:
        state.pop(key, None)


def update_crm_context(state, lead_id, provider):
    previous = state.get("m5_context")
    current = (lead_id, provider)

    if previous is None or previous[0] != lead_id:
        for key in LEAD_STATE_KEYS:
            state.pop(key, None)

    if previous != current:
        state.pop("m5_last_sync", None)
        reset_live_confirmation(state)

    state["m5_context"] = current
