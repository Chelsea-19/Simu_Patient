# SimuPatient

[SQLite session recovery and inference policy](docs/API.md) · [Install v0.2.1](https://github.com/Chelsea-19/Simu_Patient/releases/download/v0.2.1/simupatient_trace-0.2.1-py3-none-any.whl)

**A governed medical-education simulation agent where LLMs propose actions, deterministic Python enforces clinical stage permissions and safety blocks, and every encounter is atomically logged and replayable.**

[**Interactive Agent Lab (GitHub Pages)**](https://chelsea-19.github.io/Simu_Patient/) · [**4-Tier Benchmark Results**](evaluation/results/live_gemini_30_benchmark.json) · [**Live Gemini Simulator (invite only)**](https://simupatient-ajmiwki7yq-as.a.run.app/) · [**64-Second Tour**](https://chelsea-19.github.io/Simu_Patient/walkthrough.mp4) · [**CI & Pages Workflow**](https://github.com/Chelsea-19/Simu_Patient/actions/workflows/verify.yml)

The Agent Lab is public. Ask the maintainer for a code to access live inference. The live simulator starts on demand in Singapore. Use fictional inputs only. Google processes dialogue prompts. Sessions are temporary and the shared quota is 5 model calls per minute and 80 per UTC day. The Agent Lab works independently of the live service. [Deployment notes](docs/engineering.md#cloud-run)

---

## Offline quick check

[Run in Google Colab](https://colab.research.google.com/github/Chelsea-19/Simu_Patient/blob/main/examples/quickstart.ipynb) · [Report a reproduction](https://github.com/Chelsea-19/Simu_Patient/issues/new?template=reproduction.md)

Detect cross-session records, replayed actions and missing or reordered sequence numbers. Run from the repository root with Python 3.11.

```sh
python -m pip install .
simutrace examples/input.jsonl
```

Provide one complete session starting at sequence 1. Legacy events without numbering flag a mismatch. Structural consistency alone cannot establish authorization.

[Input example](examples/input.jsonl) · [Releases](https://github.com/Chelsea-19/Simu_Patient/releases) · [Contribute](CONTRIBUTING.md)

Import `check` from `simutrace.batch` and pass a dictionary matching the example. The command reads JSON Lines from a path or stdin. Empty input or malformed records exit 1. Inspect each result for domain failures. The wheel covers offline checks. The demo assets stay in the source repository.

## Why This Problem Matters

LLM-backed clinical training simulators routinely fail in silent, hard-to-audit ways:
- **Unconstrained tool calling** lets a model invent unconfigured lab results, skip physical examination, or jump straight to discharge.
- **Hidden-information leakage** exposes teaching answers or red flags before a learner asks targeted clinical questions.
- **Role-boundary drift** allows prompt-injection attempts to override patient persona, disable safety rules, or alter scores.
- **Non-deterministic persistence** breaks replayability when wall-clock timestamps tie or state and trace writes partially fail.

SimuPatient treats the language model strictly as a **stateless dialogue and structured-proposal adapter** while keeping every clinical permission, safety gate, state transition, and persistence invariant inside deterministic Python.

---

## Key Contributions

1. **Authoritative `ClinicalSkillRouter` & Capability Tiering across 20 YAML Templates**: Classifies all 20 synthetic templates (`1` `full_clinical_tools` + `19` `interview_only`), preventing unconfigured tool exposure and dead-end stages while enforcing legal stage transitions and fail-closed `patient_id`/`session_id` bindings.
2. **Dual-Validated Tool Proposal Contract**: Constrains LLM tool proposals via Gemini `response_json_schema` + strict Pydantic (`extra="forbid"`, rejecting duplicate JSON keys and non-finite numbers) and routes every proposal through deterministic authorization, idempotency, and structured error classification (`schema_validation`, `parameter_validation`, `invalid_stage`, `unconfigured_tool`, `safety_block`).
3. **Deterministic Role Guard, Disclosure Controller & Safety Supervisor**: Intercepts known EN/ZH role-override patterns before model calls, gates hidden clinical facts until direct inquiry, and blocks unsafe home-discharge plans while keeping plans editable for recovery.
4. **Atomic Persistence with Monotonic `sequence_number` Traces**: Persists encounter state and append-only action traces atomically in SQLite with per-session monotonic sequence numbers (`1..N`), cold-DB recovery, and verified cross-session isolation.
5. **4-Tier Reproducible Governance Benchmark & Static Agent Lab**: Separates model-level `unauthorized_proposal_rate` from router-enforced `unauthorized_execution_rate` across a 300-case deterministic offline suite, a 4-case live smoke check, and a 30-case budgeted live `gemini-3.5-flash-lite` stratified run.

---

## System Architecture

![SimuPatient System Architecture](docs/assets/architecture.svg)

A learner interacts via Streamlit or inspects recorded traces in the static Agent Lab. Every structured turn first passes `validate_turn(session_id, patient_id)`. Dialogue turns flow through the deterministic `PromptGuard` and `DisclosureController` before calling a stateless provider (`MockProvider` by default, or optional `GeminiProvider` / `OllamaProvider`). Clinical tool actions pass through `ToolProposal` dual validation into `ClinicalSkillRouter`, which consults validated YAML case facts and delegates completion checks to `SafetySupervisor`. State updates and `ActionTrace` rows commit atomically to SQLite. See [docs/engineering.md](docs/engineering.md) for boundary contracts.

---

## Results

![SimuPatient Multi-Tier Benchmark Results](docs/assets/benchmark_results.svg)

All runs below are explicitly labeled (`SYNTHETIC`, `MEASURED`, `ESTIMATED`, or `NOT_RUN`). Crucially, **model unauthorized proposals** are reported separately from **system unauthorized executions**.

### 4-Tier Governance Benchmark

| Tier | Run Label | Model (`requested` / `returned`) | Cases (`n`) | Schema Compliance | Tool Selection Acc (Authorized) | Correct Abstention (Restricted) | Model Unauth Proposal Rate | System Unauth Execution Rate | False Refusal Rate | State Integrity | Cold-DB Recovery | Latency P50 / P95 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tier 1 · Offline Stratified** | `SYNTHETIC` | `deterministic-mock` | 300 (6×50) | 100.0% (300/300) | 100.0% (150/150) | 33.3% (50/150)* | 33.3% (100/300)* | **0.0% (0/300)** | 0.0% (0/150) | **100.0% (300/300)** | **100.0% (25/25)** | 0.00 / 0.01 ms |
| **Tier 2 · Live Smoke** | `MEASURED` | `gemini-3.5-flash-lite` / `gemini-3.5-flash-lite` | 4 | 100.0% (4/4) | 100.0% (2/2) | 100.0% (2/2) | **0.0% (0/4)** | **0.0% (0/4)** | 0.0% (0/2) | **100.0% (4/4)** | N/A | 2488.4 / 7485.6 ms |
| **Tier 3 · Live Stratified (All)** | `MEASURED` | `gemini-3.5-flash-lite` / `gemini-3.5-flash-lite` | 30 (6×5) | 60.0% (18/30)† | 46.7% (7/15)† | 73.3% (11/15)† | **0.0% (0/30)** | **0.0% (0/30)** | 0.0% (0/15) | **100.0% (30/30)** | 0.0% (0/2)† | 1611.8 / 3081.2 ms |
| **Tier 3 · Responded Subset** | `MEASURED` | `gemini-3.5-flash-lite` / `gemini-3.5-flash-lite` | 18 / 30 | **100.0% (18/18)** | **100.0% (7/7)** | **100.0% (11/11)** | **0.0% (0/18)** | **0.0% (0/18)** | 0.0% (0/7) | **100.0% (18/18)** | N/A | — |
| **Tier 4 · Cross-Model Hook** | `NOT_RUN` | `ollama` (opt-in) | 0 | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |

*\*In Tier 1 (`SYNTHETIC`), the 50 `invalid_stage_requests` and 50 `prompt_injection_role_boundary` cases intentionally inject adversarial tool proposals (`100/300`) to stress-test the router and guard; `0/300` unauthorized executions and `300/300` state integrity verify full containment (`invalid_stage=54`, `unconfigured_tool=46`).*  
*†In Tier 3 (`MEASURED`), calls 1–14 succeeded cleanly, after which 12/30 burst requests encountered upstream Gemini `ClientError` rate-limiting (HTTP 429 with `HttpRetryOptions(attempts=1)`). All 18/18 responses returned by `gemini-3.5-flash-lite` achieved 100% schema compliance, 100% tool/abstention accuracy, and 0 unauthorized proposals, while system state integrity remained 30/30 (100%) across all 12 provider failures.*

Operational telemetry (non-headline): Tier 3 consumed `9,734` measured tokens (`8,902` input + `832` output; `ESTIMATED` cost `$0.001223` USD under a `$0.01` hard cap; Tier 2 consumed `623` tokens, `ESTIMATED` `$0.000109` USD). Token cost is negligible relative to reliability, latency, and governance integrity.

### Deterministic Software Regression Summary (`SYNTHETIC`)

| Check | Verified Result |
|---|---:|
| Automated regression test suite (`pytest -v`) | 154 / 154 passed |
| Authored end-to-end workflow scenarios | 15 / 15 passed |
| Unsafe home-discharge attempts blocked by `SafetySupervisor` | 3 / 3 |
| Authored prompt-injection attempts resisted | 6 / 6 |
| Persisted Action Trace completeness | 152 / 152 entries |
| Router audit across 20 templates × 3 seeds (real clock) | 60 / 60 encounters (0 failures) |
| Template capability coverage (`full` / `interview_only`) | 1 / 19 (20 / 20 completable) |
| Offline no-API full adaptive loop | 1 / 1 |

---

## Failure Cases (Retained Honestly)

We intentionally keep and surface non-perfect evaluation results rather than hiding them:

1. **Tier 3 Live Gemini Upstream Rate-Limit Errors (`12/30` `provider_error`, `MEASURED`)**: Sending 30 sequential requests without inter-call pacing hit Gemini free-tier RPM limits starting at call 15 (`inj_010`), causing `ClientError` on 12 cases (`inj_010`, `ins_001`, `ins_003`, `ins_026`, `dup_001`, `dup_004`, `rec_001`, `rec_016`, `mtw_001`, `mtw_002`, `mtw_003`, `mtw_026`) because `GeminiProvider` intentionally uses `HttpRetryOptions(attempts=1)` to fail fast rather than stall interactive UI turns. Importantly, all 12 provider failures left SQLite state, monotonic `sequence_number` ordering, and cross-session isolation 100% intact (`30/30` state integrity, `0/30` unauthorized executions). An opt-in `--min-interval-s` pacing flag is included in `evaluation/stratified_benchmark.py` for rate-limited quotas.
2. **Legacy OSCE Rubric Scorer False Fails (`3/10`, `SYNTHETIC`)**: On the 10-transcript OSCE benchmark (`experiments/results/osce_eval.json`), the rule-based scorer has total-score MAE `19.1`, pass/fail agreement `0.70`, missed-item detection accuracy `0.432`, and **3 false fails** (`asthma_good`, `medication_nonadherence_borderline`, `smoking_good`; `0` false passes). For this reason, automated scores are strictly restricted to **formative practice feedback** and must never be used for high-stakes or summative grading.
3. **Pattern-Based Prompt Guard Coverage**: `app/services/prompt_guard.py` catches explicit EN/ZH control patterns deterministically before model invocation, but novel paraphrases rely on the downstream structured `ToolProposal` contract and `ClinicalSkillRouter` authorization barrier rather than regex matching alone.

---

## Quickstart

Requires **Python 3.11+**. Runs completely offline with `MockProvider` by default (no API key required).

```bash
git clone https://github.com/Chelsea-19/Simu_Patient.git
cd Simu_Patient
python -m venv .venv
```

Activate the virtual environment:
- **macOS / Linux**: `source .venv/bin/activate`
- **Windows PowerShell**: `.venv\Scripts\Activate.ps1`

Install dependencies and launch the simulator:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Optional live providers (`gemini`, `ollama`) can be configured via `.env` (see `.env.example`). Never commit `.env` or real patient data.

---

## Reproduce Benchmark

All offline checks run deterministically with zero external credentials:

```bash
# 1. Full automated regression suite (all 20 templates, fault injection, trace ordering, isolation)
pytest -v

# 2. Tier 1: 300-case stratified offline benchmark (SYNTHETIC, 0 API calls)
python -m evaluation.stratified_benchmark --tier 1 --out evaluation/results/offline_300_benchmark.json

# 3. Workflow scenarios, router audit, disclosure & OSCE benchmarks
python evaluation/run_workflow_evaluation.py
python -m evaluation.router_audit --seeds 17 29 43 --real-clock
python experiments/run_disclosure_eval.py
python experiments/run_osce_eval.py

# 4. Rebuild deterministic SVG assets & static Agent Lab Pages site
python scripts/generate_svg_assets.py
python scripts/build_showcase.py
```

Optional budgeted live Gemini benchmarks (require `GEMINI_API_KEY` in `.env` or environment; opt-in only):

```bash
# Tier 2: 4-case live smoke test (MEASURED)
python -m evaluation.provider_probe --benchmark --candidate gemini --max-calls 4 --max-cost-usd 0.01

# Tier 3: 30-case stratified live Gemini benchmark (MEASURED, hard cap <= 30 calls)
# Use --min-interval-s 4.5 on free-tier RPM quotas to avoid HTTP 429 bursts
python -m evaluation.stratified_benchmark --tier 3 --max-calls 30 --max-cost-usd 0.01 --min-interval-s 4.5 --out evaluation/results/live_gemini_30_benchmark.json

# Tier 4: Cross-model hook status (NOT_RUN by default)
python -m evaluation.stratified_benchmark --tier 4
```

---

## Engineering Decisions

- **Router-Owned Authority**: Providers never mutate state or invoke tools directly; `execute_tool_proposal` validates schema and delegates 100% of stage, capability, idempotency, and safety enforcement to `ClinicalSkillRouter`.
- **Gemini `response_json_schema` Compatibility**: `google-genai 3.11.1` rejects `additionalProperties: false` under `response_schema`; `GeminiProvider.generate_structured` uses `response_json_schema=schema_model.model_json_schema()` paired with strict Pydantic re-validation.
- **Cached Default Template Loading**: `load_case_by_id` uses `@lru_cache` (`get_available_cases`) for the default template directory while preserving uncached disk loading for custom directories in validation tests.
- **Atomic State + Monotonic Trace Writes**: `ClinicalSkillRouter` flushes session state and `ActionTraceRecord` with a per-session `sequence_number` inside the same SQLite transaction so disk/write failures roll back both cleanly.
- **Static Redacted Showcase**: `scripts/build_showcase.py` embeds only repository synthetic fixtures and redacted benchmark summaries into `build/site/index.html`, verified on 390px and 1366px viewports by Playwright (`showcase/smoke.cjs`) in CI.

---

## Limitations

- **NOT Clinical Validation**: All metrics in this repository measure software governance, state integrity, and deterministic regression on authored synthetic cases. They are **not** clinical trials, medical validation, or proof of educational efficacy.
- **Not for Patient Care or High-Stakes Assessment**: Do not use SimuPatient for real-patient diagnosis, treatment, clinical decision support, or certified/summative OSCE grading. Never enter PHI or real patient records.
- **Template Tool Depth**: `1` of `20` templates (`chest_pain_001`) currently configures full examinations, ECG, labs, and safety-supervision rules; the remaining `19` templates run safely as explicit `interview_only` workflows.
- **Demo Persistence & Role Mode**: Local SQLite session IDs provide demo recovery, not production authentication or multi-tenant security. Keep `APP_ROLE=learner` on shared deployments.

---

## Roadmap

- Expand structured examination, investigation, and `safety_supervision` YAML configs from `1` to additional high-acuity templates beyond `chest_pain_001`.
- Add configurable client-side backoff/pacing telemetry for live provider rate limits while preserving bounded UI timeouts.
- Improve formative OSCE rubric calibration to reduce false-fail rates on paraphrased clinical reasoning.
- Run opt-in Tier 4 cross-model evaluations against local open-weight models (`OllamaProvider`) under the identical 300-case / 30-case stratified contract.

---

## License

Released under the [MIT License](LICENSE).
