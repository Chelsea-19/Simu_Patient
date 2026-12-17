import streamlit as st

from app.core.config import get_settings
from app.streamlit_services import (
    compare_learning_progress_logic,
    get_consultation_history_logic,
    get_encounter_state_logic,
    get_learner_case_logic,
    get_learning_diagnosis_logic,
)


def initialize_view() -> None:
    settings = get_settings()
    if "patient_id" not in st.session_state:
        st.session_state.patient_id = None
    if "learner_case" not in st.session_state:
        st.session_state.learner_case = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "assessment" not in st.session_state:
        st.session_state.assessment = None
    if "encounter_session_id" not in st.session_state:
        st.session_state.encounter_session_id = None
    if "encounter_state" not in st.session_state:
        st.session_state.encounter_state = None
    if "last_tool_result" not in st.session_state:
        st.session_state.last_tool_result = None
    if "progress_report" not in st.session_state:
        st.session_state.progress_report = None
    if "confirm_session_reset" not in st.session_state:
        st.session_state.confirm_session_reset = False
    if settings.is_instructor and "case_validation_result" not in st.session_state:
        st.session_state.case_validation_result = None


def reset_current_session() -> None:
    """Clear only the active learner session after explicit confirmation."""
    st.session_state.patient_id = None
    st.session_state.learner_case = None
    st.session_state.chat_history = []
    st.session_state.assessment = None
    st.session_state.encounter_session_id = None
    st.session_state.encounter_state = None
    st.session_state.last_tool_result = None
    st.session_state.progress_report = None
    st.session_state.confirm_session_reset = False
    if get_settings().is_instructor:
        st.session_state.case_validation_result = None


def provider_model_label() -> str:
    settings = get_settings()
    if settings.selected_provider == "gemini":
        return settings.GEMINI_MODEL
    if settings.selected_provider == "ollama":
        return settings.OLLAMA_MODEL
    return "mock:deterministic"


def render_session() -> None:
    settings = get_settings()
    st.sidebar.title("Session")
    st.sidebar.success("Ready for training")

    active_state = st.session_state.encounter_state
    if active_state:
        st.sidebar.metric(
            "Current stage", active_state["current_stage"].replace("_", " ").title()
        )
        st.sidebar.caption(f"Elapsed time: {active_state['elapsed_time']} min")
    elif st.session_state.patient_id:
        st.sidebar.info("Patient ready. Continue in Clinical Encounter.")
    else:
        st.sidebar.caption("Choose a case to begin a new training session.")

    with st.sidebar.expander("Resume a saved encounter"):
        resume_session_id = st.text_input("Session ID", key="resume_session_id")
        st.caption("Paste the encounter session ID shown during training.")
        if st.button(
            "Resume encounter",
            disabled=not resume_session_id.strip(),
            use_container_width=True,
        ):
            try:
                restored = get_encounter_state_logic(resume_session_id.strip())
                learner_case = get_learner_case_logic(restored["patient_id"])
                st.session_state.patient_id = restored["patient_id"]
                st.session_state.learner_case = learner_case.model_dump(mode="json")
                st.session_state.chat_history = get_consultation_history_logic(
                    restored["patient_id"]
                )
                try:
                    learning = get_learning_diagnosis_logic(restored["session_id"])
                    st.session_state.assessment = {
                        "score": learning["profile"]["overall_score"],
                        "latency_ms": 0,
                        "model_used": "persisted learning profile",
                        "feedback": "Restored session-level formative learning diagnosis.",
                        "learning_profile": learning["profile"],
                        "remediation_plan": learning["remediation_plan"],
                    }
                except KeyError:
                    st.session_state.assessment = None
                st.session_state.encounter_session_id = restored["session_id"]
                st.session_state.encounter_state = restored
                st.session_state.last_tool_result = None
                if restored.get("retry_of_session_id") and st.session_state.assessment:
                    st.session_state.progress_report = compare_learning_progress_logic(
                        restored["retry_of_session_id"],
                        restored["session_id"],
                    )
                else:
                    st.session_state.progress_report = None
                st.rerun()
            except Exception as e:
                st.error(f"Could not resume encounter: {e}")

    with st.sidebar.expander("System and data details"):
        st.markdown(f"**Provider:** `{settings.selected_provider}`")
        st.markdown(f"**Model:** `{provider_model_label()}`")
        st.markdown(f"**Role:** `{settings.APP_ROLE}`")
        st.caption(
            "Session data is saved to local SQLite. On Streamlit Community Cloud, "
            "it resets when the app sleeps."
        )

    st.sidebar.divider()
    if st.sidebar.button("Reset session data", use_container_width=True):
        st.session_state.confirm_session_reset = True

    if st.session_state.confirm_session_reset:
        st.sidebar.warning(
            "This clears the active patient, encounter, chat, and feedback from this view."
        )
        reset_col, cancel_col = st.sidebar.columns(2)
        if reset_col.button("Confirm reset", type="primary", use_container_width=True):
            reset_current_session()
            st.rerun()
        if cancel_col.button("Cancel", use_container_width=True):
            st.session_state.confirm_session_reset = False
            st.rerun()
