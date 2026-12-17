import streamlit as st

from app.streamlit_services import (
    consultation_chat_logic,
    evaluate_consultation_logic,
    export_learner_case_logic,
)
from app.ui.actions import render_actions, render_assessment
from app.ui.common import (
    refresh_encounter_state,
    render_learner_case,
)
from app.ui.trace import render_trace


def render_encounter() -> None:
    if not st.session_state.patient_id:
        st.header("Clinical Encounter")
        st.info("Choose a training case in Setup to unlock the encounter workspace.")
    else:
        state = refresh_encounter_state()
        st.header("Clinical Encounter")
        st.caption(
            "Interview the patient, gather evidence, document your reasoning, and make a safe plan."
        )

        if state:
            with st.container(border=True):
                stage_col, time_col = st.columns(2)
                stage_col.metric(
                    "Current stage",
                    state["current_stage"].replace("_", " ").title(),
                )
                time_col.metric("Elapsed time", f"{state['elapsed_time']} min")
                st.caption(f"Session ID: `{state['session_id']}`")
            if state.get("assessment_status") == "blocked_by_safety":
                st.error(
                    "Safety review blocked completion. Reassess the unresolved risk, essential "
                    "investigations, disposition, and escalation plan before trying again."
                )
            if state.get("focused_retry"):
                st.info(
                    "Focused Retry: practice "
                    + ", ".join(
                        skill.replace("_", " ") for skill in state["focus_skills"]
                    )
                )
                st.caption(
                    f"Focused history turns: {len(state['questions_asked'])}/"
                    f"{state['history_turn_limit']}"
                )
        else:
            st.info(
                "Random-patient mode supports chat only. Use a YAML case for structured clinical tools."
            )

        with st.expander("Learner-visible case summary"):
            render_learner_case(st.session_state.learner_case)
            evidence = state["evidence_unlocked"] if state else []
            if evidence:
                st.write("**Unlocked evidence:**")
                for item in evidence:
                    st.markdown(f"**{item.get('label')}**")
                    st.write(item.get("value"))
            else:
                st.caption("No evidence has been unlocked yet.")

            safe_export = export_learner_case_logic(st.session_state.patient_id)
            st.download_button(
                "Download learner case summary",
                data=safe_export,
                file_name=f"learner_case_{st.session_state.patient_id}.json",
                mime="application/json",
                use_container_width=True,
            )

        st.subheader("Patient interview")
        chat_container = st.container(height=400)
        for msg in st.session_state.chat_history:
            with chat_container.chat_message(msg["role"]):
                st.write(msg["content"])

        history_limit_reached = bool(
            state
            and state.get("focused_retry")
            and state.get("history_turn_limit")
            and len(state["questions_asked"]) >= state["history_turn_limit"]
        )
        if history_limit_reached:
            st.info(
                "Focused history limit reached. Continue with examination and investigations."
            )
        if prompt := st.chat_input(
            "Ask one focused question at a time",
            disabled=history_limit_reached
            or bool(state and state["assessment_status"] in {"ready", "completed"}),
        ):
            with chat_container.chat_message("user"):
                st.write(prompt)

            with st.spinner("Patient is thinking..."):
                try:
                    reply = consultation_chat_logic(
                        patient_id=st.session_state.patient_id,
                        user_input=prompt,
                        history=st.session_state.chat_history,
                        encounter_session_id=st.session_state.encounter_session_id,
                    )
                    st.session_state.chat_history.extend(
                        [
                            {"role": "user", "content": prompt},
                            {"role": "assistant", "content": reply},
                        ]
                    )
                    if st.session_state.encounter_session_id:
                        state = refresh_encounter_state()
                        st.rerun()
                    with chat_container.chat_message("assistant"):
                        st.write(reply)
                except Exception:
                    st.error(
                        "The provider could not answer. Your question was not added to this view. Please retry."
                    )

        if state:
            if state["assessment_status"] == "completed":
                st.success(
                    "Encounter complete. Open Feedback to review the trace and retry."
                )
            elif state["assessment_status"] == "ready":
                render_assessment(state)
            else:
                render_actions(state)
            render_trace(state["session_id"])

        elif st.button(
            "Finish consultation and evaluate",
            type="primary",
            use_container_width=True,
        ):
            with st.spinner("Analyzing consultation transcript..."):
                try:
                    result = evaluate_consultation_logic(
                        patient_id=st.session_state.patient_id,
                        history=st.session_state.chat_history,
                    )
                    st.session_state.assessment = result.model_dump()
                    st.success("Evaluation complete. Open Formative Feedback.")
                except Exception as e:
                    st.error(f"Evaluation failed: {e}")
