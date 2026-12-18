"""Training runtime. The static walkthrough runs independently on GitHub Pages."""

import hashlib
import hmac
import os

import streamlit as st

from app.core.config import get_settings
from app.streamlit_services import ensure_db_ready
from app.ui.encounter import render_encounter
from app.ui.feedback import render_feedback
from app.ui.instructor import render_instructor
from app.ui.session import initialize_view, render_session
from app.ui.setup import render_setup


@st.cache_resource
def prepare_database(url: str) -> bool:
    ensure_db_ready()
    return True


def invited() -> bool:
    expected = os.getenv("INVITE_SHA256", "")
    if len(expected) != 64:
        st.warning("Live access is unavailable. Please use the recorded runs.")
        return False
    if st.session_state.get("_accepted_digest") == expected:
        return True
    st.subheader("Live simulator · Invitation required")
    st.caption("Enter your invitation code to run a synthetic encounter. No name or email required.")
    with st.form("access", clear_on_submit=True):
        code = st.text_input("Invitation code", type="password", max_chars=64)
        submit = st.form_submit_button("Unlock simulator")
    if submit:
        if hmac.compare_digest(hashlib.sha256(code.strip().encode()).hexdigest(), expected):
            st.session_state["_accepted_digest"] = expected
            st.rerun()
        st.error("Invalid invitation code.")
    return False


def main() -> None:
    st.set_page_config(
        page_title="SimuPatient | Encounter lab",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    settings = get_settings()
    st.title("SimuPatient")
    st.caption("Synthetic cases for education only. Never enter real patient data.")
    st.markdown(
        "[Explore recorded agent runs →](https://chelsea-19.github.io/Simu_Patient/)"
    )
    if (os.getenv("K_SERVICE") or os.getenv("DEMO_PROJECT") or
            os.getenv("INVITE_SHA256") or settings.selected_provider == "gemini") and not invited():
        return
    if os.getenv("DEMO_PROJECT"):
        st.info("Live Gemini demo · Synthetic inputs are sent to Google. "
                "Temporary sessions reset when the server restarts. "
                "Shared limits: 5 requests/min and 80/day (UTC). "
                "Use the recorded runs above if the live model is unavailable.")
    if settings.selected_provider == "gemini" and not (
        settings.resolved_gemini_api_key and settings.GEMINI_MODEL
    ):
        st.error(
            "Gemini configuration incomplete. Set a model and key or use LLM_PROVIDER=mock."
        )
        return
    try:
        prepare_database(settings.DATABASE_URL)
    except Exception:
        st.error(
            "Could not start the training database. The recorded runs above remain available."
        )
        return
    if settings.selected_provider == "mock":
        st.info(
            "Offline mode · Scripted patient replies and formative feedback. Start with the chest-pain case for the full tool sequence."
        )
    else:
        st.caption(
            f"Dialogue provider · {settings.selected_provider} | Synthetic inputs only"
        )
    initialize_view()
    render_session()
    active_state = st.session_state.encounter_state
    with st.container(border=True):
        st.caption("TRAINING WORKFLOW")
        setup_col, encounter_col, feedback_col = st.columns(3)
        setup_col.markdown("**1  Choose training**")
        setup_col.caption(
            "Ready" if not st.session_state.patient_id else "Case selected"
        )
        encounter_col.markdown("**2  Clinical encounter**")
        encounter_col.caption(
            active_state["current_stage"].replace("_", " ").title()
            if active_state
            else (
                "Ready to begin"
                if st.session_state.patient_id
                else "Waiting for a case"
            )
        )
        feedback_col.markdown("**3  Formative feedback**")
        feedback_col.caption(
            "Available" if st.session_state.assessment else "Pending completion"
        )

    tab_names = ["Setup", "Encounter", "Feedback"]
    if settings.is_instructor:
        tab_names.append("Instructor")
    tabs = st.tabs(tab_names)
    tab1, tab2, tab3 = tabs[:3]
    instructor_tab = tabs[3] if settings.is_instructor else None

    with tab1:
        render_setup()
    with tab2:
        render_encounter()
    with tab3:
        render_feedback()
    if instructor_tab is not None:
        with instructor_tab:
            render_instructor()


if __name__ == "__main__":
    main()
