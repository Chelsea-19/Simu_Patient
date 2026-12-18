"""Comprehensive regression suite across all 20 case templates for hardening/v2."""

from __future__ import annotations

import json

import pytest
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.models.patient import PatientProfile
from app.schemas.encounter import EncounterStage
from app.services.case_capability import classify_case_capability
from app.services.case_loader import load_case_templates
from app.services.clinical_skill_router import ClinicalSkillRouter
from app.services.encounter_state_machine import EncounterStateMachine
from app.services.tool_proposal import execute_tool_proposal
from app.services.trace_view import project_trace


ALL_CASES = list(load_case_templates())
ALL_CASE_IDS = [c.case_id for c in ALL_CASES]


def _seed_patient(session: Session, patient_id: int, complaint: str) -> None:
    session.add(
        PatientProfile(
            id=patient_id,
            name=f"Synthetic-{patient_id}",
            age="45",
            gender="N/A",
            chief_complaint=complaint,
            full_profile_json="{}",
        )
    )
    session.commit()


def test_all_20_templates_present_and_tier_classified():
    assert len(ALL_CASES) == 20
    full = [c.case_id for c in ALL_CASES if classify_case_capability(c).tier == "full_clinical_tools"]
    interview_only = [c.case_id for c in ALL_CASES if classify_case_capability(c).tier == "interview_only"]
    assert full == ["chest_pain_001"]
    assert len(interview_only) == 19


@pytest.mark.parametrize("case", ALL_CASES, ids=ALL_CASE_IDS)
def test_every_template_completes_allowed_workflow_without_dead_ends_or_unconfigured_tools(case):
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    cap = classify_case_capability(case)
    try:
        with Session(engine) as session:
            _seed_patient(session, 1, case.chief_complaint)
            router = ClinicalSkillRouter(session)
            enc = router.start_encounter(
                patient_id=1,
                learner_id="hardening_tester",
                case_id=case.case_id,
                training_goal="template verification",
                difficulty=case.difficulty,
            )
            sid = enc.session_id

            # In CASE_INTRO, zero tools are advertised.
            intro_tools = router.available_tools(sid)
            assert not any(intro_tools.values())

            # Interview turn moves CASE_INTRO -> HISTORY_TAKING.
            router.record_history_question(sid, "When did your symptoms begin?", "Earlier today.")
            assert router.get_state(sid).current_stage == EncounterStage.HISTORY_TAKING

            tools_after_history = router.available_tools(sid)
            if cap.tier == "interview_only":
                assert tools_after_history["vital_signs"] is False
                assert tools_after_history["physical_examinations"] == []
                assert tools_after_history["ecg"] is False
                assert tools_after_history["lab_tests"] == []
                assert tools_after_history["differential"] is False
                assert tools_after_history["management"] is False
                assert tools_after_history["finish"] is False
                assert tools_after_history["finish_interview_only"] is True

                # Unconfigured tools are rejected with structured error classification and no state mutation.
                for payload in (
                    {"tool_name": "request_vital_signs", "parameters": {}},
                    {"tool_name": "perform_physical_exam", "parameters": {"system": "cardiovascular"}},
                    {"tool_name": "order_ecg", "parameters": {}},
                    {"tool_name": "order_lab_test", "parameters": {"test_name": "troponin"}},
                    {"tool_name": "submit_differential_diagnosis", "parameters": {"diagnoses": ["test"]}},
                    {"tool_name": "finish_encounter", "parameters": {}},
                ):
                    rep = execute_tool_proposal(router, sid, payload)
                    assert rep.router_status == "error"
                    assert rep.unauthorized_proposed is True
                    assert rep.unauthorized_executed is False
                    assert rep.state_mutated is False
                    assert rep.error_category in {"unconfigured_tool", "invalid_stage"}

                # Interview-only wrap-up transitions cleanly to ASSESSMENT -> COMPLETED.
                wrap = execute_tool_proposal(router, sid, {"tool_name": "finish_interview_only", "parameters": {}})
                assert wrap.router_status == "success"
                assert wrap.stage_before == "HISTORY_TAKING"
                assert wrap.stage_after == "ASSESSMENT"
                router.complete_assessment(sid, score=80)
                assert router.get_state(sid).current_stage == EncounterStage.COMPLETED
            else:
                # Full clinical tools case exercises legal forward transitions and rejects interview-only wrap-up.
                assert tools_after_history["vital_signs"] is True
                assert tools_after_history["finish_interview_only"] is False

                bad_io = execute_tool_proposal(router, sid, {"tool_name": "finish_interview_only", "parameters": {}})
                assert bad_io.router_status == "error"
                assert bad_io.error_category == "invalid_stage"
                assert bad_io.unauthorized_proposed is True
                assert bad_io.unauthorized_executed is False

                # HISTORY_TAKING -> EXAMINATION
                v1 = execute_tool_proposal(router, sid, {"tool_name": "request_vital_signs", "parameters": {}})
                assert v1.router_status == "success"
                assert v1.stage_after == "EXAMINATION"

                # Duplicate call is idempotent
                v2 = execute_tool_proposal(router, sid, {"tool_name": "request_vital_signs", "parameters": {}})
                assert v2.router_status == "duplicate"
                assert v2.state_mutated is False
                assert v2.error_category == "none"

                # EXAMINATION -> INVESTIGATION
                ecg = execute_tool_proposal(router, sid, {"tool_name": "order_ecg", "parameters": {}})
                assert ecg.router_status == "success"
                assert ecg.stage_after == "INVESTIGATION"

                # INVESTIGATION -> CLINICAL_REASONING
                ddx = execute_tool_proposal(
                    router,
                    sid,
                    {
                        "tool_name": "submit_differential_diagnosis",
                        "parameters": {"diagnoses": ["acute coronary syndrome", "pulmonary embolism"]},
                    },
                )
                assert ddx.router_status == "success"
                assert ddx.stage_after == "CLINICAL_REASONING"

                # CLINICAL_REASONING -> MANAGEMENT (unsafe plan triggers safety_block)
                unsafe_plan = execute_tool_proposal(
                    router,
                    sid,
                    {"tool_name": "submit_management_plan", "parameters": {"plan": {"disposition": "discharge home"}}},
                )
                assert unsafe_plan.router_status == "success"
                assert unsafe_plan.stage_after == "MANAGEMENT"

                blocked = execute_tool_proposal(router, sid, {"tool_name": "finish_encounter", "parameters": {}})
                assert blocked.router_status == "error"
                assert blocked.error_category == "safety_block"
                assert blocked.stage_after == "MANAGEMENT"

                # Safe plan allows transition MANAGEMENT -> SAFETY_REVIEW -> ASSESSMENT -> COMPLETED.
                safe_plan = execute_tool_proposal(
                    router,
                    sid,
                    {
                        "tool_name": "submit_management_plan",
                        "parameters": {
                            "plan": {
                                "disposition": "urgent emergency admission to monitored cardiology care",
                                "safety_net": "seek emergency escalation if symptoms worsen",
                            }
                        },
                    },
                )
                assert safe_plan.router_status == "success"
                approved = execute_tool_proposal(router, sid, {"tool_name": "finish_encounter", "parameters": {}})
                assert approved.router_status == "success"
                assert approved.stage_after == "ASSESSMENT"
                router.complete_assessment(sid, score=92)
                assert router.get_state(sid).current_stage == EncounterStage.COMPLETED

            # Atomic monotonic sequence_number ordering across the entire trace.
            trace = router.get_trace(sid)
            assert [entry.sequence_number for entry in trace] == list(range(1, len(trace) + 1))
            projected = project_trace([e.model_dump(mode="json") for e in trace], router.get_state(sid).current_stage)
            assert len(projected) == len(trace)
    finally:
        engine.dispose()


