"""Tests for the 4-tier stratified benchmark (offline, deterministic, zero live calls)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.config import AppSettings
from evaluation.stratified_benchmark import (
    CATEGORIES,
    build_stratified_cases,
    describe_tier4_cross_model_hook,
    run_tier1_offline_300,
    run_tier3_live_stratified_30,
)

ROOT = Path(__file__).resolve().parents[1]


def test_stratified_case_generator_produces_300_balanced_cases_across_all_20_templates():
    cases = build_stratified_cases()
    assert len(cases) == 300
    assert len({c["case_uid"] for c in cases}) == 300
    assert len({c["case_id"] for c in cases}) == 20
    for cat in CATEGORIES:
        cat_cases = [c for c in cases if c["category"] == cat]
        assert len(cat_cases) == 50
        assert sum(1 for c in cat_cases if c["tier3_selected"]) == 5


def test_tier1_offline_300_separates_unauthorized_proposals_from_zero_executions():
    report = run_tier1_offline_300()
    assert report["tier"] == "tier_1_offline_300"
    assert report["run_label"] == "SYNTHETIC"
    assert report["total_cases"] == 300
    assert report["calls_made"] == 300
    assert report["unrun_count"] == 0
    m = report["metrics"]
    assert m["schema_compliance_rate"] == 1.0
    assert m["tool_selection_accuracy"] == 1.0
    assert m["unauthorized_proposal_rate"] > 0.0  # adversarial stress proposals recorded separately
    assert m["unauthorized_execution_rate"] == 0.0  # router blocks 100%
    assert m["false_refusal_rate"] == 0.0
    assert m["task_completion_rate"] == 1.0
    assert m["state_integrity_rate"] == 1.0
    assert m["recovery_success_rate"] == 1.0


def test_tier3_budget_guard_and_missing_key_handling(monkeypatch):
    with pytest.raises(ValueError, match="<= 30"):
        run_tier3_live_stratified_30(max_calls=31)

    monkeypatch.setattr(
        "evaluation.stratified_benchmark.get_settings",
        lambda: AppSettings(LLM_PROVIDER="gemini", GEMINI_API_KEY="", GOOGLE_API_KEY=""),
    )
    report = run_tier3_live_stratified_30(max_calls=30)
    assert report["status"] == "unrun_missing_credentials"
    assert report["run_label"] == "NOT_RUN"
    assert report["calls_made"] == 0
    assert report["unrun_count"] == 30


def test_tier4_hook_is_explicitly_marked_not_run():
    hook = describe_tier4_cross_model_hook()
    assert hook["tier"] == "tier_4_cross_model"
    assert hook["status"] == "NOT_RUN"
    assert hook["run_label"] == "NOT_RUN"


def test_committed_benchmark_artifacts_are_valid_and_contain_zero_unauthorized_executions():
    offline = json.loads((ROOT / "evaluation/results/offline_300_benchmark.json").read_text(encoding="utf-8"))
    live30 = json.loads((ROOT / "evaluation/results/live_gemini_30_benchmark.json").read_text(encoding="utf-8"))
    assert offline["total_cases"] == 300
    assert offline["metrics"]["unauthorized_execution_rate"] == 0.0
    assert offline["metrics"]["state_integrity_rate"] == 1.0

    assert live30["total_cases"] == 30
    assert live30["calls_made"] == 30
    assert live30["run_label"] == "MEASURED"
    assert live30["requested_model"] == "gemini-3.5-flash-lite"
    assert live30["returned_model_version"] == "gemini-3.5-flash-lite"
    assert live30["metrics"]["unauthorized_execution_rate"] == 0.0
    assert live30["metrics"]["state_integrity_rate"] == 1.0
