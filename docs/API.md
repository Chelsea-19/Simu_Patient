# SQLite session recovery and inference policy

Python 3.11 or 3.12. Install the release and check the CLI.

```sh
python -m pip install https://github.com/Chelsea-19/Simu_Patient/releases/download/v0.2.1/simupatient_trace-0.2.1-py3-none-any.whl
simutrace --help
```

### Resume a governed session

```python
from simutrace.runtime import Session
from simutrace.batch import check
s = Session("local.db", "demo", {("start","ask"): "open"})
event = s.step(0, "turn-1", "ask", "onset", lambda payload, prior: {"topic": payload})
print(check(s.trace()))
```

Run `python examples/checkpoint.py` in the installed checkout for three turns, process-independent reopen, duplicate replay and injected timeout recovery. Use the last sequence number as the next version. Reusing the same ID requires identical JSON input, action and original version. Each inference receives payload and the previous event. Configure retries (0–3) and an explicit fallback callable for timeout or connection failures only.

SQLite holds a writer lock during inference. Set provider deadlines. Crashes before commit can repeat inference. Use read-only callbacks and synthetic data. Payloads and results are stored in plaintext. Authenticate and isolate session IDs in your application. This local library leaves the hosted simulator unchanged.
