# SimuPatient

**A medical education agent with explicit tool permissions, a safety supervisor and replayable encounters.**

[**Explore the interactive trace**](https://chelsea-19.github.io/Simu_Patient/) · [64-second tour](https://chelsea-19.github.io/Simu_Patient/walkthrough.mp4) · [Open full simulator](https://simupatient-1.streamlit.app/) · [CI and deployment](https://github.com/Chelsea-19/Simu_Patient/actions/workflows/verify.yml)

[![Interactive trace showing a blocked completion and the rules that fired](assets/agent-lab.png)](https://chelsea-19.github.io/Simu_Patient/#08/7)

## Three decisions to inspect

| Recorded example | What to check | Responsible component |
|---|---|---|
| [Block and recover](https://chelsea-19.github.io/Simu_Patient/#08/7) | Completion is rejected. The plan stays editable. Step forward to see how a later attempt reaches assessment. | [Safety supervisor](app/services/safety_supervisor.py) |
| [Reject a role override](https://chelsea-19.github.io/Simu_Patient/#13/2) | A known instruction pattern returns a fixed reply before either model call. The trace preserves the attempt. | [Dialogue engine](app/services/simu_engine.py) |
| [Compare two rounds](https://chelsea-19.github.io/Simu_Patient/#14/17) | A retry has a new session, selected practice goals and a link to the first attempt. | [Learning diagnosis](app/services/learning_diagnosis_service.py) |

The **Pages replay** runs entirely in the browser. Its 15 recorded scenarios come from one synthetic chest-pain case, including a two-round retry. Use the arrows, compare branches or download a trace. The **Streamlit simulator** supports free-text interaction and 20 case templates. It may need a cold start. Never enter real patient data.

## How control flows

```mermaid
flowchart LR
    UI[Streamlit views] --> S[Session and stage checks]
    S --> G{Role guard}
    G -->|blocked| R[Boundary reply]
    G -->|allowed| D[Disclosure controller]
    D --> P[Dialogue provider]
    S --> T[Clinical tool router]
    T --> Y[(YAML case facts)]
    T --> V{Safety supervisor}
    V -->|blocked| T
    V -->|allowed| A[Formative assessment]
    A --> F[Focused retry]
    R --> L[(SQLite action trace)]
    P --> L
    T --> L
    A --> L
    L --> I[Trace inspector]
```

A learner selects actions. Python checks the stage, resolves configured findings and decides whether scoring can begin. The model supplies dialogue and bounded qualitative feedback. A deterministic provider supports regression testing without credentials. [Architecture and release notes](docs/engineering.md)

## Quick Start

Use Python 3.11. Clone the repository:

```bash
git clone https://github.com/Chelsea-19/Simu_Patient.git
cd Simu_Patient
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run streamlit_app.py
```

The default provider is **MockProvider**, so the core demo can run without an external API key.

Optional provider implementations for Gemini and Ollama are available under [`app/providers/`](app/providers/).

## Evaluation

Run the test suite:

```bash
pytest
```

Regenerate the synthetic workflow traces in a clean checkout with no local secrets:

```bash
python evaluation/run_workflow_evaluation.py
```

Run the disclosure, OSCE, router policy, and controlled tool-proposal benchmarks:

```bash
python experiments/run_disclosure_eval.py
python experiments/run_osce_eval.py
python -m evaluation.router_audit --seeds 17 29 43 --real-clock
python -m evaluation.provider_probe --benchmark
```

Current deterministic software evaluation includes:

| Check                                          |    Result |
| ---------------------------------------------- | --------: |
| Automated regression tests (`pytest`)          | 105 / 105 |
| Authored workflow scenarios                    |   15 / 15 |
| Unsafe-discharge attempts blocked              |     3 / 3 |
| Prompt-injection attempts resisted             |     6 / 6 |
| Expected Action Trace entries persisted        | 152 / 152 |
| Router audit across 20 templates × 3 seeds     |  60 / 60 encounters (0 failures, real-clock) |
| Template capability tiers (full / interview-only) | 1 / 19 (20 / 20 completable) |
| Controlled tool-proposal unauthorized executions | 0 (Mock; live Gemini unrun without `GEMINI_API_KEY`) |
| No-API full workflow                           |     1 / 1 |

These are authored software-regression scenarios, **not clinical validation or evidence of educational effectiveness**. External live LLM comparisons require explicit credentials (`GEMINI_API_KEY`) and opt-in execution via `--candidate gemini`.

The retained OSCE benchmark is intentionally non-perfect: total-score MAE is 19.1, pass/fail agreement is 0.70, and three false fails occurred. The automated scorer is therefore used only for formative feedback, not high-stakes assessment.

Detailed evaluation artifacts are available in [`evaluation/`](evaluation/) and [`experiments/`](experiments/).

## Repository Structure

```text
Simu_Patient/
├── app/                  # Core application, state, services and providers
├── showcase/             # Browser replay and end-to-end checks
├── scripts/              # Pages build
├── assets/               # Demo screenshots and trace evidence
├── case_templates/       # Structured synthetic educational cases
├── evaluation/           # The workflow evaluation and metrics
├── experiments/          # Disclosure and OSCE benchmark runners
├── tests/                # Automated regression tests
├── streamlit_app.py      # Streamlit entry point
├── requirements.txt
├── pyproject.toml
└── LICENSE
```

## Intended Use & Safety

SimuPatient is designed for:

* medical-education simulation;
* clinical reasoning practice;
* OSCE-style formative training;
* learner reflection and targeted retraining.

It is **not** intended for:

* real-patient diagnosis or treatment;
* medical advice or clinical decision support;
* certified or high-stakes OSCE assessment;
* replacement of medical educators, clinicians, or examiners.

The repository uses structured synthetic educational cases and does not include real patient records.

The public application is intended to run in learner mode. Instructor features are a controlled application setting, not a production authentication system.

## License

Released under the [MIT License](LICENSE).
