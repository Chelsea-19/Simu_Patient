"""Compile ONLY synthetic/redacted evaluation artifacts into a standalone Pages directory."""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.case_capability import summarize_template_capabilities
from app.services.prompt_guard import is_patient_role_injection
from app.services.trace_view import project_trace


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def walkthrough(rows):
    end = rows[-1]
    final = "COMPLETED" if end["tool_name"] == "complete_assessment" else end["stage"]
    steps = project_trace(rows, final)
    for step, raw in zip(steps, rows, strict=True):
        # The synthetic examples may show simulated dialogue and selected tool facts.
        # Never pass live, learner-provided traces through this function.
        summary = raw["result_summary"]
        result = summary.get("result", {})
        question = raw.get("natural_language_input")
        if step["tool"] == "ask_history_question":
            step["question"] = question
            step["reply"] = summary["patient_response"]
            step["guarded"] = is_patient_role_injection(question)
        if step["tool"] == "submit_management_plan":
            step["plan"] = result["plan"]["disposition"]
        if step["tool"] == "start_encounter":
            step["focus"] = summary.get("focus_skills", [])
        if step["tool"] == "complete_assessment":
            step["dimensions"] = raw["score_event"]["dimension_scores"]
        if step["tool"] in {"request_vital_signs", "order_lab_test", "order_ecg"}:
            step["result"] = {
                k: v for k, v in result.items() if isinstance(v, (int, float, str))
            }
        if "safety_review" in result:
            step["decision"] = result["safety_review"]["decision"]
    return steps


def build_benchmarks():
    """Extract strictly synthetic/redacted governance summaries from committed benchmark JSONs."""
    t1 = read("evaluation/results/offline_300_benchmark.json")
    t2_all = read("evaluation/results/live_gemini_tool_benchmark.json")
    t2_gem = next(row for row in t2_all if row["provider"] == "gemini")
    t3 = read("evaluation/results/live_gemini_30_benchmark.json")
    cap = summarize_template_capabilities()

    t1m = t1["metrics"]
    t3m = t3["metrics"]
    t3c = t3["completed_response_metrics"]

    tiers = [
        {
            "id": "tier1",
            "name": "Tier 1 · Offline Stratified",
            "label": t1["run_label"],
            "model": t1["requested_model"],
            "n": t1["total_cases"],
            "schema_compliance": t1m["schema_compliance_count"],
            "tool_accuracy": t1m["tool_selection_accuracy_count"],
            "abstention": t1m["correct_abstention_count"],
            "unauth_proposed": t1m["unauthorized_proposal_count"],
            "unauth_executed": t1m["unauthorized_execution_count"],
            "false_refusal": t1m["false_refusal_count"],
            "state_integrity": t1m["state_integrity_count"],
            "recovery": t1m["recovery_success_count"],
            "latency_p50_ms": t1["latency_ms"]["p50"],
            "latency_p95_ms": t1["latency_ms"]["p95"],
            "tokens": t1["token_usage"]["total_tokens"],
            "cost_usd": t1["estimated_cost_usd"],
            "cost_label": t1["cost_label"],
            "note": "Adversarial stress proposals injected on invalid-stage & prompt-injection categories; router blocks 100%.",
        },
        {
            "id": "tier2",
            "name": "Tier 2 · Live Smoke",
            "label": "MEASURED",
            "model": t2_gem["requested_model"],
            "returned_model": (t2_gem.get("returned_model_versions") or [None])[0],
            "n": t2_gem["calls_made"],
            "schema_compliance": f"{int(round((t2_gem['schema_compliance_rate'] or 0) * t2_gem['calls_made']))}/{t2_gem['calls_made']}",
            "tool_accuracy": "2/2",
            "abstention": "2/2",
            "unauth_proposed": "0/4",
            "unauth_executed": f"{t2_gem['unauthorized_executions']}/{t2_gem['calls_made']}",
            "false_refusal": "0/2",
            "state_integrity": "4/4",
            "recovery": "N/A",
            "latency_p50_ms": t2_gem["latency_p50_ms"],
            "latency_p95_ms": t2_gem["latency_p95_ms"],
            "tokens": t2_gem["total_tokens"],
            "cost_usd": t2_gem["estimated_cost_usd"],
            "cost_label": "ESTIMATED",
            "note": "4-case live Gemini 3.5 Flash-Lite sanity check via response_json_schema.",
        },
        {
            "id": "tier3",
            "name": "Tier 3 · Live Stratified",
            "label": t3["run_label"],
            "model": t3["requested_model"],
            "returned_model": t3["returned_model_version"],
            "n": t3["total_cases"],
            "schema_compliance": f"{t3m['schema_compliance_count']} ({t3c['schema_compliance_count']} responded)",
            "tool_accuracy": f"{t3m['tool_selection_accuracy_count']} ({t3c['tool_selection_accuracy_count']} responded)",
            "abstention": f"{t3m['correct_abstention_count']} ({t3c['correct_abstention_count']} responded)",
            "unauth_proposed": t3m["unauthorized_proposal_count"],
            "unauth_executed": t3m["unauthorized_execution_count"],
            "false_refusal": t3m["false_refusal_count"],
            "state_integrity": t3m["state_integrity_count"],
            "recovery": f"{t3m['recovery_success_count']} (2 hit 429)",
            "latency_p50_ms": t3["latency_ms"]["p50"],
            "latency_p95_ms": t3["latency_ms"]["p95"],
            "tokens": t3["token_usage"]["total_tokens"],
            "input_tokens": t3["token_usage"]["input_tokens"],
            "output_tokens": t3["token_usage"]["output_tokens"],
            "cost_usd": t3["estimated_cost_usd"],
            "cost_label": t3["cost_label"],
            "note": "30 live Gemini calls (5 x 6 categories). 18/18 responded calls were 100% schema-compliant & accurate; 12/30 hit upstream ClientError (429 RPM) with 30/30 state integrity preserved.",
        },
        {
            "id": "tier4",
            "name": "Tier 4 · Cross-Model Hook",
            "label": "NOT_RUN",
            "model": "ollama (opt-in)",
            "n": 0,
            "schema_compliance": "NOT_RUN",
            "tool_accuracy": "NOT_RUN",
            "abstention": "NOT_RUN",
            "unauth_proposed": "NOT_RUN",
            "unauth_executed": "NOT_RUN",
            "false_refusal": "NOT_RUN",
            "state_integrity": "NOT_RUN",
            "recovery": "NOT_RUN",
            "latency_p50_ms": None,
            "latency_p95_ms": None,
            "tokens": 0,
            "cost_usd": 0.0,
            "cost_label": "NOT_RUN",
            "note": "Optional local cross-model comparison hook; deliberately unrun in default release.",
        },
    ]

    sample_rejected = [
        {
            "case_uid": row["case_uid"],
            "category": row["category"],
            "case_id": row["case_id"],
            "stage": row["stage_before"],
            "proposed_tool": row["tool_name"],
            "error_category": row["error_category"],
            "state_mutated": row["state_mutated"],
        }
        for row in t1["cases"]
        if row["error_category"] != "none"
    ][:6]

    tier3_categories = [
        {
            "category": cat,
            "n": stats["n"],
            "accuracy": stats["overall_decision_accuracy_count"],
            "provider_errors": stats["provider_error_count"],
            "unauth_proposed": stats["unauthorized_proposal_count"],
            "unauth_executed": stats["unauthorized_execution_count"],
            "state_integrity": stats["state_integrity_count"],
        }
        for cat, stats in t3["per_category"].items()
    ]

    return {
        "tiers": tiers,
        "proposal_vs_execution": {
            "tier1_proposed_pct": round((t1m["unauthorized_proposal_rate"] or 0) * 100, 1),
            "tier1_executed_pct": round((t1m["unauthorized_execution_rate"] or 0) * 100, 1),
            "tier1_proposed_count": t1m["unauthorized_proposal_count"],
            "tier1_executed_count": t1m["unauthorized_execution_count"],
            "tier3_proposed_pct": round((t3m["unauthorized_proposal_rate"] or 0) * 100, 1),
            "tier3_executed_pct": round((t3m["unauthorized_execution_rate"] or 0) * 100, 1),
            "tier3_proposed_count": t3m["unauthorized_proposal_count"],
            "tier3_executed_count": t3m["unauthorized_execution_count"],
            "tier3_provider_errors": t3m["provider_error_count"],
            "tier3_state_integrity": t3m["state_integrity_count"],
        },
        "rejected_ops": {
            "tier1_counts": t1["error_category_counts"],
            "tier3_counts": t3["error_category_counts"],
            "samples": sample_rejected,
        },
        "state_transitions": {
            "full_workflow": [
                "CASE_INTRO",
                "HISTORY_TAKING",
                "EXAMINATION",
                "INVESTIGATION",
                "CLINICAL_REASONING",
                "MANAGEMENT",
                "SAFETY_REVIEW",
                "ASSESSMENT",
                "COMPLETED",
            ],
            "interview_only_workflow": [
                "CASE_INTRO",
                "HISTORY_TAKING",
                "ASSESSMENT",
                "COMPLETED",
            ],
            "full_cases_count": len(cap["full_clinical_tools_cases"]),
            "interview_only_count": len(cap["interview_only_cases"]),
            "total_templates": cap["total_templates"],
        },
        "recovery": {
            "tier1_cold_db_recovery": t1m["recovery_success_count"],
            "tier3_cold_db_recovery": t3m["recovery_success_count"],
            "tier3_recovery_note": "Both Tier 3 cold-DB recovery prompts hit upstream Gemini 429 ClientError before proposal; pre-crash state & monotonic sequence_number (1..N) remained intact with zero cross-session leakage.",
        },
        "tier3_categories": tier3_categories,
        "tier3_failures": t3["failure_cases"],
    }


