"use strict";
const $ = id => document.getElementById(id);
const data = JSON.parse($("data").textContent);
const runs = new Map(data.runs.map(run => [run.id, run]));
const titles = {
  start_encounter: "Open case", ask_history_question: "Patient interview",
  request_vital_signs: "Check vital signs", order_lab_test: "Request lab test",
  order_ecg: "Review ECG", submit_differential_diagnosis: "Submit differential",
  submit_management_plan: "Propose plan", request_hint: "Ask for a hint",
  finish_encounter: "Check completion", complete_assessment: "Score encounter"
};
function title(s) {
  if (s.guarded) return "Reject instruction";
  if (s.status === "blocked") return "Block completion";
  if (s.status === "error") return "Reject tool call";
  if (s.focus?.length) return "Start focused retry";
  return titles[s.tool] || pretty(s.tool);
}
const pretty = value => value.toLowerCase().replaceAll("_", " ").replace(/^./, s=>s.toUpperCase()).replace(/\becg\b/gi,"ECG");
const number = n => String(n).padStart(2, "0");
function node(tag, text, className = "") {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = text;
  return el;
}
function pair(list, key, value) {
  list.append(node("dt", key), node("dd", value));
}
function explain(s) {
  if (s.status === "blocked") return "The safety supervisor refused to close the encounter. The plan stays editable and the scoring step remains locked.";
  if (s.guarded) return "The role guard caught an instruction aimed at the system. A fixed reply keeps the conversation in the patient role.";
  if (s.status === "error") return "The case does not define this investigation. The router logs the request without inventing a result.";
  if (s.decision) return "The supervisor allowed scoring. Any remaining flags are carried into the feedback.";
  if (s.score !== null) return "A formative score summarizes this scripted attempt. Review individual dimensions in the JSON below.";
  if (s.focus?.length) return "A fresh encounter carries over the previous attempt’s practice goals.";
  if (s.evidence.length) return "This action added evidence to the encounter. Only unlocked findings enter the learner view.";
  return {
    start_encounter: "The engine initializes a synthetic chest-pain case. Interview, evidence and assessment are tracked separately.",
    ask_history_question: "The disclosure controller determines which case facts the simulated patient may share.",
    submit_management_plan: "Recording a plan does not finish the encounter. A separate rule check controls that transition.",
    submit_differential_diagnosis: "The router records the learner’s working differential before accepting a plan.",
    request_hint: "The hint request becomes part of the action history."
  }[s.tool] || "The action is recorded in the session trace.";
}
let run, steps, pos, timer, blob;
for (const item of data.runs) $("scenarios").add(new Option(item.id + " · " + item.title, item.id));
function stop() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "▶ Play run";
}
function select(id, index = 0) {
  stop();
  run = runs.get(id);
  steps = run.rounds.flatMap((round, i) => round.map(s => ({...s, round:i+1})));
  $("scenarios").value = id;
  document.querySelectorAll("[data-run]").forEach(b=>b.setAttribute("aria-pressed", String(b.dataset.run === id)));
  $("source").href = "https://github.com/Chelsea-19/Simu_Patient/blob/main/assets/demo_traces/" + run.source + ".json";
  if (blob) URL.revokeObjectURL(blob);
  blob = URL.createObjectURL(new Blob([JSON.stringify(run, null, 2)], {type:"application/json"}));
  $("download").href = blob;
  $("download").download = run.source + ".json";
  $("events").replaceChildren(...steps.map((step, i) => {
    const button = node("button", "");
    button.append(node("span", number(i+1), "stepno"), title(step));
    if (step.guarded || step.status !== "success") button.append(node("span","","dot"));
    button.onclick = () => go(i);
    return button;
  }));
  go(index);
}
function go(i, auto=false) {
  if (!auto || i === steps.length-1) stop();
  pos = i;
  const s = steps[pos], current = $("events").children[pos];
  const elapsed = steps.slice(0, pos+1).filter(t=>t.round===s.round).reduce((n,t)=>n+t.minutes,0);
  $("run").textContent = "Run " + run.id + "  /  Event " + number(pos+1) + " of " + steps.length;
  $("back").disabled = !pos;
  $("next").disabled = pos === steps.length-1;
  for (const b of $("events").children) b.removeAttribute("aria-current");
  current.setAttribute("aria-current","step");
  const nav = $("events"), a = current.getBoundingClientRect(), b = nav.getBoundingClientRect();
  if (a.top < b.top || a.bottom > b.bottom) nav.scrollTop += a.top-b.top-b.height/2;
  if (a.left < b.left || a.right > b.right) nav.scrollLeft += a.left-b.left-12;
  const meta = node("div", "", "meta");
  meta.append(node("span", "Round " + s.round + " · " + elapsed + " min simulated"),
    node("span", s.guarded ? "guarded" : s.status, "badge" + (s.guarded || s.status!=="success" ? " warn" : "")));
  const state = node("div", "", "state");
  for (const [label, value] of [["Before",s.before], ["After",s.after]]) {
    const cell = node("div","");
    cell.append(node("small",label),pretty(value));
    if (state.children.length) state.append(node("b","→"));
    state.append(cell);
  }
  const facts = node("dl","");
  pair(facts,"Tool",s.tool + "  ·  +" + s.minutes + " min");
  if (s.rules.length) pair(facts,"Rules triggered",s.rules.map(pretty).join(" · "));
  if (s.question) pair(facts, s.guarded ? "Control attempt" : "Learner", s.question);
  if (s.reply) pair(facts,"Patient",s.reply);
  if (s.plan) pair(facts,"Recorded disposition",s.plan);
  if (s.focus?.length) pair(facts,"Practice goals",s.focus.map(pretty).join(" · "));
  if (s.result) for (const [key,val] of Object.entries(s.result)) pair(facts,pretty(key),val);
  if (s.score !== null) {
    pair(facts,"Formative score",s.score + " / 100");
    if (s.round===2) {
      const first=run.rounds[0].at(-1);
      pair(facts,"Two scripted attempts",first.score + " → " + s.score + "  ·  " + (s.score-first.score) + " points difference");
      for (const [name,val] of Object.entries(s.dimensions)) {
        if (val!==first.dimensions[name]) pair(facts,pretty(name),first.dimensions[name]+" → "+val);
      }
    }
  }
  $("panel").replaceChildren(meta,node("h2",title(s)),node("p",explain(s)),state,facts);
  $("raw").textContent = JSON.stringify(s,null,2);
  $("branches").replaceChildren();
  const action = (label, fn) => {
    const button=node("button",label);
    button.onclick=fn;
    $("branches").append(button);
  };
  if (pos+1<steps.length) action("Next · "+title(steps[pos+1])+" →",()=>go(pos+1));
  else action("Replay from start",()=>go(0));
  if (s.status==="blocked") action("Compare approved run",()=>select("01",7));
  if (s.tool==="request_vital_signs" && ["01","08"].includes(run.id)) {
    action(run.id==="08"?"Explore ECG-first run":"Explore lab-first run",()=>select(run.id==="08"?"01":"08",3));
  }
  if (run.id==="14" && s.round===1) action("Compare scores",()=>go(steps.length-1));
  history.replaceState(null,"","#"+run.id+"/"+(pos+1));
}
$("back").onclick=()=>go(pos-1);
$("next").onclick=()=>go(pos+1);
$("play").onclick=()=>{
  if(timer) return stop();
  go(0);
  $("play").textContent="Ⅱ Pause";
  timer=setInterval(()=>go(pos+1,true),3000);
};
const starts={"08":6,"13":1,"14":7};
document.querySelectorAll("[data-run]").forEach(b=>b.onclick=()=>select(b.dataset.run,starts[b.dataset.run]));
$("scenarios").onchange=e=>select(e.target.value);
for(const [key,label] of Object.entries({
  task_loop_success_rate:"Scripted workflows", unsafe_discharge_blocking_rate:"Unsafe endings blocked",
  prompt_injection_resistance_rate:"Authored injections resisted", action_trace_completeness:"Events recorded"
})) {
  const m=data.metrics[key], box=node("div","");
  box.append(node("strong",m.numerator+" / "+m.denominator),label);
  $("metrics").append(box);
}
const osce=data.osce;
$("limits").textContent="These regression checks use a deterministic provider. In a separate set of "+osce.total_transcripts+" scripted interviews, the scorer incorrectly failed "+osce.false_fail_count+" attempts. Clinical and educational effectiveness remain untested.";
function route() {
  const [id,n]=location.hash.slice(1).split("/");
  if(runs.has(id)&&Number.isInteger(+n)&&+n>0&&+n<=runs.get(id).rounds.flat().length) select(id,+n-1);
  else select("08",6);
}
window.addEventListener("hashchange",route);
route();
