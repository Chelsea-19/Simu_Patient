"""Verify template capability tiering and UI/router alignment across all 20 templates."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import streamlit_services as api
from app.services.case_capability import classify_case_capability, summarize_template_capabilities
from app.services.case_loader import load_case_templates


APP_PATH = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def _widget(items, label):
    return next(item for item in items if item.label == label)


def test_template_capability_summary_counts():
    summary = summarize_template_capabilities()
    assert summary["total_templates"] == 20
    assert summary["can_enter_examination"] == 1
    assert summary["can_enter_differential"] == 1
    assert summary["can_complete_assessment"] == 20
    assert summary["full_clinical_tools_cases"] == ["chest_pain_001"]
    assert len(summary["interview_only_cases"]) == 19


def test_interview_only_router_wrapup_and_policy(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'cap.db').as_posix()}")
    api.ensure_db_ready()

    full_patient = api.create_patient_from_case_logic("chest_pain_001")
    full_enc = api.start_encounter_logic(
        patient_id=full_patient["id"],
        learner_id="learner_a",
        case_id="chest_pain_001",
        training_goal="test",
        difficulty="intermediate",
    )
    api.consultation_chat_logic(
        full_patient["id"], "When did it start?", [], encounter_session_id=full_enc["session_id"]
    )
    rejected = api.finish_interview_only_logic(full_enc["session_id"])
    assert rejected["status"] == "error"
    assert api.get_encounter_state_logic(full_enc["session_id"])["current_stage"] == "HISTORY_TAKING"

    io_patient = api.create_patient_from_case_logic("asthma_exacerbation_001")
    io_enc = api.start_encounter_logic(
        patient_id=io_patient["id"],
        learner_id="learner_a",
        case_id="asthma_exacerbation_001",
        training_goal="focused interview",
        difficulty="intermediate",
    )
    sid = io_enc["session_id"]

    # Cannot finish interview-only before asking any history question.
    too_early = api.finish_interview_only_logic(sid)
    assert too_early["status"] == "error"
    assert not api.get_available_tools_logic(sid)["finish_interview_only"]

    # Patient binding stays enforced.
    with pytest.raises(ValueError, match="belong"):
        api.consultation_chat_logic(full_patient["id"], "Hi", [], encounter_session_id=sid)

    reply = api.consultation_chat_logic(io_patient["id"], "How long have you had symptoms?", [], encounter_session_id=sid)
    assert reply.strip()
    assert api.get_available_tools_logic(sid)["finish_interview_only"] is True

    wrapped = api.finish_interview_only_logic(sid)
    assert wrapped["status"] == "success"
    assert wrapped["current_stage"] == "ASSESSMENT"

    assessment = api.evaluate_consultation_logic(
        patient_id=io_patient["id"],
        history=[{"role": "user", "content": "How long?"}, {"role": "assistant", "content": reply}],
        encounter_session_id=sid,
    )
    assert assessment.score >= 0
    assert api.get_encounter_state_logic(sid)["current_stage"] == "COMPLETED"


def test_apptest_menu_matches_router_for_all_20_templates(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'all20.db').as_posix()}")
    cases = list(load_case_templates())
    assert len(cases) == 20

    for case in cases:
        capability = classify_case_capability(case)
        at = AppTest.from_file(APP_PATH, default_timeout=40).run()
        selector = _widget(at.selectbox, "Case template")
        option = next(opt for opt in selector.options if f"({case.case_id})" in opt)
        assert capability.label in option
        selector.select(option).run()
        _widget(at.button, "Start structured encounter").click().run()
        assert not at.exception

        sid = at.session_state["encounter_session_id"]
        at.chat_input[0].set_value("When did your symptoms begin?").run()
        assert not at.exception

        tools = api.get_available_tools_logic(sid)
        assert _widget(at.button, "Request vital signs").disabled is (not tools["vital_signs"])
        assert _widget(at.button, "Perform selected examination").disabled is (not tools["physical_examinations"])
        assert _widget(at.button, "Order ECG").disabled is (not tools["ecg"])
        assert _widget(at.button, "Order selected laboratory test").disabled is (not tools["lab_tests"])
        assert _widget(at.button, "Submit differential").disabled is (not tools["differential"])
        assert _widget(at.button, "Submit management plan").disabled is (not tools["management"])

        info_texts = " ".join(item.value for item in at.info)
        if capability.tier == "interview_only":
            assert "Interview-only" in info_texts
            assert "Request vital signs or perform an examination" not in info_texts
            finish_btn = _widget(at.button, "Finish interview and evaluate")
            assert finish_btn.disabled is (not tools["finish_interview_only"])
        else:
            finish_btn = _widget(at.button, "Finish encounter and evaluate")
            assert finish_btn.disabled is (not tools["finish"])


def test_apptest_interview_only_completes_assessment_cleanly(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'io_ui.db').as_posix()}")
    at = AppTest.from_file(APP_PATH, default_timeout=40).run()
    selector = _widget(at.selectbox, "Case template")
    option = next(opt for opt in selector.options if "(asthma_exacerbation_001)" in opt)
    selector.select(option).run()
    _widget(at.button, "Start structured encounter").click().run()
    assert _widget(at.button, "Finish interview and evaluate").disabled is True

    at.chat_input[0].set_value("How long have you been short of breath?").run()
    finish_btn = _widget(at.button, "Finish interview and evaluate")
    assert finish_btn.disabled is False
    finish_btn.click().run()
    assert not at.exception
    assert at.session_state["encounter_state"]["current_stage"] == "COMPLETED"
    assert at.session_state["assessment"] is not None
