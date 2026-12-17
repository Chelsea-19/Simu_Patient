"""Compile ONLY synthetic evaluation artifacts into a standalone Pages directory."""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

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
        runs=runs, metrics=metrics["metrics"], osce=metrics["legacy_benchmarks"]["osce"]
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