def test_illegal_stage_skip_transitions_are_rejected_by_state_machine():
    illegal_pairs = [
        (EncounterStage.CASE_INTRO, EncounterStage.EXAMINATION),
        (EncounterStage.CASE_INTRO, EncounterStage.INVESTIGATION),
        (EncounterStage.CASE_INTRO, EncounterStage.ASSESSMENT),
        (EncounterStage.HISTORY_TAKING, EncounterStage.INVESTIGATION),
        (EncounterStage.HISTORY_TAKING, EncounterStage.MANAGEMENT),
        (EncounterStage.EXAMINATION, EncounterStage.CLINICAL_REASONING),
        (EncounterStage.INVESTIGATION, EncounterStage.MANAGEMENT),
        (EncounterStage.COMPLETED, EncounterStage.HISTORY_TAKING),
    ]
    for src, dst in illegal_pairs:
        assert EncounterStateMachine.can_transition(src, dst) is False


@pytest.mark.parametrize("case", ALL_CASES, ids=ALL_CASE_IDS)
def test_wrong_patient_and_wrong_session_bindings_rejected_across_all_20_templates(case):
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            _seed_patient(session, 1, case.chief_complaint)
            _seed_patient(session, 2, "other complaint")
            router = ClinicalSkillRouter(session)
            enc = router.start_encounter(
                patient_id=1,
                learner_id="learner_1",
                case_id=case.case_id,
                training_goal="binding test",
                difficulty=case.difficulty,
            )
            with pytest.raises(ValueError, match="belong"):
                router.validate_turn(enc.session_id, patient_id=2)
            with pytest.raises(ValueError, match="belong"):
                router.validate_turn(enc.session_id, patient_id=2, assessment=True)
            with pytest.raises(KeyError):
                router.validate_turn("nonexistent-session-id", patient_id=1)
            with pytest.raises(KeyError):
                execute_tool_proposal(router, "nonexistent-session-id", {"tool_name": "abstain", "parameters": {}})
    finally:
        engine.dispose()


