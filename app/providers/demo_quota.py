"""Atomic Cloud Run demo quotas. Never write conversation data to Firestore."""
import os
from datetime import datetime, timezone


def reserve(messages):
    if sum(len(m["content"]) for m in messages) > 24000:
        raise ValueError("Demo context limit")
    from google.cloud import firestore

    db = firestore.Client(project=os.environ["DEMO_PROJECT"])
    ref = db.collection("demo_limits").document("gemini")

    @firestore.transactional
    def take(tx):
        now = datetime.now(timezone.utc)
        day, minute = now.strftime("%Y%m%d"), now.strftime("%Y%m%d%H%M")
        record = ref.get(transaction=tx).to_dict() or {}
        daily = record["daily"] if record.get("day") == day else 0
        rpm = record["rpm"] if record.get("minute") == minute else 0
        if daily >= 80 or rpm >= 5:
            raise ValueError("Demo quota exhausted")
        tx.set(ref, {"day": day, "daily": daily + 1, "minute": minute, "rpm": rpm + 1})

    take(db.transaction())
