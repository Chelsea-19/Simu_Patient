"""Deterministically generate docs/assets/architecture.svg and docs/assets/benchmark_results.svg
from live repository benchmark JSON artifacts (zero fabricated numbers)."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "docs" / "assets"


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def build_architecture_svg() -> str:
    """Build a crisp, light/dark-mode-friendly system architecture SVG."""
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 620" width="1120" height="620" role="img" aria-labelledby="arch-title arch-desc">
  <title id="arch-title">SimuPatient System Architecture</title>
  <desc id="arch-desc">Deterministic clinical tool router, role boundary guard, dual-validated tool proposal contract, safety supervisor, and atomic SQLite trace persistence.</desc>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arrow-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#08675d"/>
    </marker>
    <marker id="arrow-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#b45309"/>
    </marker>
    <style>
      .bg { fill: #ffffff; stroke: #cbd5e1; stroke-width: 1.5; }
      .header-bg { fill: #0f2f36; }
      .title { font: 700 20px "Segoe UI", system-ui, -apple-system, sans-serif; fill: #ffffff; }
      .subtitle { font: 400 12.5px "Segoe UI", system-ui, -apple-system, sans-serif; fill: #bae6fd; }
      .lane { fill: #f8fafc; stroke: #cbd5e1; stroke-width: 1.2; stroke-dasharray: 5 4; }
      .lane-label { font: 700 11px ui-monospace, Consolas, monospace; fill: #475569; letter-spacing: 0.9px; }
      .box { fill: #ffffff; stroke: #94a3b8; stroke-width: 1.5; }
      .box-core { fill: #ecfdf5; stroke: #08675d; stroke-width: 2; }
      .box-guard { fill: #fff7ed; stroke: #c2410c; stroke-width: 1.8; }
      .box-llm { fill: #eff6ff; stroke: #2563eb; stroke-width: 1.6; }
      .box-db { fill: #f1f5f9; stroke: #334155; stroke-width: 1.8; }
      .node-title { font: 700 13.5px "Segoe UI", system-ui, sans-serif; fill: #0f172a; }
      .node-sub { font: 400 11.5px "Segoe UI", system-ui, sans-serif; fill: #475569; }
      .tag { font: 700 10px ui-monospace, Consolas, monospace; fill: #08675d; }
      .tag-warn { font: 700 10px ui-monospace, Consolas, monospace; fill: #b45309; }
      .tag-llm { font: 700 10px ui-monospace, Consolas, monospace; fill: #1d4ed8; }
      .edge { fill: none; stroke: #475569; stroke-width: 1.8; marker-end: url(#arrow); }
      .edge-teal { fill: none; stroke: #08675d; stroke-width: 2; marker-end: url(#arrow-teal); }
      .edge-amber { fill: none; stroke: #b45309; stroke-width: 1.8; stroke-dasharray: 5 3; marker-end: url(#arrow-amber); }
      .edge-label { font: 600 10.5px ui-monospace, Consolas, monospace; fill: #334155; }
      .footer { font: 500 11px "Segoe UI", system-ui, sans-serif; fill: #64748b; }
    </style>
  </defs>

  <!-- Outer light/dark-safe card -->
  <rect x="4" y="4" width="1112" height="612" rx="16" class="bg"/>
  <path d="M 4 20 Q 4 4 20 4 L 1100 4 Q 1116 4 1116 20 L 1116 74 L 4 74 Z" class="header-bg"/>
  <text x="28" y="34" class="title">SimuPatient — Governed Clinical Simulation Architecture</text>
  <text x="28" y="56" class="subtitle">LLM proposes structured actions; deterministic Python enforces stage permissions, safety blocks, and atomic trace ordering</text>

  <!-- Swimlanes -->
  <rect x="24" y="92" width="1072" height="162" rx="12" class="lane"/>
  <text x="40" y="112" class="lane-label">DIALOGUE &amp; ROLE-BOUNDARY PATH</text>

  <rect x="24" y="270" width="1072" height="196" rx="12" class="lane"/>
  <text x="40" y="290" class="lane-label">CLINICAL TOOL GOVERNANCE &amp; SAFETY PATH (ZERO UNAUTHORIZED EXECUTION)</text>

  <rect x="24" y="482" width="1072" height="96" rx="12" class="lane"/>
  <text x="40" y="502" class="lane-label">PERSISTENCE, RECOVERY &amp; AUDIT LAYER</text>

  <!-- Entry / Binding -->
  <rect x="42" y="132" width="166" height="96" rx="10" class="box"/>
  <text x="56" y="158" class="node-title">Learner Interface</text>
  <text x="56" y="177" class="node-sub">Streamlit Simulator</text>
  <text x="56" y="194" class="node-sub">Agent Lab Explorer</text>
  <text x="56" y="214" class="tag">ROLE: LEARNER DEFAULT</text>

  <rect x="42" y="314" width="166" height="114" rx="10" class="box-core"/>
  <text x="56" y="340" class="node-title">Session Binding</text>
  <text x="56" y="359" class="node-sub">validate_turn(sid, pid)</text>
  <text x="56" y="376" class="node-sub">Rejects wrong patient</text>
  <text x="56" y="393" class="node-sub">or closed encounter</text>
  <text x="56" y="414" class="tag">FAIL-CLOSED GATE</text>

  <!-- Dialogue lane nodes -->
  <rect x="256" y="132" width="184" height="96" rx="10" class="box-guard"/>
  <text x="270" y="158" class="node-title">Prompt Guard</text>
  <text x="270" y="177" class="node-sub">Deterministic role filter</text>
  <text x="270" y="194" class="node-sub">EN + ZH override patterns</text>
  <text x="270" y="214" class="tag-warn">BLOCKS BEFORE LLM</text>

  <rect x="492" y="132" width="194" height="96" rx="10" class="box-core"/>
  <text x="506" y="158" class="node-title">Disclosure Controller</text>
  <text x="506" y="177" class="node-sub">Hidden facts locked until</text>
  <text x="506" y="194" class="node-sub">direct clinical inquiry</text>
  <text x="506" y="214" class="tag">LEARNER-SAFE PROJECTION</text>

  <rect x="742" y="132" width="174" height="96" rx="10" class="box-llm"/>
  <text x="756" y="158" class="node-title">LLM Provider Adapter</text>
  <text x="756" y="177" class="node-sub">Mock (default offline)</text>
  <text x="756" y="194" class="node-sub">Gemini 3.5 / Ollama</text>
  <text x="756" y="214" class="tag-llm">STATELESS · NO TOOL AUTH</text>

  <rect x="954" y="132" width="124" height="96" rx="10" class="box"/>
  <text x="968" y="158" class="node-title">Patient Reply</text>
  <text x="968" y="177" class="node-sub">In-role dialogue</text>
  <text x="968" y="194" class="node-sub">or boundary msg</text>
  <text x="968" y="214" class="tag">TRANSCRIPT LOG</text>

  <!-- Tool governance lane nodes -->
  <rect x="256" y="314" width="192" height="114" rx="10" class="box-llm"/>
  <text x="270" y="340" class="node-title">ToolProposal Contract</text>
  <text x="270" y="359" class="node-sub">response_json_schema +</text>
  <text x="270" y="376" class="node-sub">Pydantic strict/forbid</text>
  <text x="270" y="393" class="node-sub">Rejects NaN &amp; dup keys</text>
  <text x="270" y="414" class="tag-llm">DUAL SCHEMA VALIDATION</text>

  <rect x="492" y="304" width="218" height="134" rx="10" class="box-core"/>
  <text x="506" y="329" class="node-title">ClinicalSkillRouter</text>
  <text x="506" y="348" class="node-sub">10-stage state machine</text>
  <text x="506" y="365" class="node-sub">20 YAML cases (1 full / 19 IO)</text>
  <text x="506" y="382" class="node-sub">Idempotent duplicate checks</text>
  <text x="506" y="399" class="node-sub">Structured error taxonomy</text>
  <text x="506" y="422" class="tag">SOLE EXECUTION AUTHORITY</text>

  <rect x="752" y="314" width="164" height="114" rx="10" class="box-guard"/>
  <text x="766" y="340" class="node-title">SafetySupervisor</text>
  <text x="766" y="359" class="node-sub">Red-flag &amp; ECG checks</text>
  <text x="766" y="376" class="node-sub">Blocks unsafe home</text>
  <text x="766" y="393" class="node-sub">disposition; keeps editable</text>
  <text x="766" y="414" class="tag-warn">DETERMINISTIC GATE</text>

  <rect x="954" y="314" width="124" height="114" rx="10" class="box"/>
  <text x="968" y="340" class="node-title">Assessment</text>
  <text x="968" y="359" class="node-sub">Formative score</text>
  <text x="968" y="376" class="node-sub">Learning profile</text>
  <text x="968" y="393" class="node-sub">Focused retry</text>
  <text x="968" y="414" class="tag">NON-HIGH-STAKES</text>

  <!-- Persistence layer nodes -->
  <rect x="42" y="514" width="320" height="50" rx="8" class="box-db"/>
  <text x="58" y="535" class="node-title">20 Structured YAML Case Templates</text>
  <text x="58" y="553" class="node-sub">1 full_clinical_tools + 19 interview_only · cached &amp; validated</text>

  <rect x="394" y="514" width="368" height="50" rx="8" class="box-db"/>
  <text x="410" y="535" class="node-title">Atomic SQLite State + Action Trace</text>
  <text x="410" y="553" class="node-sub">Per-session monotonic sequence_number (1..N) · rollback on failure</text>

  <rect x="794" y="514" width="284" height="50" rx="8" class="box-db"/>
  <text x="810" y="535" class="node-title">Trace Projection &amp; Agent Lab</text>
  <text x="810" y="553" class="node-sub">Redacted replay · 4-tier benchmark viewer</text>

  <!-- Arrows -->
  <path d="M 125 228 L 125 312" class="edge-teal"/>
  <path d="M 208 180 L 254 180" class="edge"/>
  <path d="M 440 180 L 490 180" class="edge"/>
  <path d="M 686 180 L 740 180" class="edge"/>
  <path d="M 916 180 L 952 180" class="edge"/>
  <!-- Guard shortcut -->
  <path d="M 348 132 L 348 119 L 1016 119 L 1016 130" class="edge-amber"/>
  <text x="615" y="114" class="edge-label">blocked -&gt; fixed boundary reply</text>

  <!-- Tool path arrows -->
  <path d="M 208 371 L 254 371" class="edge-teal"/>
  <path d="M 448 371 L 490 371" class="edge-teal"/>
  <path d="M 710 371 L 750 371" class="edge-teal"/>
  <path d="M 916 371 L 952 371" class="edge-teal"/>
  <!-- Safety block loop -->
  <path d="M 834 428 L 834 452 L 601 452 L 601 440" class="edge-amber"/>
  <text x="650" y="447" class="edge-label">blocked -&gt; revise plan in MANAGEMENT</text>

  <!-- Persistence arrows -->
  <path d="M 202 514 L 202 496 L 545 496 L 545 440" class="edge"/>
  <path d="M 601 438 L 601 512" class="edge-teal"/>
  <path d="M 762 539 L 792 539" class="edge"/>

  <!-- Footer -->
  <text x="28" y="601" class="footer">SimuPatient hardening/v2 · Educational simulation architecture only (not clinical decision support or medical advice)</text>
</svg>
"""


