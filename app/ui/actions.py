import streamlit as st

from app.streamlit_services import (
    compare_learning_progress_logic,
    evaluate_consultation_logic,
    finish_encounter_logic,
    finish_interview_only_logic,
    get_available_tools_logic,
    get_case_capability_logic,
    order_ecg_logic,
    order_lab_test_logic,
    perform_physical_exam_logic,
    request_hint_logic,
    request_vital_signs_logic,
    submit_differential_diagnosis_logic,
    submit_management_plan_logic,
)
from app.ui.common import (
    handle_tool_result,
    refresh_encounter_state,
    render_feedback_items,
    render_key_value_result,
)


def render_actions(state: dict) -> None:
    st.divider()
    st.subheader("Clinical actions")
    capability = get_case_capability_logic(state["case_id"])
    interview_only = capability["tier"] == "interview_only"
    if interview_only:
        st.caption(
            "Interview-only template: structured examination and investigation tools are not configured for this case."
        )
        guidance = {
            "CASE_INTRO": "Interview-only case: begin with focused history questions.",
            "HISTORY_TAKING": (
                "Interview-only case: continue history taking and conclude the interview when ready for transcript assessment."
            ),
        }
    else:
        st.caption(
            "Available actions update as the encounter advances. Disabled controls are not yet available."
        )
        guidance = {
            "CASE_INTRO": "Begin with an interview question to unlock the examination tools.",
            "HISTORY_TAKING": "Request vital signs or perform an examination to unlock investigations.",
            "EXAMINATION": "Order an available investigation before entering the differential.",
            "INVESTIGATION": "Submit a differential to unlock the management plan.",
            "CLINICAL_REASONING": "Record a management plan for the safety review.",
            "MANAGEMENT": "Review the evidence and submit the plan for the completion check.",
        }
    st.info(guidance.get(state["current_stage"], "Review the action trace."))
    tools = get_available_tools_logic(state["session_id"])
    observe_col, investigate_col = st.columns(2)

    with observe_col:
        with st.container(border=True):
            st.markdown("**Observe and examine**")
            if st.button(
                "Request vital signs",
                disabled=not tools["vital_signs"],
                use_container_width=True,
            ):
                handle_tool_result(request_vital_signs_logic(state["session_id"]))

            exam_options = tools["physical_examinations"]
            selected_exam = st.selectbox(
                "Physical examination",
                exam_options,
                disabled=not exam_options,
            )
            if st.button(
                "Perform selected examination",
                disabled=not exam_options,
                use_container_width=True,
            ):
                handle_tool_result(
                    perform_physical_exam_logic(state["session_id"], selected_exam)
                )

    with investigate_col:
        with st.container(border=True):
            st.markdown("**Order investigations**")
            if st.button(
                "Order ECG",
                disabled=not tools["ecg"],
                use_container_width=True,
            ):
                handle_tool_result(order_ecg_logic(state["session_id"]))

            lab_options = tools["lab_tests"]
            selected_lab = st.selectbox(
                "Laboratory test",
                lab_options,
                disabled=not lab_options,
            )
            if st.button(
                "Order selected laboratory test",
                disabled=not lab_options,
                use_container_width=True,
            ):
                handle_tool_result(
                    order_lab_test_logic(state["session_id"], selected_lab)
                )

    if st.session_state.last_tool_result:
        last_result = st.session_state.last_tool_result
        with st.expander("Latest clinical tool result", expanded=True):
            st.write(last_result["learner_message"])
            st.write(f"**Status:** {last_result['status']}")
            st.write(f"**Time cost:** {last_result['time_cost']} min")
            safety_review = last_result.get("result", {}).get("safety_review")
            if safety_review:
                if safety_review["decision"] == "block_completion":
                    st.error(safety_review["learner_feedback"])
                else:
                    st.info(safety_review["learner_feedback"])
                render_feedback_items(
                    "Safety review actions",
                    safety_review["missing_critical_actions"],
                    "No safety-critical action gap was identified.",
                )
            elif last_result["result"]:
                render_key_value_result(last_result["result"])
            if safety_review and safety_review["recommended_reflection_questions"]:
                st.write("**Reflection before retrying**")
                for question in safety_review["recommended_reflection_questions"]:
                    st.markdown(f"- {question}")

    st.subheader("Clinical reasoning and plan")
    reasoning_col, management_col = st.columns(2)
    with reasoning_col:
        with st.container(border=True):
            st.markdown("**Differential diagnosis**")
            differential_text = st.text_area(
                "Diagnoses",
                key=f"differential_input_{state['session_id']}",
                placeholder="Enter one diagnosis per line, in priority order.",
                help="You may also separate diagnoses with commas.",
            )
            if st.button(
                "Submit differential",
                disabled=not tools["differential"],
                use_container_width=True,
            ):
                diagnoses = [
                    value.strip()
                    for line in differential_text.splitlines()
                    for value in line.split(",")
                    if value.strip()
                ]
                handle_tool_result(
                    submit_differential_diagnosis_logic(state["session_id"], diagnoses)
                )

    with management_col:
        with st.container(border=True):
            st.markdown("**Management plan**")
            disposition = st.text_input(
                "Disposition",
                key=f"management_disposition_{state['session_id']}",
                placeholder="Example: monitored admission",
            )
            initial_management = st.text_area(
                "Initial management",
                key=f"management_initial_{state['session_id']}",
                placeholder="Immediate treatment and escalation steps",
            )
            safety_net = st.text_area(
                "Safety-net advice",
                key=f"management_safety_net_{state['session_id']}",
                placeholder="Red flags, follow-up, and when to seek urgent care",
            )
            if st.button(
                "Submit management plan",
                disabled=not tools["management"],
                use_container_width=True,
            ):
                handle_tool_result(
                    submit_management_plan_logic(
                        state["session_id"],
                        {
                            "disposition": disposition,
                            "initial_management": initial_management,
                            "safety_net": safety_net,
                        },
                    )
                )

    hint_col, finish_col = st.columns(2)
    with hint_col:
        with st.container(border=True):
            st.markdown("**Need support?**")
            hint_level = st.select_slider("Hint level", options=[1, 2, 3], value=1)
            if st.button("Request hint", use_container_width=True):
                handle_tool_result(request_hint_logic(state["session_id"], hint_level))

    with finish_col:
        with st.container(border=True):
            st.markdown("**Ready for feedback?**")
            if interview_only:
                st.caption(
                    "Ask at least one history question, then finish the interview for transcript assessment."
                )
            else:
                st.caption(
                    "Finish after submitting both your differential and management plan."
                )
        if interview_only:
            if st.button(
                "Finish interview and evaluate",
                disabled=not tools["finish_interview_only"],
                type="primary",
                use_container_width=True,
            ):
                st.session_state.last_tool_result = finish_interview_only_logic(
                    state["session_id"]
                )
                refresh_encounter_state()
                st.rerun()
        elif st.button(
            "Finish encounter and evaluate",
            disabled=not tools["finish"],
            type="primary",
            use_container_width=True,
        ):
            st.session_state.last_tool_result = finish_encounter_logic(
                state["session_id"]
            )
            refresh_encounter_state()
            st.rerun()


def render_assessment(state: dict) -> None:
    if not st.session_state.get("scoring_failed") or st.button("Retry scoring"):
        with st.spinner("Analyzing consultation transcript..."):
            try:
                result = evaluate_consultation_logic(
                    patient_id=st.session_state.patient_id,
                    history=st.session_state.chat_history,
                    encounter_session_id=state["session_id"],
                )
                st.session_state.assessment = result.model_dump()
                completed_state = refresh_encounter_state()
                if completed_state and completed_state.get("retry_of_session_id"):
                    st.session_state.progress_report = compare_learning_progress_logic(
                        completed_state["retry_of_session_id"],
                        completed_state["session_id"],
                    )
                st.session_state.scoring_failed = False
                st.rerun()
            except Exception:
                st.session_state.scoring_failed = True
                st.error("Scoring failed. Retry without resubmitting the plan.")
