"""Install with evaluation/router_audit.py and router_progress.patch."""

import json

import pytest

from evaluation.router_audit import audit


def test_router_keeps_differential_after_late_exam():
    report = audit((17,))
    assert not report["failures"]
    assert report["counts"]["encounters"] == report["templates"]
    assert report["counts"]["wrong_patient_rejected"] == report["templates"]
    assert report["counts"]["duplicate"] >= 1
    assert "chest_pain_001" not in report["no_examination_after_history"]
    assert "synthetic-private-8791" not in json.dumps(report)


@pytest.mark.parametrize("seeds", [(), (17, 17)])
def test_no_empty_or_duplicate_trials(seeds):
    with pytest.raises(ValueError):
        audit(seeds)
