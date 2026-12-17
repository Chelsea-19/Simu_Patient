import streamlit as st

from app.streamlit_services import (
    get_encounter_state_logic,
)


def render_learner_case(case: dict) -> None:
    """Render only fields allowed by LearnerVisibleCase."""
    st.write(f"**Age:** {case.get('age')} | **Gender:** {case.get('gender')}")
    st.write(f"**Encounter setting:** {case.get('encounter_setting')}")
    st.write(f"**Chief complaint:** {case.get('chief_complaint')}")
    st.write(f"**Opening statement:** {case.get('opening_statement')}")


def render_key_value_result(result: dict) -> None:
    """Render structured clinical evidence as readable rows, never as raw learner JSON."""
    rows = []
    for key, value in result.items():
        if isinstance(value, dict):
            for child_key, child_value in value.items():
                rows.append(
                    {
                        "Finding": (
                            f"{key.replace('_', ' ').title()} / "
                            f"{child_key.replace('_', ' ').title()}"
                        ),
                        "Result": str(child_value),
                    }
                )
        elif isinstance(value, list):
            rows.append(
                {
                    "Finding": key.replace("_", " ").title(),
                    "Result": ", ".join(map(str, value)),
                }
            )
        else:
            rows.append(
                {"Finding": key.replace("_", " ").title(), "Result": str(value)}
            )
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)


def render_feedback_items(label: str, items: list[str], empty_text: str) -> None:
    st.markdown(f"**{label}**")
    if items:
        for item in items:
            st.markdown(f"- {item}")
    else:
        st.caption(empty_text)


def refresh_encounter_state() -> dict | None:
    session_id = st.session_state.encounter_session_id
    if not session_id:
        return None
    state = get_encounter_state_logic(session_id)
    st.session_state.encounter_state = state
    return state


def handle_tool_result(result: dict) -> None:
    st.session_state.last_tool_result = result
    refresh_encounter_state()
    if result["tool_name"] != "finish_encounter":
        st.rerun()
    if result["status"] == "success":
        st.success(result["learner_message"])
    elif result["status"] == "duplicate":
        st.info(result["learner_message"])
    else:
        st.warning(result["learner_message"])


def activate_patient(patient: dict, encounter: dict | None = None) -> None:
    """Publish the next patient only once all initialization has succeeded."""
    st.session_state.update(
        scoring_failed=False,
        patient_id=patient["id"],
        learner_case=patient["case"],
        chat_history=[{"role": "assistant", "content": patient["opening_statement"]}],
        assessment=None,
        encounter_session_id=encounter["session_id"] if encounter else None,
        encounter_state=encounter,
        last_tool_result=None,
        progress_report=None,
    )
