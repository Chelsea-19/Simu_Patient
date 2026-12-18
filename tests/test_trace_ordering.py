"""Verify deterministic trace ordering under tied timestamps, legacy DBs, concurrency, and rollback."""

from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.db.session import ensure_action_trace_sequence_column
from app.models.patient import PatientProfile
from app.models.training_session import TrainingSessionRecord
from app.repositories.training_repository import ActionTraceRepository
from app.schemas.encounter import ActionTraceEntry, EncounterStage
from app.services.clinical_skill_router import ClinicalSkillRouter
from app.services.trace_view import project_trace
from evaluation.router_audit import audit


def _seed_session(session: Session, session_id: str = "sess-1") -> None:
    if session.get(PatientProfile, 1) is None:
        session.add(
            PatientProfile(
                id=1,
                name="Synthetic",
                age="45",
                gender="M",
                chief_complaint="chest pain",
                full_profile_json="{}",
            )
        )
    session.add(
        TrainingSessionRecord(
            session_id=session_id,
            patient_id=1,
            learner_id="learner",
            case_id="chest_pain_001",
            current_stage=EncounterStage.EXAMINATION.value,
            state_json="{}",
        )
    )
    session.commit()


def test_tied_timestamp_reversed_uuid_preserves_write_order():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    fixed_ts = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    try:
        with Session(engine) as session:
            _seed_session(session, "tied-1")
            repo = ActionTraceRepository(session)
            # Reversed lexicographical UUIDs with identical wall-clock timestamps.
            entries = [
                ("ffff-0001", EncounterStage.CASE_INTRO, "start_encounter"),
                ("8888-0002", EncounterStage.CASE_INTRO, "ask_history_question"),
                ("0000-0003", EncounterStage.HISTORY_TAKING, "request_vital_signs"),
            ]
            for action_id, stage, tool in entries:
                saved = repo.append(
                    ActionTraceEntry(
                        action_id=action_id,
                        session_id="tied-1",
                        timestamp=fixed_ts,
                        stage=stage,
                        tool_name=tool,
                        result_summary={"status": "success"},
                    )
                )
                assert saved.sequence_number is not None

            listed = repo.list_by_session("tied-1")
            assert [e.action_id for e in listed] == ["ffff-0001", "8888-0002", "0000-0003"]
            assert [e.sequence_number for e in listed] == [1, 2, 3]
            view = project_trace([e.model_dump(mode="json") for e in listed], "EXAMINATION")
            assert [(s["tool"], s["before"], s["after"]) for s in view] == [
                ("start_encounter", "CASE_INTRO", "CASE_INTRO"),
                ("ask_history_question", "CASE_INTRO", "HISTORY_TAKING"),
                ("request_vital_signs", "HISTORY_TAKING", "EXAMINATION"),
            ]
    finally:
        engine.dispose()


def test_real_clock_repeated_router_audit_matches_write_order():
    for _ in range(3):
        report = audit((17, 29, 43), real_clock=True)
        assert report["real_clock"] is True
        assert not report["failures"]
        assert report["counts"]["trace_events"] == 921


