import json

import streamlit as st

from app.services.trace_view import project_trace
from app.streamlit_services import get_action_trace_logic, get_encounter_state_logic


def render_trace(session_id: str) -> None:
    stage = get_encounter_state_logic(session_id)["current_stage"]
    steps = project_trace(get_action_trace_logic(session_id), stage)
    if not steps:
        return
    with st.expander(f"Action trace · {len(steps)} events", expanded=True):
        st.caption(
            "Select a step to inspect the transition. Times are simulated case minutes."
        )
        which = st.selectbox(
            "Inspect event",
            list(reversed(range(len(steps)))),
            format_func=lambda i: (
                f"{i + 1:02}   {steps[i]['tool']}   /   {steps[i]['status']}"
            ),
            key=f"inspect_{session_id}_{len(steps)}",
        )
        step = steps[which]
        st.code(f"{step['before']}  →  {step['after']}    +{step['minutes']} min")
        if step["rules"]:
            st.warning("Rules triggered · " + ", ".join(step["rules"]))
        if step["evidence"]:
            st.info("Evidence added · " + ", ".join(step["evidence"]))
        st.dataframe(
            [
                {
                    "#": s["index"],
                    "Action": s["tool"],
                    "Status": s["status"],
                    "Next stage": s["after"],
                    "Minutes": s["minutes"],
                }
                for s in steps
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download trace without dialogue",
            json.dumps({"version": 1, "steps": steps}, indent=2),
            file_name="simupatient-trace.json",
            mime="application/json",
        )