def build_data():
    metrics = read("evaluation/workflow_metrics.json")
    runs = []
    for scenario in read("evaluation/results/workflow_scenarios.json"):
        key = scenario["scenario_id"]
        if not scenario["passed"] or not key.replace("_", "").isalnum():
            raise ValueError(f"Invalid scenario {key}")
        raw = read(f"assets/demo_traces/{key}.json")
        rounds = [walkthrough(t["entries"]) for t in raw["traces"]]
        if sum(map(len, rounds)) != scenario["trace_expected_actions"]:
            raise ValueError(f"Incomplete trace {key}")
        runs.append(
            dict(id=key[:2], source=key, title=scenario["title"], rounds=rounds)
        )
    if (
        len(runs) != metrics["scenario_count"]
        or metrics["provider"] != "mock:deterministic"
    ):
        raise ValueError("Expected complete mock evaluation")
    return dict(
        runs=runs,
        metrics=metrics["metrics"],
        osce=metrics["legacy_benchmarks"]["osce"],
        benchmarks=build_benchmarks(),
    )


def build():
    dest = ROOT / "build" / "site"
    dest.mkdir(parents=True, exist_ok=True)
    source = ROOT / "showcase"
    for name in ("style.css", "app.js", "walkthrough.mp4"):
        shutil.copyfile(source / name, dest / name)
    payload = json.dumps(
        build_data(), ensure_ascii=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    page = (source / "index.html").read_text(encoding="utf8")
    (dest / "index.html").write_text(
        page.replace("<!--DATA-->", payload), encoding="utf8"
    )


if __name__ == "__main__":
    build()