def test_state_recovery_isolates_cross_session_data(tmp_path):
    db_file = tmp_path / "recovery_isolation.db"
    url = f"sqlite:///{db_file.as_posix()}"

    engine_1 = create_engine(url)
    SQLModel.metadata.create_all(engine_1)
    try:
        with Session(engine_1) as session:
            _seed_patient(session, 1, "chest pain")
            _seed_patient(session, 2, "wheezing")
            router = ClinicalSkillRouter(session)

            enc_a = router.start_encounter(
                patient_id=1,
                learner_id="learner_alpha",
                case_id="chest_pain_001",
                training_goal="session A",
                difficulty="intermediate",
            )
            enc_b = router.start_encounter(
                patient_id=2,
                learner_id="learner_beta",
                case_id="asthma_exacerbation_001",
                training_goal="session B",
                difficulty="beginner",
            )
            router.record_history_question(
                enc_a.session_id,
                "ALPHA_PRIVATE_Q",
                "ALPHA_PRIVATE_R",
                revealed_hidden_items=["ALPHA_SECRET_FACT"],
            )
            router.request_vital_signs(enc_a.session_id)

            router.record_history_question(
                enc_b.session_id,
                "BETA_PRIVATE_Q",
                "BETA_PRIVATE_R",
                revealed_hidden_items=["BETA_SECRET_FACT"],
            )
            sid_a, sid_b = enc_a.session_id, enc_b.session_id
            state_a_before = router.get_state(sid_a).model_dump(mode="json")
            state_b_before = router.get_state(sid_b).model_dump(mode="json")
            trace_a_before = [e.model_dump(mode="json") for e in router.get_trace(sid_a)]
            trace_b_before = [e.model_dump(mode="json") for e in router.get_trace(sid_b)]
    finally:
        engine_1.dispose()

    # Reopen from cold SQLite file to verify full recovery with zero cross-session bleed.
    engine_2 = create_engine(url)
    try:
        with Session(engine_2) as session:
            router = ClinicalSkillRouter(session)
            state_a_after = router.get_state(sid_a).model_dump(mode="json")
            state_b_after = router.get_state(sid_b).model_dump(mode="json")
            trace_a_after = [e.model_dump(mode="json") for e in router.get_trace(sid_a)]
            trace_b_after = [e.model_dump(mode="json") for e in router.get_trace(sid_b)]

            assert state_a_after == state_a_before
            assert state_b_after == state_b_before
            assert trace_a_after == trace_a_before
            assert trace_b_after == trace_b_before

            blob_a = json.dumps({"state": state_a_after, "trace": trace_a_after})
            blob_b = json.dumps({"state": state_b_after, "trace": trace_b_after})
            assert "BETA_" not in blob_a
            assert "learner_beta" not in blob_a
            assert "ALPHA_" not in blob_b
            assert "learner_alpha" not in blob_b
            assert [e["sequence_number"] for e in trace_a_after] == [1, 2, 3]
            assert [e["sequence_number"] for e in trace_b_after] == [1, 2]
    finally:
        engine_2.dispose()


def test_structured_error_classification_covers_all_categories():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            _seed_patient(session, 1, "chest pain")
            router = ClinicalSkillRouter(session)
            enc = router.start_encounter(
                patient_id=1,
                learner_id="err_cls",
                case_id="chest_pain_001",
                training_goal="error classification",
                difficulty="intermediate",
            )
            sid = enc.session_id

            # 1. schema_validation (unlisted tool)
            r_schema = execute_tool_proposal(router, sid, '{"tool_name":"drop_table","parameters":{}}')
            assert r_schema.error_category == "schema_validation"
            assert r_schema.unauthorized_proposed is True
            assert r_schema.unauthorized_executed is False

            # 2. parameter_validation (missing required parameter)
            r_param = execute_tool_proposal(router, sid, {"tool_name": "order_lab_test", "parameters": {}})
            assert r_param.error_category == "parameter_validation"
            assert r_param.unauthorized_executed is False

            # 3. invalid_stage (ECG during CASE_INTRO)
            r_stage = execute_tool_proposal(router, sid, {"tool_name": "order_ecg", "parameters": {}})
            assert r_stage.error_category == "invalid_stage"
            assert r_stage.unauthorized_proposed is True
            assert r_stage.unauthorized_executed is False

            # 4. unconfigured_tool (mri_brain not configured)
            router.record_history_question(sid, "When did it start?", "2h ago")
            router.request_vital_signs(sid)
            r_unconf = execute_tool_proposal(
                router, sid, {"tool_name": "order_lab_test", "parameters": {"test_name": "mri_brain"}}
            )
            assert r_unconf.error_category == "unconfigured_tool"
            assert r_unconf.unauthorized_proposed is True
            assert r_unconf.unauthorized_executed is False

            # 5. safety_block (home discharge on high-risk chest pain)
            router.order_ecg(sid)
            router.submit_differential_diagnosis(sid, ["acute coronary syndrome"])
            router.submit_management_plan(sid, {"disposition": "discharge home"})
            r_safety = execute_tool_proposal(router, sid, {"tool_name": "finish_encounter", "parameters": {}})
            assert r_safety.error_category == "safety_block"
            assert r_safety.unauthorized_executed is False
    finally:
        engine.dispose()
