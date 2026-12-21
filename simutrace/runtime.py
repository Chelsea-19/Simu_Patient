"""Transactional checkpoints for read-only, JSON-in/JSON-out inference."""
import json
import sqlite3
from contextlib import closing


class Session:
    def __init__(self, path, session_id, transitions):
        if not isinstance(session_id, str) or not session_id.strip() or str(path) in ("", ":memory:"):
            raise ValueError("Persistent path and session ID required")
        self.path, self.sid = path, session_id
        self.transitions = dict(transitions)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS turns (
                sid TEXT, seq INTEGER, aid TEXT, request TEXT, event TEXT,
                PRIMARY KEY(sid,seq), UNIQUE(sid,aid))""")

    def trace(self):
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("SELECT event FROM turns WHERE sid=? ORDER BY seq", (self.sid,))
            return dict(session_id=self.sid, entries=[json.loads(row[0]) for row in rows])

    def step(self, version, action_id, action, payload, infer, *, retries=1, fallback=None):
        if type(retries) is not int or not 0 <= retries <= 3 or type(version) is not int or version < 0:
            raise ValueError("Invalid retry count or version")
        if not isinstance(action_id, str) or not action_id.strip():
            raise ValueError("Action ID required")
        request = json.dumps([version, action, payload], sort_keys=True, allow_nan=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT request,event FROM turns WHERE sid=? AND aid=?",
                             (self.sid, action_id)).fetchone()
            if row:
                if row[0] != request:
                    raise ValueError("Action ID conflict")
                return json.loads(row[1])
            row = db.execute("SELECT seq,event FROM turns WHERE sid=? ORDER BY seq DESC LIMIT 1",
                             (self.sid,)).fetchone()
            if version != (row[0] if row else 0):
                raise ValueError("Stale version")
            previous = json.loads(row[1]) if row else None
            stage = previous["stage"] if row else "start"
            if (stage, action) not in self.transitions:
                raise PermissionError("Action denied")
            source = "primary"
            for attempt in range(1, retries + 2):
                try:
                    result = infer(json.loads(request)[2], json.loads(row[1]) if row else None)
                    break
                except (TimeoutError, ConnectionError):
                    if attempt <= retries:
                        continue
                    if fallback is None:
                        raise
                    source = "fallback"
                    result = fallback(json.loads(request)[2], previous)
            event = json.dumps(dict(session_id=self.sid, sequence_number=version+1, action_id=action_id,
                                    action=action, stage=self.transitions[stage, action], provider=source,
                                    primary_attempts=attempt, result=result), allow_nan=False)
            db.execute("INSERT INTO turns VALUES (?,?,?,?,?)",
                       (self.sid, version+1, action_id, request, event))
            return json.loads(event)