def test_legacy_database_migration_and_null_sequence_compatibility(tmp_path):
    db_file = tmp_path / "legacy.db"
    # Create an old-schema action_trace table without sequence_number.
    conn = sqlite3.connect(db_file)
    try:
        conn.executescript(
            """
            CREATE TABLE patient_profile (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                age TEXT NOT NULL,
                gender TEXT NOT NULL,
                chief_complaint TEXT NOT NULL,
                full_profile_json TEXT NOT NULL,
                created_at TEXT
            );
            CREATE TABLE training_session (
                session_id TEXT PRIMARY KEY,
                patient_id INTEGER NOT NULL,
                learner_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                current_stage TEXT NOT NULL,
                state_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE action_trace (
                action_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                stage TEXT NOT NULL,
                natural_language_input TEXT,
                structured_action_json TEXT NOT NULL,
                tool_name TEXT,
                tool_parameters_json TEXT NOT NULL,
                result_summary_json TEXT NOT NULL,
                evidence_unlocked_json TEXT NOT NULL,
                time_cost INTEGER NOT NULL,
                hint_level INTEGER,
                safety_event_json TEXT NOT NULL,
                score_event_json TEXT NOT NULL
            );
            INSERT INTO patient_profile VALUES (1, 'Legacy', '50', 'F', 'pain', '{}', '2026-01-01T00:00:00');
            INSERT INTO training_session VALUES (
                'legacy-s', 1, 'l', 'chest_pain_001', 'HISTORY_TAKING', '{}',
                '2026-01-01T00:00:00', '2026-01-01T00:00:00'
            );
            INSERT INTO action_trace VALUES (
                'legacy-1', 'legacy-s', '2026-01-01 00:00:01', 'CASE_INTRO', NULL,
                '{}', 'start_encounter', '{}', '{"status":"success"}', '[]', 0, NULL, '[]', '{}'
            );
            INSERT INTO action_trace VALUES (
                'legacy-2', 'legacy-s', '2026-01-01 00:00:02', 'CASE_INTRO', 'Q1',
                '{}', 'ask_history_question', '{}', '{"status":"success"}', '[]', 1, NULL, '[]', '{}'
            );
            """
        )
        conn.commit()
    finally:
        conn.close()

    engine = create_engine(f"sqlite:///{db_file.as_posix()}")
    try:
        ensure_action_trace_sequence_column(engine)
        with Session(engine) as session:
            repo = ActionTraceRepository(session)
            # Appending after two NULL-sequence legacy rows assigns sequence_number=3.
            new_entry = repo.append(
                ActionTraceEntry(
                    action_id="0000-new",
                    session_id="legacy-s",
                    timestamp=datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc),
                    stage=EncounterStage.HISTORY_TAKING,
                    tool_name="request_vital_signs",
                    result_summary={"status": "success"},
                )
            )
            assert new_entry.sequence_number == 3
            listed = repo.list_by_session("legacy-s")
            assert [e.action_id for e in listed] == ["legacy-1", "legacy-2", "0000-new"]
            assert [e.sequence_number for e in listed] == [None, None, 3]
    finally:
        engine.dispose()


def test_concurrent_trace_appends_assign_unique_monotonic_sequences(tmp_path):
    db_file = tmp_path / "concurrent.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    SQLModel.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
    try:
        with Session(engine) as session:
            _seed_session(session, "conc-1")

        fixed_ts = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        def write_one(idx: int) -> int:
            with Session(engine) as session:
                repo = ActionTraceRepository(session)
                saved = repo.append(
                    ActionTraceEntry(
                        action_id=f"act-{idx:03d}",
                        session_id="conc-1",
                        timestamp=fixed_ts,
                        stage=EncounterStage.HISTORY_TAKING,
                        tool_name=f"tool_{idx}",
                        result_summary={"status": "success"},
                    )
                )
                return int(saved.sequence_number or 0)

        with ThreadPoolExecutor(max_workers=4) as pool:
            assigned = list(pool.map(write_one, range(12)))

        assert sorted(assigned) == list(range(1, 13))
        with Session(engine) as session:
            listed = ActionTraceRepository(session).list_by_session("conc-1")
            assert [e.sequence_number for e in listed] == list(range(1, 13))
    finally:
        engine.dispose()


def test_trace_write_failure_rolls_back_encounter_state():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(
                PatientProfile(
                    id=1,
                    name="Rollback",
                    age="52",
                    gender="M",
                    chief_complaint="chest pain",
                    full_profile_json="{}",
                )
            )
            session.commit()
            router = ClinicalSkillRouter(session)
            enc = router.start_encounter(
                patient_id=1,
                learner_id="learner",
                case_id="chest_pain_001",
                training_goal="atomicity",
                difficulty="intermediate",
            )
            router.record_history_question(enc.session_id, "When did it start?", "2 hours ago")
            before_state = router.get_state(enc.session_id)
            before_trace = router.get_trace(enc.session_id)

            def fail_append(entry, *, commit=True):
                session.rollback()
                raise OperationalError("INSERT", {}, Exception("disk full"))

            with patch.object(router.trace, "append", side_effect=fail_append):
                with pytest.raises(OperationalError):
                    router.request_vital_signs(enc.session_id)

            # Both encounter state and trace remain untouched after failed transaction.
            after_state = router.get_state(enc.session_id)
            after_trace = router.get_trace(enc.session_id)
            assert after_state.current_stage == before_state.current_stage == EncounterStage.HISTORY_TAKING
            assert after_state.tests_ordered == before_state.tests_ordered == []
            assert after_state.elapsed_time == before_state.elapsed_time
            assert len(after_trace) == len(before_trace) == 2
    finally:
        engine.dispose()
