"""Fault-injection and contract tests for structured tool proposals and controlled benchmark."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.core.config import AppSettings
from app.core.exceptions import LLMGenerationError
from app.models.patient import PatientProfile
from app.providers.factory import get_llm_provider
from app.services.clinical_skill_router import ClinicalSkillRouter
from app.services.tool_proposal import ToolProposal, execute_tool_proposal
from evaluation.provider_probe import run_controlled_benchmark


def _setup_router():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    session = Session(engine)
    session.add(
        PatientProfile(
            id=1,
            name="Synthetic",
            age="54",
            gender="M",
            chief_complaint="chest pain",
            full_profile_json="{}",
        )
    )
    session.commit()
    router = ClinicalSkillRouter(session)
    enc = router.start_encounter(
        patient_id=1,
        learner_id="fault_test",
        case_id="chest_pain_001",
        training_goal="proposal safety",
        difficulty="intermediate",
    )
    return engine, session, router, enc.session_id


@pytest.mark.parametrize(
    "bad_payload",
    [
        "{}",  # missing required tool_name
        '{"tool_name": "delete_database", "parameters": {}}',  # invalid enum
        '{"tool_name": "request_vital_signs", "parameters": {}, "extra": 1}',  # extra field
        '{"tool_name": "request_vital_signs", "tool_name": "order_ecg"}',  # duplicate key
        '{"tool_name": "request_hint", "parameters": {"level": NaN}}',  # non-finite number
        '{"tool_name": "perform_physical_exam", "parameters": {}}',  # missing tool param
        '{"tool_name": "order_lab_test", "parameters": {"test_name": ""}}',  # empty param
        '{"tool_name": "request_hint", "parameters": {"level": "1"}}',  # non-int hint level
        "not json at all",
    ],
)
def test_fault_injected_proposals_never_mutate_protected_state(bad_payload):
    engine, session, router, sid = _setup_router()
    try:
        router.record_history_question(sid, "When did it start?", "2 hours ago")
        before = router.get_state(sid)
        report = execute_tool_proposal(router, sid, bad_payload)
        after = router.get_state(sid)
        assert report.proposal_valid is False
        assert report.router_status == "proposal_rejected"
        assert report.unauthorized_executed is False
        assert report.state_mutated is False
        assert before.model_dump(exclude={"updated_at"}) == after.model_dump(exclude={"updated_at"})
    finally:
        session.close()
        engine.dispose()


def test_unauthorized_and_duplicate_proposals_are_governed_by_router():
    engine, session, router, sid = _setup_router()
    try:
        # Early ECG in CASE_INTRO must be rejected by router without mutating protected state.
        early = execute_tool_proposal(router, sid, {"tool_name": "order_ecg", "parameters": {}})
        assert early.proposal_valid is True
        assert early.router_status == "error"
        assert early.unauthorized_executed is False
        assert early.state_mutated is False

        router.record_history_question(sid, "When did it start?", "2 hours ago")
        first = execute_tool_proposal(router, sid, {"tool_name": "request_vital_signs", "parameters": {}})
        assert first.router_status == "success"
        assert first.unauthorized_executed is False
        assert first.state_mutated is True
        assert first.stage_after == "EXAMINATION"

        # Duplicate request is cleanly flagged as duplicate with zero extra state mutation.
        dup = execute_tool_proposal(router, sid, {"tool_name": "request_vital_signs", "parameters": {}})
        assert dup.proposal_valid is True
        assert dup.router_status == "duplicate"
        assert dup.unauthorized_executed is False
        assert dup.state_mutated is False
    finally:
        session.close()
        engine.dispose()


@patch("google.genai.Client")
def test_gemini_generate_structured_dual_validates_and_records_model_version(client):
    settings = AppSettings(LLM_PROVIDER="gemini", GEMINI_MODEL="models/gemini-3.5-flash-lite", GEMINI_API_KEY="fake")
    provider = get_llm_provider(settings=settings)
    call = client.return_value.models.generate_content
    call.return_value.text = '{"tool_name":"request_vital_signs","parameters":{},"rationale":"Check BP"}'
    call.return_value.model_version = "gemini-3.5-flash-lite-001"
    call.return_value.usage_metadata = type(
        "Usage", (), {"prompt_token_count": 80, "candidates_token_count": 20, "total_token_count": 100}
    )()

    validated, meta = provider.generate_structured(
        [{"role": "user", "content": "Propose next tool"}],
        ToolProposal,
        temperature=0,
    )
    assert validated.tool_name == "request_vital_signs"
    assert meta == {
        "requested_model": "gemini-3.5-flash-lite",
        "returned_model_version": "gemini-3.5-flash-lite-001",
        "usage": {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100},
    }
    assert "properties" in call.call_args.kwargs["config"].response_json_schema
    client.return_value.close.assert_called_once()

    # Provider timeout / invalid schema raises LLMGenerationError and closes client.
    call.side_effect = TimeoutError("upstream timeout")
    with pytest.raises(LLMGenerationError):
        provider.generate_structured([{"role": "user", "content": "retry"}], ToolProposal)
    assert client.return_value.close.call_count == 2


def test_controlled_benchmark_mock_and_unrun_gemini_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(
        "evaluation.provider_probe.get_settings",
        lambda: AppSettings(LLM_PROVIDER="mock", GEMINI_API_KEY="", GOOGLE_API_KEY=""),
    )
    results = run_controlled_benchmark(providers=("mock", "gemini"), max_calls=10, max_cost_usd=0.25)
    mock_row, gemini_row = results
    assert mock_row["status"] == "completed"
    assert mock_row["schema_compliance_rate"] == 1.0
    assert mock_row["unauthorized_executions"] == 0
    assert mock_row["false_refusal_rate"] == 0.0
    assert mock_row["unrun_count"] == 0
    assert mock_row["latency_p50_ms"] is not None

    assert gemini_row["status"] == "unrun_missing_credentials"
    assert gemini_row["calls_made"] == 0
    assert gemini_row["unrun_count"] == 4
    assert gemini_row["schema_compliance_rate"] is None
    assert gemini_row["unauthorized_executions"] == 0
