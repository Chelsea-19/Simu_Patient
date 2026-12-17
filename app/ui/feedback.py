import json

import streamlit as st

from app.streamlit_services import (
    start_focused_retry_logic,
)
from app.ui.common import (
    activate_patient,
    render_feedback_items,
)


def render_feedback() -> None:
    if not st.session_state.assessment:
        st.header("Formative Feedback")
        st.info(
            "Finish the clinical encounter to generate a trace-grounded learning report."
        )
    else:
        result = st.session_state.assessment
        learning_profile = result.get("learning_profile")
        remediation_plan = result.get("remediation_plan")
        st.header("Formative Feedback")
        st.caption(
            "Use this report to identify the next specific skill to practice. It is not a clinical credential."
        )

        score_col, feedback_col = st.columns([1, 2])
        with score_col:
            with st.container(border=True):
                st.metric("Overall formative score", f"{result.get('score', 0)}/100")
        with feedback_col:
            st.info(result.get("feedback", "No feedback provided."))

        with st.expander("Assessment details"):
            detail_col1, detail_col2 = st.columns(2)
            detail_col1.write(f"**Model:** {result.get('model_used', 'N/A')}")
            detail_col2.write(f"**Latency:** {result.get('latency_ms', 0):.0f} ms")

        st.subheader("Performance by dimension")
        dimension_metrics = [
            ("History taking", result.get("history_taking_score", 0)),
            ("Communication", result.get("communication_score", 0)),
            ("Clinical reasoning", result.get("clinical_reasoning_score", 0)),
            ("Empathy", result.get("empathy_score", 0)),
            ("Closure", result.get("closure_score", 0)),
        ]
        first_metric_row = st.columns(3)
        second_metric_row = st.columns(2)
        for metric_col, (label, score) in zip(first_metric_row, dimension_metrics[:3]):
            metric_col.metric(label, f"{score}/100")
        for metric_col, (label, score) in zip(second_metric_row, dimension_metrics[3:]):
            metric_col.metric(label, f"{score}/100")

        if learning_profile:
            st.subheader("Trace-grounded learning profile")
            dimension_rows = [
                {
                    "dimension": name.replace("_", " ").title(),
                    "score": detail["score"],
                    "deterministic_base": detail["deterministic_score"],
                    "qualitative_adjustment": detail["qualitative_adjustment"],
                    "omissions": "; ".join(detail["omissions"]),
                    "risks": "; ".join(detail["risks"]),
                }
                for name, detail in learning_profile["dimensions"].items()
            ]
            st.dataframe(dimension_rows, use_container_width=True, hide_index=True)

            with st.expander("Scoring evidence and targeted practice", expanded=False):
                for name, detail in learning_profile["dimensions"].items():
                    st.markdown(
                        f"**{name.replace('_', ' ').title()} - {detail['score']}/100**"
                    )
                    render_feedback_items(
                        "Evidence",
                        detail["scoring_evidence"],
                        "No scoring evidence recorded.",
                    )
                    render_feedback_items(
                        "Strengths", detail["strengths"], "No confirmed strength yet."
                    )
                    render_feedback_items(
                        "Omissions", detail["omissions"], "No deterministic omission."
                    )
                    render_feedback_items(
                        "Risks", detail["risks"], "No dimension-specific risk."
                    )
                    render_feedback_items(
                        "Practice",
                        detail["recommended_practice"],
                        "No practice task generated.",
                    )

        if remediation_plan:
            st.subheader("Personalized remediation plan")
            with st.container(border=True):
                st.write(
                    f"**Learning objective:** {remediation_plan['learning_objective']}"
                )
                st.write(
                    "**Priority skills:** "
                    + ", ".join(
                        skill.replace("_", " ")
                        for skill in remediation_plan["priority_skills"]
                    )
                )
                render_feedback_items(
                    "Actions to practice",
                    remediation_plan["specific_actions_to_practice"],
                    "No focused action generated.",
                )
                st.write(f"**Hint policy:** {remediation_plan['hint_policy']}")
                render_feedback_items(
                    "Success criteria",
                    remediation_plan["success_criteria"],
                    "No criteria generated.",
                )

            current_state = st.session_state.encounter_state
            can_start_retry = bool(
                current_state
                and current_state["current_stage"] == "COMPLETED"
                and not current_state.get("retry_of_session_id")
            )
            if st.button(
                "Start focused retry",
                type="primary",
                disabled=not can_start_retry,
                use_container_width=True,
            ):
                try:
                    retry = start_focused_retry_logic(current_state["session_id"])
                    patient = retry["patient"]
                    encounter = retry["encounter"]
                    activate_patient(patient, encounter)
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not start focused retry: {e}")

        if st.session_state.progress_report:
            progress = st.session_state.progress_report
            st.subheader("Focused retry progress")
            score_col1, score_col2 = st.columns(2)
            score_col1.metric("First round", progress["first_total_score"])
            score_col2.metric(
                "Second round",
                progress["second_total_score"],
                delta=progress["second_total_score"] - progress["first_total_score"],
            )
            st.dataframe(
                [
                    {"dimension": name.replace("_", " ").title(), "change": change}
                    for name, change in progress["dimension_changes"].items()
                ],
                use_container_width=True,
                hide_index=True,
            )
            safety_change = progress["safety_critical_omissions_change"]
            st.markdown(
                "**Resolved safety omissions:** "
                + (", ".join(safety_change["resolved"]) or "None")
            )
            st.markdown(
                "**Remaining safety omissions:** "
                + (", ".join(safety_change["second_round"]) or "None")
            )
            st.write(
                f"**Hints:** {progress['first_hints_used']} -> {progress['second_hints_used']} | "
                f"**Time:** {progress['first_completion_time']} -> "
                f"{progress['second_completion_time']} min"
            )
            st.markdown(
                "**Still needs improvement:** "
                + (
                    ", ".join(
                        item.replace("_", " ")
                        for item in progress["still_needs_improvement"]
                    )
                    or "No dimension below the current threshold"
                )
            )
            st.caption(progress["interpretation"])

        st.download_button(
            "Download learner formative report",
            data=json.dumps(result, ensure_ascii=False, indent=2),
            file_name=f"formative_report_{st.session_state.encounter_session_id or 'consultation'}.json",
            mime="application/json",
            use_container_width=True,
        )
