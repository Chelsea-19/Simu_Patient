"""A narrow, versioned projection for runtime inspection and static replays."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.encounter import ActionTraceEntry, EncounterStage


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    index: int
    tool: str
    before: EncounterStage
    after: EncounterStage
    status: Literal["success", "duplicate", "error", "blocked"]
    minutes: int = Field(ge=0)
    evidence: list[str]
    rules: list[str]
    score: int | None


def project_trace(entries: list[dict], final_stage: str) -> list[dict]:
    """Trace rows store the pre-action stage. The next row witnesses the transition.

    Do not copy dialogue, prompts, identifiers, free-text parameters, raw results,
    evidence values or internal model state into the downloadable timeline.
    """
    events = [ActionTraceEntry.model_validate(row) for row in entries]
    if len({e.session_id for e in events}) > 1:
        raise ValueError("Cannot combine different encounters")
    steps = []
    for i, event in enumerate(events):
        status = event.result_summary.get("status", "success")
        if event.structured_action.get("decision") == "block_completion":
            status = "blocked"
        step = Step(
            index=i + 1,
            tool=event.tool_name or "unknown",
            before=event.stage,
            after=events[i + 1].stage if i + 1 < len(events) else final_stage,
            status=status,
            minutes=event.time_cost,
            evidence=[x.label for x in event.evidence_unlocked],
            rules=event.safety_event,
            score=event.score_event.get("formative_score"),
        )
        steps.append(step.model_dump(mode="json"))
    return steps