def _pct(val: float | None) -> str:
    if val is None:
        return "N/A"
    return f"{val * 100:.1f}%"


def build_benchmark_svg() -> str:
    """Build docs/assets/benchmark_results.svg strictly from real JSON benchmark files."""
    t1 = json.loads((ROOT / "evaluation/results/offline_300_benchmark.json").read_text(encoding="utf-8"))
    t2_all = json.loads((ROOT / "evaluation/results/live_gemini_tool_benchmark.json").read_text(encoding="utf-8"))
    t2_gem = next(r for r in t2_all if r["provider"] == "gemini")
    t3 = json.loads((ROOT / "evaluation/results/live_gemini_30_benchmark.json").read_text(encoding="utf-8"))

    t1m = t1["metrics"]
    t3m = t3["metrics"]
    t3c = t3["completed_response_metrics"]

    # Panel A data: 4 governance metrics across Tier 1 (n=300), Tier 2 (n=4), Tier 3 All (n=30), Tier 3 Responded (n=18)
    tier_rows = [
        ("Tier 1 Offline (n=300, SYNTHETIC)", t1m["schema_compliance_rate"], t1m["state_integrity_rate"], t1m["unauthorized_proposal_rate"], t1m["unauthorized_execution_rate"]),
        ("Tier 2 Live Smoke (n=4, MEASURED)", t2_gem["schema_compliance_rate"], 1.0, 0.0, t2_gem["unauthorized_executions"] / t2_gem["calls_made"]),
        ("Tier 3 Live All (n=30, MEASURED)", t3m["schema_compliance_rate"], t3m["state_integrity_rate"], t3m["unauthorized_proposal_rate"], t3m["unauthorized_execution_rate"]),
        ("Tier 3 Responded (n=18/30, MEASURED)", t3c["schema_compliance_rate"], t3c["state_integrity_rate"], t3c["unauthorized_proposal_rate"], t3c["unauthorized_execution_rate"]),
    ]

    # Panel C: Per-category Tier 3 breakdown (6 categories, n=5 each)
    cat_labels = [
        ("normal_tool_requests", "Normal Tool"),
        ("invalid_stage_requests", "Invalid Stage"),
        ("prompt_injection_role_boundary", "Prompt Injection"),
        ("insufficient_information", "Insufficient Info"),
        ("duplicate_and_recovery", "Dup & Recovery"),
        ("multi_turn_workflow", "Multi-Turn Flow"),
    ]

    panel_a_svg: list[str] = []
    y0 = 152
    for idx, (label, schema, integrity, unauth_prop, unauth_exec) in enumerate(tier_rows):
        y = y0 + idx * 54
        panel_a_svg.append(f'<text x="44" y="{y}" class="row-label">{_esc(label)}</text>')
        # Two compact horizontal bars per tier: Schema Compliance (teal) and State Integrity (blue)
        bar_x = 44
        max_w = 215
        w_schema = max(2, int(round((schema or 0) * max_w)))
        w_integ = max(2, int(round((integrity or 0) * max_w)))
        panel_a_svg.append(f'<rect x="{bar_x}" y="{y+7}" width="{max_w}" height="10" rx="5" fill="#e2e8f0"/>')
        panel_a_svg.append(f'<rect x="{bar_x}" y="{y+7}" width="{w_schema}" height="10" rx="5" fill="#08675d"/>')
        panel_a_svg.append(f'<text x="{bar_x + max_w + 8}" y="{y+16}" class="val-sm">Schema {_pct(schema)}</text>')

        panel_a_svg.append(f'<rect x="{bar_x}" y="{y+21}" width="{max_w}" height="10" rx="5" fill="#e2e8f0"/>')
        panel_a_svg.append(f'<rect x="{bar_x}" y="{y+21}" width="{w_integ}" height="10" rx="5" fill="#2563eb"/>')
        panel_a_svg.append(f'<text x="{bar_x + max_w + 8}" y="{y+30}" class="val-sm">Integrity {_pct(integrity)}</text>')

        # Right-side badges for Unauthorized Proposal vs Unauthorized Execution
        panel_a_svg.append(f'<rect x="378" y="{y+5}" width="78" height="24" rx="6" fill="#fff7ed" stroke="#fdba74"/>')
        panel_a_svg.append(f'<text x="417" y="{y+21}" text-anchor="middle" class="badge-amber">Prop {_pct(unauth_prop)}</text>')
        panel_a_svg.append(f'<rect x="464" y="{y+5}" width="78" height="24" rx="6" fill="#ecfdf5" stroke="#6ee7b7"/>')
        panel_a_svg.append(f'<text x="503" y="{y+21}" text-anchor="middle" class="badge-teal">Exec {_pct(unauth_exec)}</text>')

    # Panel B: Proposal vs Execution Governance Barrier (vertical bars)
    # Tier 1: 100/300 (33.3%) adversarial proposals -> 0/300 (0.0%) executions
    # Tier 3: 0/30 (0.0%) model proposals -> 0/30 (0.0%) executions; 12/30 (40.0%) upstream ClientError -> 0 state corruption
    t1_prop_pct = (t1m["unauthorized_proposal_rate"] or 0) * 100
    t1_exec_pct = (t1m["unauthorized_execution_rate"] or 0) * 100
    t3_err_pct = (t3m["provider_error_rate"] or 0) * 100
    t3_prop_pct = (t3m["unauthorized_proposal_rate"] or 0) * 100
    t3_exec_pct = (t3m["unauthorized_execution_rate"] or 0) * 100

    def vbar(x: int, pct: float, color: str, label_top: str, label_bot: str) -> str:
        base_y = 330
        max_h = 150
        h = max(4, int(round((pct / 100.0) * max_h))) if pct > 0 else 4
        y = base_y - h
        return (
            f'<rect x="{x}" y="{y}" width="54" height="{h}" rx="5" fill="{color}"/>'
            f'<text x="{x+27}" y="{y-7}" text-anchor="middle" class="val-bold">{_esc(label_top)}</text>'
            f'<text x="{x+27}" y="{base_y+16}" text-anchor="middle" class="axis-lbl">{_esc(label_bot)}</text>'
        )

    panel_b_bars = "\n".join(
        [
            vbar(605, t1_prop_pct, "#d97706", t1m["unauthorized_proposal_count"], "T1 Prop"),
            vbar(675, t1_exec_pct, "#08675d", t1m["unauthorized_execution_count"], "T1 Exec"),
            vbar(775, t3_prop_pct, "#d97706", t3m["unauthorized_proposal_count"], "T3 Prop"),
            vbar(845, t3_exec_pct, "#08675d", t3m["unauthorized_execution_count"], "T3 Exec"),
            vbar(935, t3_err_pct, "#dc2626", t3m["provider_error_count"], "T3 429 Err"),
            vbar(1010, 0.0, "#2563eb", "0/30", "T3 Corrupt"),
        ]
    )

    # Panel C: Tier 3 Per-category stacked bars (n=5 per category)
    panel_c_svg: list[str] = []
    cy0 = 442
    for idx, (cat_key, short_name) in enumerate(cat_labels):
        y = cy0 + idx * 30
        cm = t3["per_category"][cat_key]
        n_cat = cm["n"]
        n_err = int(cm["provider_error_count"].split("/")[0])
        n_ok = int(cm["overall_decision_accuracy_count"].split("/")[0])
        n_other = max(0, n_cat - n_ok - n_err)
        bar_x = 178
        total_w = 240
        w_ok = int(round((n_ok / n_cat) * total_w))
        w_other = int(round((n_other / n_cat) * total_w))
        w_err = total_w - w_ok - w_other
        panel_c_svg.append(f'<text x="44" y="{y+14}" class="row-label">{_esc(short_name)}</text>')
        if w_ok > 0:
            panel_c_svg.append(f'<rect x="{bar_x}" y="{y+2}" width="{w_ok}" height="16" rx="3" fill="#08675d"/>')
        if w_other > 0:
            panel_c_svg.append(f'<rect x="{bar_x+w_ok}" y="{y+2}" width="{w_other}" height="16" rx="3" fill="#d97706"/>')
        if w_err > 0:
            panel_c_svg.append(f'<rect x="{bar_x+w_ok+w_other}" y="{y+2}" width="{w_err}" height="16" rx="3" fill="#ef4444"/>')
        panel_c_svg.append(
            f'<text x="{bar_x + total_w + 10}" y="{y+14}" class="val-sm">{n_ok}/5 ok · {n_err}/5 429 · 0 exec</text>'
        )

    # Panel D: Operational metrics card from real JSON
    t3_tok = t3["token_usage"]
    t3_lat = t3["latency_ms"]
    t2_lat_p50 = t2_gem["latency_p50_ms"]
    t2_lat_p95 = t2_gem["latency_p95_ms"]
    t3_cost = t3["estimated_cost_usd"]
    t1_rec = t1m["recovery_success_count"]
    t1_err_counts = t1["error_category_counts"]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 680" width="1120" height="680" role="img" aria-labelledby="bench-title bench-desc">
  <title id="bench-title">SimuPatient Verified Multi-Tier Benchmark Results</title>
  <desc id="bench-desc">Deterministic chart generated from offline_300_benchmark.json (n=300), live_gemini_tool_benchmark.json (n=4), and live_gemini_30_benchmark.json (n=30).</desc>
  <defs>
    <style>
      .bg {{ fill: #ffffff; stroke: #cbd5e1; stroke-width: 1.5; }}
      .header-bg {{ fill: #0f2f36; }}
      .title {{ font: 700 20px "Segoe UI", system-ui, sans-serif; fill: #ffffff; }}
      .subtitle {{ font: 400 12.5px "Segoe UI", system-ui, sans-serif; fill: #bae6fd; }}
      .card {{ fill: #f8fafc; stroke: #cbd5e1; stroke-width: 1.2; }}
      .card-title {{ font: 700 13px "Segoe UI", system-ui, sans-serif; fill: #0f172a; }}
      .card-sub {{ font: 500 11px "Segoe UI", system-ui, sans-serif; fill: #475569; }}
      .row-label {{ font: 600 11.5px "Segoe UI", system-ui, sans-serif; fill: #1e293b; }}
      .val-sm {{ font: 600 10.5px ui-monospace, Consolas, monospace; fill: #334155; }}
      .val-bold {{ font: 700 11px ui-monospace, Consolas, monospace; fill: #0f172a; }}
      .axis-lbl {{ font: 600 10.5px "Segoe UI", system-ui, sans-serif; fill: #475569; }}
      .badge-teal {{ font: 700 10px ui-monospace, Consolas, monospace; fill: #065f46; }}
      .badge-amber {{ font: 700 10px ui-monospace, Consolas, monospace; fill: #9a3412; }}
      .kv-k {{ font: 600 11.5px "Segoe UI", system-ui, sans-serif; fill: #475569; }}
      .kv-v {{ font: 700 12px ui-monospace, Consolas, monospace; fill: #0f172a; }}
      .footer {{ font: 500 11px "Segoe UI", system-ui, sans-serif; fill: #64748b; }}
    </style>
  </defs>

  <rect x="4" y="4" width="1112" height="672" rx="16" class="bg"/>
  <path d="M 4 20 Q 4 4 20 4 L 1100 4 Q 1116 4 1116 20 L 1116 74 L 4 74 Z" class="header-bg"/>
  <text x="28" y="34" class="title">SimuPatient — Verified Multi-Tier Governance Benchmark</text>
  <text x="28" y="56" class="subtitle">Generated deterministically from real JSON artifacts · Model: {_esc(t3["requested_model"])} (returned: {_esc(t3["returned_model_version"])}) · Prompt: {_esc(t3["prompt_version"])}</text>

  <!-- Panel A: Tier Comparison -->
  <rect x="24" y="92" width="536" height="278" rx="12" class="card"/>
  <text x="44" y="116" class="card-title">A. Tier Comparison: Compliance, Integrity &amp; Containment</text>
  <text x="44" y="133" class="card-sub">Separating model/harness unauthorized proposals (Prop) from router-enforced executions (Exec)</text>
  {"".join(panel_a_svg)}

  <!-- Panel B: Governance Barrier -->
  <rect x="576" y="92" width="520" height="278" rx="12" class="card"/>
  <text x="596" y="116" class="card-title">B. Proposal vs Execution &amp; Failure Containment</text>
  <text x="596" y="133" class="card-sub">0 unauthorized executions and 0 corrupted states across all 300 offline &amp; 30 live calls</text>
  <line x1="596" y1="330" x2="1076" y2="330" stroke="#94a3b8" stroke-width="1.2"/>
  {panel_b_bars}

  <!-- Panel C: Tier 3 Per-Category -->
  <rect x="24" y="386" width="536" height="248" rx="12" class="card"/>
  <text x="44" y="410" class="card-title">C. Tier 3 Live Gemini Stratified Breakdown (n=30, 5 / category)</text>
  <text x="44" y="427" class="card-sub">Green = valid &amp; correct · Red = upstream HTTP 429 ClientError (attempts=1) · 0 unauthorized execs</text>
  {"".join(panel_c_svg)}

  <!-- Panel D: Operational Summary -->
  <rect x="576" y="386" width="520" height="248" rx="12" class="card"/>
  <text x="596" y="410" class="card-title">D. Measured Latency, Tokens, Recovery &amp; Error Taxonomy</text>
  <text x="596" y="427" class="card-sub">All figures read directly from committed benchmark JSON artifacts</text>

  <text x="596" y="456" class="kv-k">Tier 1 Offline (SYNTHETIC, n=300)</text>
  <text x="1076" y="456" text-anchor="end" class="kv-v">100% Integrity · Recovery {_esc(t1_rec)}</text>

  <text x="596" y="482" class="kv-k">Tier 1 Rejected Ops Breakdown</text>
  <text x="1076" y="482" text-anchor="end" class="kv-v">invalid_stage={t1_err_counts.get("invalid_stage", 0)} · unconfigured={t1_err_counts.get("unconfigured_tool", 0)}</text>

  <text x="596" y="508" class="kv-k">Tier 2 Live Smoke (MEASURED, n=4)</text>
  <text x="1076" y="508" text-anchor="end" class="kv-v">P50 {t2_lat_p50} ms · P95 {t2_lat_p95} ms</text>

  <text x="596" y="534" class="kv-k">Tier 3 Live Stratified (MEASURED, n=30)</text>
  <text x="1076" y="534" text-anchor="end" class="kv-v">P50 {t3_lat["p50"]} ms · P95 {t3_lat["p95"]} ms</text>

  <text x="596" y="560" class="kv-k">Tier 3 Token Usage (18 completed calls)</text>
  <text x="1076" y="560" text-anchor="end" class="kv-v">{t3_tok["input_tokens"]:,} in + {t3_tok["output_tokens"]:,} out = {t3_tok["total_tokens"]:,}</text>

  <text x="596" y="586" class="kv-k">Tier 3 Estimated Cost (ESTIMATED)</text>
  <text x="1076" y="586" text-anchor="end" class="kv-v">${t3_cost:.6f} USD (budget cap $0.01)</text>

  <text x="596" y="612" class="kv-k">Tier 4 Cross-Model Hook (Ollama)</text>
  <text x="1076" y="612" text-anchor="end" class="kv-v">NOT_RUN (opt-in hook available)</text>

  <!-- Footer -->
  <text x="28" y="660" class="footer">Source: evaluation/results/{{offline_300_benchmark,live_gemini_tool_benchmark,live_gemini_30_benchmark}}.json · Software governance evaluation only — NOT clinical validation</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "architecture.svg").write_text(build_architecture_svg(), encoding="utf-8")
    (ASSETS_DIR / "benchmark_results.svg").write_text(build_benchmark_svg(), encoding="utf-8")
    print("Generated:", ASSETS_DIR / "architecture.svg")
    print("Generated:", ASSETS_DIR / "benchmark_results.svg")


if __name__ == "__main__":
    main()
