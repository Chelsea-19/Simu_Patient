"""Exercise the real router and repositories against a frozen in-memory YAML snapshot."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from itertools import count
from unittest.mock import patch

from sqlmodel import Session, SQLModel, create_engine

from app.models.patient import PatientProfile
from app.services.case_capability import summarize_template_capabilities
from app.services.case_loader import load_case_templates
from app.services.clinical_skill_router import ClinicalSkillRouter
from app.services.trace_view import project_trace


def _check(ok, label):
    if not ok:
        raise AssertionError(label)


def _stable(state):
    # Rejected and duplicate calls may be recorded, but must not change the encounter.
    return state.model_dump(exclude={"updated_at", "actions_taken"})


def _probe(router, case, seed, counts):
    rng = random.Random(f"{case.case_id}/{seed}")
    encounter = router.start_encounter(
        patient_id=1, learner_id="synthetic", case_id=case.case_id,
        training_goal="router audit", difficulty=case.difficulty,
    )
    sid = encounter.session_id
    marker = "synthetic-private-8791"
    checked = []

    def call(want, fn, *args):
        before = router.get_state(sid)
        result = fn(sid, *args)
        after = router.get_state(sid)
        _check(result.status == want, fn.__name__ + "_status")
        _check(after.elapsed_time - before.elapsed_time == result.time_cost, "elapsed_time")
        if want != "success":
            _check(_stable(before) == _stable(after), "rejected_state_change")
            _check(not result.evidence_unlocked and not result.time_cost, "unexpected_unlock")
            if want == "error":
                _check(not result.result, "rejected_result")
        else:
            _check(len(result.evidence_unlocked) == 1, "missing_evidence")
            _check(after.evidence_unlocked == before.evidence_unlocked + result.evidence_unlocked,
                   "evidence_persistence")
        checked.append((fn.__name__, before.current_stage, after.current_stage, want))
        counts[want] += 1

    def reject_early():
        actions = [
            (router.submit_management_plan, {"private": marker}),
            (router.submit_differential_diagnosis, [marker]),
            (router.finish_encounter,),
            (router.order_lab_test, marker),
            (router.order_ecg,),
        ]
        rng.shuffle(actions)
        for fn, *args in actions:
            call("error", fn, *args)

    _check(not any(router.available_tools(sid).values()), "intro_advertised")
    call("error", router.request_vital_signs)
    reject_early()
    try:
        router.validate_turn(sid, 2)
    except ValueError:
        counts["wrong_patient_rejected"] += 1
    else:
        raise AssertionError("patient_binding")
    router.record_history_question(sid, marker, marker)
    checked.append(("ask_history_question", "CASE_INTRO", "HISTORY_TAKING", "success"))
    reject_early()
    offered = router.available_tools(sid)
    blocked_progress = not (offered["vital_signs"] or offered["physical_examinations"])
    if blocked_progress:
        call("error", router.request_vital_signs)
        call("error", router.perform_physical_exam, marker)
    if case.case_id == "chest_pain_001":
        _check(offered["vital_signs"], "missing_vitals")
        call("success", router.request_vital_signs)
        call("duplicate", router.request_vital_signs)
        menu = router.available_tools(sid)
        tests = [(router.order_lab_test, name) for name in menu["lab_tests"]]
        if menu["ecg"]:
            tests.append((router.order_ecg,))
        _check(tests and menu["physical_examinations"], "missing_tools")
        rng.shuffle(tests)
        for fn, *args in tests:
            call("success", fn, *args)
        # A later examination should not strand the user after all tests are spent.
        call("success", router.perform_physical_exam, rng.choice(menu["physical_examinations"]))
        for fn, *args in tests:
            call("duplicate", fn, *args)
        reachable = router.available_tools(sid)["differential"]
    else:
        reachable = None
    events = router.get_trace(sid)
    view = project_trace([e.model_dump(mode="json") for e in events], router.get_state(sid).current_stage)
    _check(len(view) == len(checked) + 1, "trace_length")
    for step, expected in zip(view[1:], checked, strict=True):
        actual = tuple(step[k] for k in ("tool", "before", "after", "status"))
        _check(actual == expected, "trace_disagreement")
    _check(all(x not in json.dumps(view) for x in (marker, sid, "tool_parameters")), "trace_leak")
    counts["trace_events"] += len(view)
    counts["encounters"] += 1
    return blocked_progress, reachable


def audit(seeds=(17, 29, 43), *, real_clock: bool = False):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Provide distinct seeds")
    cases = {c.case_id: c for c in load_case_templates()}
    _check("chest_pain_001" in cases, "missing_reference_case")
    counts = Counter()
    blocked, failures = set(), []
    ticks = count()
    def tick(_tz):
        return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=next(ticks))

    engine = create_engine("sqlite://")
    try:
        SQLModel.metadata.create_all(engine)
        clock_ctx = nullcontext() if real_clock else patch("app.schemas.encounter.datetime")
        # Only replace repetitive disk parsing. Every case is validated by the normal loader.
        with Session(engine) as session, patch(
            "app.services.clinical_skill_router.load_case_by_id", cases.__getitem__
        ), clock_ctx as clock:
            if not real_clock and clock is not None:
                clock.now.side_effect = tick
            session.add(PatientProfile(id=1, name="Test", age="0", gender="N/A",
                                       chief_complaint="synthetic", full_profile_json="{}"))
            session.commit()
            router = ClinicalSkillRouter(session)
            for case in cases.values():
                for seed in seeds:
                    try:
                        no_tools, reachable = _probe(router, case, seed, counts)
                    except AssertionError as exc:
                        raise AssertionError(f"{case.case_id} seed={seed} check={exc}") from exc
                    if no_tools:
                        blocked.add(case.case_id)
                    if reachable is False:
                        failures.append({"case": case.case_id, "seed": seed, "check": "late_exam_dead_end"})
    finally:
        engine.dispose()
    return {"seeds": list(seeds), "real_clock": real_clock, "templates": len(cases), "counts": dict(counts),
            "capability_summary": summarize_template_capabilities(cases.values()),
            "no_examination_after_history": sorted(blocked), "failures": failures}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[17, 29, 43])
    parser.add_argument("--real-clock", action="store_true")
    args = parser.parse_args()
    report = audit(args.seeds, real_clock=args.real_clock)
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(int(bool(report["failures"])))
