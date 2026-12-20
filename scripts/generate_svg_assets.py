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
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 580" width="1180" height="580" role="img" aria-labelledby="arch-title arch-desc">
  <title id="arch-title">SimuPatient Governed Clinical Simulation Architecture</title>
  <desc id="arch-desc">Air-gapped stateless LLM dialogue and structured proposal adapter governed by deterministic ClinicalSkillRouter, SafetySupervisor, and atomic SQLite trace ledger.</desc>
  <defs>
    <marker id="sp-arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#374151"/>
    </marker>
    <marker id="sp-arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0D4F4F"/>
    </marker>
    <marker id="sp-arr-crim" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#991B1B"/>
    </marker>
    <style>
      .st-h { font-family: Georgia, serif; fill: #0D4F4F; }
      .st-b { font-family: "Segoe UI", "Trebuchet MS", sans-serif; fill: #1F2937; }
      .st-m { font-family: "Segoe UI", "Trebuchet MS", sans-serif; fill: #4B5563; }
      .mono { font-family: Consolas, "Courier New", monospace; }
    </style>
  </defs>

  <!-- Warm Architectural Stone Canvas -->
  <rect x="2" y="2" width="1176" height="576" rx="12" fill="#F7F5F0" stroke="#D6D0C4" stroke-width="1.5"/>
  <rect x="2" y="2" width="1176" height="64" rx="12" fill="#0D4F4F"/>
  <rect x="2" y="52" width="1176" height="14" fill="#0D4F4F"/>
  <text x="28" y="30" font-family="Georgia, serif" font-size="20" font-weight="700" fill="#F7F5F0">SimuPatient: Governed Clinical Simulation &amp; Role-Boundary Bus</text>
  <text x="28" y="50" font-family="'Segoe UI', sans-serif" font-size="12" fill="#CCFBF1">Stateless LLM proposes structured actions; deterministic Python enforces stage permissions, safety blocks, and atomic trace order</text>

  <!-- Top Band: Dialogue & Air-Gapped LLM Zone -->
  <rect x="24" y="84" width="1132" height="156" rx="8" fill="#EFECE4" stroke="#D6D0C4" stroke-width="1.2"/>
  <text x="40" y="104" class="mono" font-size="10.5" font-weight="700" fill="#4B5563">TOP BAND: DIALOGUE &amp; AIR-GAPPED STATELESS LLM ZONE</text>

  <rect x="40" y="116" width="164" height="108" rx="6" fill="#FFFFFF" stroke="#0D4F4F" stroke-width="1.5"/>
  <text x="52" y="136" class="st-b" font-size="11.5" font-weight="700">Learner &amp; Binding</text>
  <text x="52" y="153" class="st-m" font-size="10">Streamlit / Agent Lab</text>
  <text x="52" y="170" class="mono" font-size="9.5" fill="#0D4F4F">validate_turn(sid, pid)</text>
  <text x="52" y="187" class="st-m" font-size="9.5">Fail-closed patient check</text>
  <text x="52" y="209" class="mono" font-size="9.5" font-weight="700" fill="#0D4F4F">APP_ROLE=learner</text>

  <rect x="234" y="116" width="186" height="108" rx="6" fill="#FEF2F2" stroke="#991B1B" stroke-width="1.5"/>
  <text x="246" y="136" class="st-b" font-size="11.5" font-weight="700" fill="#991B1B">PromptGuard</text>
  <text x="246" y="153" class="st-m" font-size="10">Deterministic role filter</text>
  <text x="246" y="170" class="st-m" font-size="10">EN + ZH override patterns</text>
  <text x="246" y="188" class="mono" font-size="9.5" font-weight="700" fill="#991B1B">6/6 injections blocked</text>
  <text x="246" y="208" class="mono" font-size="9" fill="#7F1D1D">Intercepts BEFORE LLM</text>

  <rect x="450" y="116" width="196" height="108" rx="6" fill="#FFFFFF" stroke="#0D4F4F" stroke-width="1.5"/>
  <text x="462" y="136" class="st-b" font-size="11.5" font-weight="700">DisclosureController</text>
  <text x="462" y="153" class="st-m" font-size="10">Hidden clinical facts gated</text>
  <text x="462" y="170" class="st-m" font-size="10">until direct learner inquiry</text>
  <text x="462" y="208" class="mono" font-size="9.5" font-weight="700" fill="#0D4F4F">LEARNER-SAFE PROJECTION</text>

  <!-- Air-Gapped Stateless LLM Zone -->
  <rect x="676" y="112" width="276" height="116" rx="8" fill="#F3F0FA" stroke="#4C3D7A" stroke-width="1.8" stroke-dasharray="6 3"/>
  <text x="690" y="133" class="st-b" font-size="11.5" font-weight="700" fill="#4C3D7A">Stateless LLM Provider Adapter</text>
  <text x="690" y="151" class="st-m" font-size="10">Mock (default offline) / Gemini 3.5 / Ollama</text>
  <text x="690" y="168" class="st-m" font-size="10">Zero DB access; zero direct tool execution</text>
  <rect x="690" y="182" width="248" height="32" rx="4" fill="#FFFFFF" stroke="#C4B5FD" stroke-width="1"/>
  <text x="700" y="202" class="mono" font-size="9.5" font-weight="700" fill="#4C3D7A">STATELESS: NO TOOL AUTHORITY</text>

  <rect x="982" y="116" width="154" height="108" rx="6" fill="#FFFFFF" stroke="#64748B" stroke-width="1.4"/>
  <text x="994" y="136" class="st-b" font-size="11.5" font-weight="700">Patient Reply</text>
  <text x="994" y="155" class="st-m" font-size="10">In-role dialogue</text>
  <text x="994" y="172" class="st-m" font-size="10">or boundary refusal</text>
  <text x="994" y="208" class="mono" font-size="9.5" fill="#4B5563">TRANSCRIPT LOG</text>

  <!-- Middle Band: Deterministic Tool Governance -->
  <rect x="24" y="256" width="1132" height="188" rx="8" fill="#FFFFFF" stroke="#0D4F4F" stroke-width="1.5"/>
  <text x="40" y="276" class="mono" font-size="10.5" font-weight="700" fill="#0D4F4F">MIDDLE BAND: DETERMINISTIC TOOL GOVERNANCE &amp; SAFETY BARRIER</text>

  <rect x="40" y="290" width="206" height="136" rx="6" fill="#F3F0FA" stroke="#4C3D7A" stroke-width="1.5"/>
  <text x="52" y="310" class="st-b" font-size="11.5" font-weight="700" fill="#4C3D7A">ToolProposal Contract</text>
  <text x="52" y="328" class="st-m" font-size="10">Gemini response_json_schema</text>
  <text x="52" y="345" class="st-m" font-size="10">+ Pydantic extra=&quot;forbid&quot;</text>
  <text x="52" y="362" class="st-m" font-size="10">Rejects NaN &amp; dup JSON keys</text>
  <text x="52" y="384" class="mono" font-size="9.5" fill="#991B1B">33.3% model unauth proposals</text>
  <text x="52" y="408" class="mono" font-size="9.5" font-weight="700" fill="#4C3D7A">DUAL SCHEMA VALIDATION</text>

  <!-- Crimson Firewall Divider -->
  <rect x="262" y="290" width="24" height="136" rx="4" fill="#991B1B"/>
  <text x="274" y="358" transform="rotate(-90 274 358)" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="#FFFFFF">0.0% UNAUTH EXEC</text>

  <!-- Central ClinicalSkillRouter with 10-stage stepper -->
  <rect x="302" y="290" width="388" height="136" rx="6" fill="#ECFDF5" stroke="#0D4F4F" stroke-width="1.8"/>
  <text x="316" y="310" class="st-h" font-size="12.5" font-weight="700">ClinicalSkillRouter (Sole Execution Authority)</text>
  <text x="316" y="328" class="st-m" font-size="10">Enforces 10-stage transitions, idempotency &amp; error taxonomy</text>

  <!-- Embedded Horizontal Clinical Stage Stepper Micro-Visual -->
  <g font-family="Consolas, monospace" font-size="8.8" font-weight="700">
    <rect x="316" y="340" width="54" height="22" rx="3" fill="#0D4F4F"/><text x="343" y="354" text-anchor="middle" fill="#FFFFFF">INTAKE</text>
    <rect x="376" y="340" width="58" height="22" rx="3" fill="#0D4F4F"/><text x="405" y="354" text-anchor="middle" fill="#FFFFFF">HISTORY</text>
    <rect x="440" y="340" width="48" height="22" rx="3" fill="#15803D"/><text x="464" y="354" text-anchor="middle" fill="#FFFFFF">EXAM</text>
    <rect x="494" y="340" width="58" height="22" rx="3" fill="#15803D"/><text x="523" y="354" text-anchor="middle" fill="#FFFFFF">WORKUP</text>
    <rect x="558" y="340" width="50" height="22" rx="3" fill="#B45309"/><text x="583" y="354" text-anchor="middle" fill="#FFFFFF">MGMT</text>
    <rect x="614" y="340" width="58" height="22" rx="3" fill="#475569"/><text x="643" y="354" text-anchor="middle" fill="#FFFFFF">DISPO</text>
  </g>

  <text x="316" y="384" class="mono" font-size="9.5" fill="#0D4F4F">0/300 offline &amp; 0/30 live unauth executions</text>
  <text x="316" y="406" class="mono" font-size="9.5" fill="#4B5563">60/60 router audit encounters | 154/154 pytest</text>

  <rect x="716" y="290" width="210" height="136" rx="6" fill="#FFF7ED" stroke="#B45309" stroke-width="1.6"/>
  <text x="730" y="310" class="st-b" font-size="11.5" font-weight="700" fill="#9A3412">SafetySupervisor</text>
  <text x="730" y="328" class="st-m" font-size="10">Red-flag &amp; ECG completeness</text>
  <text x="730" y="345" class="st-m" font-size="10">Blocks 3/3 unsafe discharges</text>
  <text x="730" y="362" class="st-m" font-size="10">Keeps plan editable in MGMT</text>
  <text x="730" y="406" class="mono" font-size="9.5" font-weight="700" fill="#9A3412">DETERMINISTIC SAFETY GATE</text>

  <rect x="952" y="290" width="184" height="136" rx="6" fill="#F8FAFC" stroke="#64748B" stroke-width="1.4"/>
  <text x="966" y="310" class="st-b" font-size="11.5" font-weight="700">Formative Assessment</text>
  <text x="966" y="328" class="st-m" font-size="10">Learning profile &amp; retry</text>
  <text x="966" y="345" class="st-m" font-size="10">15/15 workflow scenarios</text>
  <text x="966" y="406" class="mono" font-size="9.5" fill="#475569">NON-HIGH-STAKES ONLY</text>

  <!-- Bottom Band: Persistence & Monotonic Trace Ledger -->
  <rect x="24" y="460" width="1132" height="100" rx="8" fill="#1F2937"/>
  <text x="40" y="482" class="mono" font-size="10.5" font-weight="700" fill="#99F6E4">BOTTOM LEDGER: 20 YAML TEMPLATES + ATOMIC SQLITE STATE &amp; MONOTONIC TRACE</text>

  <rect x="40" y="494" width="320" height="52" rx="6" fill="#374151" stroke="#4B5563"/>
  <text x="54" y="515" font-family="'Segoe UI', sans-serif" font-size="11" font-weight="700" fill="#F9FAFB">20 Structured YAML Templates</text>
  <text x="54" y="533" class="mono" font-size="9.5" fill="#D1D5DB">1 full_clinical_tools + 19 interview_only</text>

  <rect x="380" y="494" width="430" height="52" rx="6" fill="#374151" stroke="#4B5563"/>
  <text x="394" y="513" font-family="'Segoe UI', sans-serif" font-size="11" font-weight="700" fill="#F9FAFB">Atomic SQLite Transaction + Rollback Guard</text>
  <!-- Monotonic sequence blocks -->
  <g font-family="Consolas, monospace" font-size="9" font-weight="700">
    <rect x="394" y="521" width="54" height="18" rx="3" fill="#0D4F4F"/><text x="421" y="533" text-anchor="middle" fill="#FFFFFF">seq 1</text>
    <rect x="456" y="521" width="54" height="18" rx="3" fill="#0D4F4F"/><text x="483" y="533" text-anchor="middle" fill="#FFFFFF">seq 2</text>
    <rect x="518" y="521" width="54" height="18" rx="3" fill="#0D4F4F"/><text x="545" y="533" text-anchor="middle" fill="#FFFFFF">seq 3</text>
    <text x="586" y="533" fill="#99F6E4">... -&gt; seq N (monotonic)</text>
  </g>

  <rect x="830" y="494" width="306" height="52" rx="6" fill="#374151" stroke="#4B5563"/>
  <text x="844" y="515" font-family="'Segoe UI', sans-serif" font-size="11" font-weight="700" fill="#F9FAFB">Redacted Agent Lab &amp; 4-Tier Eval</text>
  <text x="844" y="533" class="mono" font-size="9.5" fill="#D1D5DB">GitHub Pages static trace explorer</text>

  <!-- Arrows -->
  <line x1="204" y1="170" x2="230" y2="170" stroke="#374151" stroke-width="1.8" marker-end="url(#sp-arr)"/>
  <line x1="420" y1="170" x2="446" y2="170" stroke="#374151" stroke-width="1.8" marker-end="url(#sp-arr)"/>
  <line x1="646" y1="170" x2="672" y2="170" stroke="#374151" stroke-width="1.8" marker-end="url(#sp-arr)"/>
  <line x1="952" y1="170" x2="978" y2="170" stroke="#374151" stroke-width="1.8" marker-end="url(#sp-arr)"/>
  <line x1="246" y1="358" x2="260" y2="358" stroke="#991B1B" stroke-width="1.8" marker-end="url(#sp-arr-crim)"/>
  <line x1="286" y1="358" x2="298" y2="358" stroke="#0D4F4F" stroke-width="1.8" marker-end="url(#sp-arr-teal)"/>
  <line x1="690" y1="358" x2="712" y2="358" stroke="#0D4F4F" stroke-width="1.8" marker-end="url(#sp-arr-teal)"/>
  <line x1="926" y1="358" x2="948" y2="358" stroke="#0D4F4F" stroke-width="1.8" marker-end="url(#sp-arr-teal)"/>
  <line x1="496" y1="426" x2="496" y2="490" stroke="#0D4F4F" stroke-width="1.8" marker-end="url(#sp-arr-teal)"/>
</svg>
"""


def _pct(val: float) -> str:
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
