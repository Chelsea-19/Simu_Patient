from pathlib import Path

from streamlit.testing.v1 import AppTest

from evaluation.run_workflow_evaluation import SAFE_PLAN, UNSAFE_HOME_PLAN


def test_full_browser_session_from_case_to_retry(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'ui.db').as_posix()}")
    at = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "streamlit_app.py"),
        default_timeout=40,
    ).run()

    def widget(items, name):
        return next(x for x in items if x.label == name)

    def click(name):
        button = widget(at.button, name)
        assert not button.disabled
        button.click().run()
        assert not at.exception

    def submit(plan):
        widget(at.text_input, "Disposition").set_value(plan["disposition"])
        widget(at.text_area, "Initial management").set_value(plan["initial_management"])
        widget(at.text_area, "Safety-net advice").set_value(plan["safety_net"])
        click("Submit management plan")
        click("Finish encounter and evaluate")

    click("Start structured encounter")
    sid = at.session_state["encounter_session_id"]
    assert widget(at.button, "Request vital signs").disabled
    at.chat_input[0].set_value("When did this start?").run()
    click("Request vital signs")
    click("Order selected laboratory test")
    widget(at.text_area, "Diagnoses").set_value("acute coronary syndrome")
    click("Submit differential")
    submit(UNSAFE_HOME_PLAN)
    assert (
        at.session_state["encounter_state"]["assessment_status"] == "blocked_by_safety"
    )
    assert not at.session_state["assessment"]
    click("Order ECG")
    submit(SAFE_PLAN)
    assert at.session_state["encounter_state"]["current_stage"] == "COMPLETED"
    assert at.session_state["assessment"]["learning_profile"]
    click("Start focused retry")
    assert at.session_state["encounter_state"]["retry_of_session_id"] == sid
    assert not widget(at.text_input, "Disposition").value


def test_mock_duration_comes_from_the_selected_case(monkeypatch, tmp_path):
    from app import streamlit_services as api

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'mock.db').as_posix()}")
    api.ensure_db_ready()
    case = api.create_patient_from_case_logic("asthma_exacerbation_001")
    assert api.consultation_chat_logic(case["id"], "How long?", []) == "1 day"
