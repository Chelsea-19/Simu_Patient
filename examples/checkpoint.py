import tempfile
from pathlib import Path
from simutrace.runtime import Session
from simutrace.batch import check


def offline(prompt, previous):
    raise TimeoutError()


def respond(prompt, previous):
    return (previous["result"] if previous else []) + [prompt]


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "demo.db"
    policy = {("start", "ask"): "open", ("open", "ask"): "open", ("open", "close"): "done"}
    Session(path, "training", policy).step(0, "a", "ask", "onset", respond)
    resumed = Session(path, "training", policy)
    event = resumed.step(1, "b", "ask", "duration", offline, fallback=respond)
    assert resumed.step(1, "b", "ask", "duration", offline) == event
    assert event["primary_attempts"] == 2 and event["provider"] == "fallback"
    assert resumed.step(2, "c", "close", "summary", respond)["result"] == ["onset", "duration", "summary"]
    print(check(resumed.trace()))

