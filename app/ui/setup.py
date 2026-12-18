import streamlit as st

from app.core.config import get_settings
from app.services.case_capability import classify_case_capability
from app.streamlit_services import (
    create_patient_from_case_logic,
    create_patient_logic,
    list_case_templates_logic,
    start_encounter_logic,
)
from app.ui.common import (
    activate_patient,
    render_learner_case,
)


def render_setup() -> None:
    settings = get_settings()
    st.header("Choose a Training Case")
    st.caption(
        "Start with a structured case for the complete evidence, safety, and feedback workflow."
    )
    if st.session_state.patient_id:
        st.success(
            "Patient ready. Open Encounter to begin or continue the consultation."
        )
        with st.expander("Current learner-visible case summary"):
            render_learner_case(st.session_state.learner_case)
            if st.session_state.encounter_session_id:
                st.caption(
                    f"Encounter session: {st.session_state.encounter_session_id}"
                )

    patient_mode = st.radio(
        "Training mode",
        ["Case template", "Random patient"],
        horizontal=True,
    )

    if patient_mode == "Random patient":
        st.info(
            "Random patients support conversational practice only. Use a case template for clinical tools and trace-grounded feedback."
        )
        with st.container(border=True):
            st.subheader("Describe the patient")
            seed_text = st.text_area(
                "Clinical scenario",
                placeholder="Example: A 45-year-old man with sudden chest pain for two hours.",
                help="Enter a short, synthetic scenario. Do not include real patient information.",
            )

        if st.button(
            "Generate random patient", type="primary", use_container_width=True
        ):
            if not seed_text:
                st.error("Enter a clinical scenario before generating the patient.")
            else:
                with st.spinner(
                    f"Generating clinical profile using {settings.selected_provider}..."
                ):
                    try:
                        data = create_patient_logic(
                            seed_text=seed_text,
                            template_id=None,
                        )
                        activate_patient(data)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Patient generation failed: {e}")
    else:
        try:
            cases = list_case_templates_logic()
        except Exception as e:
            cases = []
            st.error(f"Could not load case templates: {e}")

        capabilities = {
            case.case_id: classify_case_capability(case) for case in cases
        }
        case_options = {
            f"{case.title} ({case.case_id}) — {capabilities[case.case_id].label}": case.case_id
            for case in cases
        }
        selected_label = None
        selected_case = None
        learner_id = "demo_learner"
        training_goal = "Focused history, evidence gathering, clinical reasoning, and safe management"
        with st.container(border=True):
            st.subheader("Case and learning objective")
            if case_options:
                labels = list(case_options)
                initial = next(
                    (
                        i
                        for i, label in enumerate(labels)
                        if case_options[label] == "chest_pain_001"
                    ),
                    0,
                )
                selected_label = st.selectbox("Case template", labels, index=initial)
                selected_case = next(
                    case
                    for case in cases
                    if case.case_id == case_options[selected_label]
                )
                selected_capability = capabilities[selected_case.case_id]
                case_col, learner_col = st.columns(2)
                with case_col:
                    st.markdown("**Learner-visible case preview**")
                    st.write(selected_case.chief_complaint)
                    st.caption(
                        f"{selected_case.specialty.replace('_', ' ').title()} | "
                        f"{selected_case.demographics.age}-year-old "
                        f"{selected_case.demographics.gender} | {selected_case.difficulty} | "
                        f"{selected_capability.label}"
                    )
                    if selected_capability.tier == "interview_only":
                        st.info(
                            "Interview-only case: structured vital signs, physical exams, "
                            "and investigations are not configured for this template. "
                            "Complete the consultation interview and conclude for transcript assessment."
                        )
                with learner_col:
                    learner_id = st.text_input(
                        "Learner ID",
                        value="demo_learner",
                        help="Used to group local formative progress records.",
                    )
                    training_goal = st.text_area(
                        "Training goal",
                        value=training_goal,
                        height=100,
                    )
            else:
                st.info("No case templates are available.")

        if st.button(
            "Start structured encounter",
            type="primary",
            disabled=selected_case is None,
            use_container_width=True,
        ):
            with st.spinner("Initializing standardized case..."):
                try:
                    data = create_patient_from_case_logic(case_options[selected_label])

                    encounter = start_encounter_logic(
                        patient_id=data["id"],
                        learner_id=learner_id.strip() or "demo_learner",
                        case_id=selected_case.case_id,
                        training_goal=training_goal.strip()
                        or "Clinical reasoning practice",
                        difficulty=selected_case.difficulty,
                    )
                    activate_patient(data, encounter)
                    st.rerun()
                except Exception as e:
                    st.error(f"Case initialization failed: {e}")
