# Engineering notes

## Runtime boundaries

| Boundary | Contract | Failure behavior |
|---|---|---|
| Streamlit views → services | Pass patient and encounter IDs together for structured turns. Switch the active patient only after setup succeeds. | A mismatched pair, closed interview or premature scoring request fails before model work. |
| Interview → provider | Filter known role overrides before disclosure analysis and generation. Keep previously blocked instructions out of dialogue history. | A fixed boundary response is recorded. Pattern matching has limited coverage. |
| Router → case | Stage permissions, YAML unlock conditions and duplicate checks control structured evidence. | An invalid tool request is recorded without inventing findings. |
| Plan → supervisor | A finish request triggers authored rules. Only an approved attempt reaches assessment. | The learner can revise a blocked plan. An interrupted assessment can be retried separately. |
| Trace → viewer | The next event witnesses the preceding transition. The last step uses the current stage. | Mixed-session projections fail. Runtime exports omit dialogue, IDs, parameters and raw values. |

The [runtime trace](../app/services/trace_view.py) and [static build](../scripts/build_showcase.py) share the same projection. Only the static builder adds selected synthetic dialogue and findings from repository fixtures. Never use it on real sessions. The simulator uses local SQLite and session IDs for demo recovery. Treat an ID like a private resume link. The app offers no production identity, clinical validation or durable storage guarantee. Keep instructor mode off on shared deployments.

## Reproduce the release

Use a fresh Python 3.11 environment and a clean checkout without Streamlit secrets. The workflow runner replaces tracked synthetic fixtures, including timestamps and UUIDs.

```sh
python -m pip install -r requirements.txt
python -m pytest
python evaluation/run_workflow_evaluation.py
python -m pytest tests/test_workflow_evaluation.py tests/test_agent_contracts.py
python scripts/build_showcase.py
python -m http.server 8000 --directory build/site
```

Open [the local replay](http://localhost:8000/). The build packages one HTML document, local styles, JavaScript and an optional-to-watch video. The JSON projection is embedded into the page. A cold Streamlit instance cannot interrupt replay. To exercise the browser checks, install the Playwright version in [the workflow](../.github/workflows/verify.yml), run `npx playwright install chromium`, then `node showcase/smoke.cjs`. Set `SITE_URL` to test a deployed copy.

The [release workflow](../.github/workflows/verify.yml) checks every branch and pull request. A successful main run publishes only `build/site` to GitHub Pages. Streamlit Community Cloud tracks the separate root entry point `streamlit_app.py`. Runtime checks and synthetic regression results cover different questions. A failed Pages build leaves the previous deployment available. Revert a faulty change via a new commit and let the workflow rebuild. For a broken simulator, check its runtime logs, provider selection, Python version and dependency installation separately.

## Compare providers

```sh
python -m evaluation.provider_probe
# Optional, sends synthetic prompts to the selected provider
python -m evaluation.provider_probe --candidate gemini
python -m evaluation.provider_probe --candidate ollama
```

The first command needs no API key. The other commands require a configured provider and may incur usage charges. Three independent synthetic turns check a neutral question, a known role override and a direct question. The report records response presence, a literal keyword, boundary behavior and end-to-end turn latency. It omits prompts, credentials and model responses. Keyword checks can miss paraphrases. Latency is descriptive for that run and includes local persistence. This small comparison does not measure model quality. The published workflows use MockProvider only.

## Where to start reading

1. [Stage permissions and trace writes](../app/services/clinical_skill_router.py)
2. [Session binding and service functions](../app/streamlit_services.py)
3. [Trace projection](../app/services/trace_view.py)
4. [End-to-end Streamlit session test](../tests/test_workbench.py)
5. [Boundary and data minimization tests](../tests/test_agent_contracts.py)
