import streamlit as st

from app.streamlit_services import (
    export_case_validation_logic,
    export_teacher_dashboard_logic,
    get_instructor_case_view_logic,
    get_teacher_dashboard_logic,
    list_case_templates_for_validation_logic,
    validate_case_template_logic,
)


def render_instructor() -> None:
    st.header("Instructor Workspace")
    st.warning(
        "This view contains hidden case facts and must not be shown to learners."
    )
    st.subheader("Learner progress")

    try:
        all_dashboard = get_teacher_dashboard_logic()
        learner_options = ["All local learners"] + all_dashboard["available_learners"]
        selected_learner = st.selectbox("Learner record filter", learner_options)
        learner_filter = (
            None if selected_learner == "All local learners" else selected_learner
        )
        dashboard = (
            all_dashboard
            if learner_filter is None
            else get_teacher_dashboard_logic(learner_filter)
        )
        records = dashboard["records"]
        st.caption(
            f"{len(records)} structured session(s) | formative teaching support only"
        )
        if records:
            st.dataframe(
                [
                    {
                        "session_id": record["session_id"],
                        "learner_id": record["learner_id"],
                        "case": record["case_id"],
                        "stage": record["current_stage"],
                        "score": record["overall_score"],
                        "hints": len(record["hints_used"]),
                        "safety_events": len(record["safety_events"]),
                        "retry_of": record["retry_of_session_id"],
                    }
                    for record in records
                ],
                use_container_width=True,
                hide_index=True,
            )
            selected_session = st.selectbox(
                "Training session",
                [record["session_id"] for record in records],
            )
            selected_record = next(
                record for record in records if record["session_id"] == selected_session
            )
            score_col, hint_col, time_col = st.columns(3)
            score_col.metric(
                "Formative score",
                selected_record["overall_score"]
                if selected_record["overall_score"] is not None
                else "Not assessed",
            )
            hint_col.metric("Hints used", len(selected_record["hints_used"]))
            time_col.metric("Simulated time", f"{selected_record['elapsed_time']} min")
            st.markdown(
                "**Safety events:** "
                + (", ".join(selected_record["safety_events"]) or "None")
            )
            if selected_record["dimension_scores"]:
                st.dataframe(
                    [
                        {"dimension": name.replace("_", " ").title(), "score": score}
                        for name, score in selected_record["dimension_scores"].items()
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            with st.expander("Complete Action Trace", expanded=False):
                st.dataframe(
                    [
                        {
                            "timestamp": entry["timestamp"],
                            "stage": entry["stage"],
                            "tool": entry["tool_name"],
                            "input": entry["natural_language_input"],
                            "status": entry["result_summary"].get("status"),
                            "hint": entry["hint_level"],
                            "safety": "; ".join(entry["safety_event"]),
                            "score_event": entry["score_event"],
                        }
                        for entry in selected_record["action_trace"]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            if selected_record["progress_report"]:
                progress = selected_record["progress_report"]
                st.subheader("First vs Second Attempt")
                st.write(
                    f"**Total:** {progress['first_total_score']} -> "
                    f"{progress['second_total_score']}"
                )
                st.dataframe(
                    [
                        {"dimension": name.replace("_", " ").title(), "change": change}
                        for name, change in progress["dimension_changes"].items()
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
                st.write(
                    "**Resolved safety omissions:**",
                    progress["safety_critical_omissions_change"]["resolved"]
                    or ["None"],
                )
                st.caption(progress["interpretation"])
        else:
            st.info(
                "No structured training records are available for this learner filter."
            )

        export_col1, export_col2 = st.columns(2)
        export_col1.download_button(
            "Download Teacher Report (Markdown)",
            data=export_teacher_dashboard_logic(learner_filter, format="markdown"),
            file_name=f"teacher_report_{learner_filter or 'all'}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        export_col2.download_button(
            "Download Teacher Report (JSON)",
            data=export_teacher_dashboard_logic(learner_filter, format="json"),
            file_name=f"teacher_report_{learner_filter or 'all'}.json",
            mime="application/json",
            use_container_width=True,
        )
    except Exception as e:
        st.error(f"Teacher dashboard failed: {e}")

    st.divider()
    st.subheader("YAML case template validator")
    try:
        validation_templates = list_case_templates_for_validation_logic()
        template_labels = {
            f"{item['title']} ({item['case_id']})": item["case_id"]
            for item in validation_templates
        }
        validation_label = st.selectbox("YAML template", list(template_labels))
        if st.button("Validate YAML Template", use_container_width=True):
            st.session_state.case_validation_result = validate_case_template_logic(
                template_labels[validation_label]
            )
        validation = st.session_state.case_validation_result
        if validation:
            if validation["valid"]:
                st.success("Schema and blocking validation checks passed.")
            else:
                st.error("Template validation failed. Review error-level findings.")
            st.write("**Metadata:**", validation["metadata"])
            issues = [
                {**issue, "category": category}
                for category, category_issues in (
                    ("schema", validation["schema_issues"]),
                    ("hidden", validation["hidden_rule_issues"]),
                    ("safety", validation["safety_rule_issues"]),
                )
                for issue in category_issues
            ]
            st.dataframe(issues, use_container_width=True, hide_index=True)
            st.subheader("Learner-visible preview")
            st.dataframe(
                [validation["learner_preview"]],
                use_container_width=True,
                hide_index=True,
            )
            validation_col1, validation_col2 = st.columns(2)
            validation_col1.download_button(
                "Download Validation (Markdown)",
                data=export_case_validation_logic(validation, format="markdown"),
                file_name=f"validation_{validation['case_id']}.md",
                mime="text/markdown",
                use_container_width=True,
            )
            validation_col2.download_button(
                "Download Validation (JSON)",
                data=export_case_validation_logic(validation, format="json"),
                file_name=f"validation_{validation['case_id']}.json",
                mime="application/json",
                use_container_width=True,
            )
    except Exception as e:
        st.error(f"Case template validation failed: {e}")

    st.divider()
    st.subheader("Instructor-only current case review")
    if not st.session_state.patient_id:
        st.info("Initialize a case to review its instructor-only state.")
    else:
        try:
            instructor_view = get_instructor_case_view_logic(
                st.session_state.patient_id
            )
            with st.expander("Full case blueprint"):
                st.json(instructor_view.full_case.model_dump(mode="json"))
            with st.expander("Rubric"):
                st.json(instructor_view.rubric)
            with st.expander("Learner action trace"):
                st.json(instructor_view.learner_action_trace)
            with st.expander("Unlock history"):
                st.json(instructor_view.unlock_history)
            with st.expander("Scoring evidence"):
                st.json(instructor_view.scoring_evidence)
        except Exception as e:
            st.error(f"Instructor view failed: {e}")
