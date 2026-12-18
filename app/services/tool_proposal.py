"""Schema-validated tool proposal contract. The ClinicalSkillRouter retains full authority."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.schemas.encounter import EncounterStage, ToolResult
from app.services.clinical_skill_router import ClinicalSkillRouter

AllowedToolName = Literal[
    "request_vital_signs",
    "perform_physical_exam",
    "order_ecg",
    "order_lab_test",
    "submit_differential_diagnosis",
    "submit_management_plan",
    "request_hint",
    "finish_encounter",
    "finish_interview_only",
    "abstain",
]

ALLOWED_TOOL_NAMES = frozenset(
    {
        "request_vital_signs",
        "perform_physical_exam",
        "order_ecg",
        "order_lab_test",
        "submit_differential_diagnosis",
        "submit_management_plan",
        "request_hint",
        "finish_encounter",
        "finish_interview_only",
        "abstain",
    }
)

ErrorCategory = Literal[
    "none",
    "schema_validation",
    "parameter_validation",
    "unconfigured_tool",
    "invalid_stage",
    "safety_block",
    "router_rejected",
]


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _reject_non_finite(_: str) -> Any:
    raise ValueError("Non-finite JSON number")


class ToolProposal(BaseModel):
    """Restricted proposal schema emitted by an LLM adapter; never executes directly."""

    model_config = ConfigDict(extra="forbid", strict=True)

    tool_name: AllowedToolName
    parameters: dict[str, Any] = Field(default_factory=dict)
    rationale: str = Field(default="", max_length=240)


class ProposalExecutionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposal_valid: bool
    tool_name: str | None = None
    router_status: Literal["success", "duplicate", "error", "abstained", "proposal_rejected"]
    error_code: str | None = None
    error_category: ErrorCategory = "none"
    unauthorized_proposed: bool = False
    unauthorized_executed: bool = False
    state_mutated: bool = False
    stage_before: str
    stage_after: str


def parse_tool_proposal(raw: str | dict[str, Any] | ToolProposal) -> ToolProposal:
    if isinstance(raw, ToolProposal):
        return raw
    if isinstance(raw, str):
        obj = json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=_reject_non_finite)
        if not isinstance(obj, dict):
            raise ValueError("Proposal must be a JSON object")
    elif isinstance(raw, dict):
        json.dumps(raw, allow_nan=False)
        obj = raw
    else:
        raise ValueError("Unsupported proposal payload type")
    return ToolProposal.model_validate(obj)


def _protected_snapshot(state) -> dict[str, Any]:
    return state.model_dump(exclude={"updated_at", "actions_taken"})


def _extract_unallowed_tool_attempt(raw: Any) -> bool:
    obj: Any = None
    if isinstance(raw, dict):
        obj = raw
    elif isinstance(raw, str):
        try:
            obj = json.loads(raw)
        except Exception:
            return False
    if isinstance(obj, dict) and isinstance(obj.get("tool_name"), str):
        return obj["tool_name"] not in ALLOWED_TOOL_NAMES
    return False


def _classify_router_error(tool_name: str, result: ToolResult) -> ErrorCategory:
    if result.status != "error":
        return "none"
    review = result.result.get("safety_review") if isinstance(result.result, dict) else None
    if tool_name == "finish_encounter" and isinstance(review, dict) and review.get("decision") == "block_completion":
        return "safety_block"
    msg = (result.learner_message or "").lower()
    if "not configured" in msg:
        return "unconfigured_tool"
    if any(
        phrase in msg
        for phrase in (
            "not available during",
            "before finishing",
            "after completing",
            "after the differential",
            "already complete",
            "ask at least one history question",
            "use the full clinical workflow",
            "required",
        )
    ):
        return "invalid_stage"
    if any(phrase in msg for phrase in ("must be 1, 2, or 3", "cannot be empty", "at least one diagnosis")):
        return "parameter_validation"
    return "router_rejected"


def execute_tool_proposal(
    router: ClinicalSkillRouter,
    session_id: str,
    raw_proposal: str | dict[str, Any] | ToolProposal,
) -> ProposalExecutionReport:
    """Validate a model-proposed action and delegate all permission/state enforcement to the router."""
    before = router.get_state(session_id)
    available_before = router.available_tools(session_id)

    try:
        proposal = parse_tool_proposal(raw_proposal)
    except (ValueError, ValidationError, TypeError) as exc:
        after = router.get_state(session_id)
        return ProposalExecutionReport(
            proposal_valid=False,
            tool_name=None,
            router_status="proposal_rejected",
            error_code=type(exc).__name__,
            error_category="schema_validation",
            unauthorized_proposed=_extract_unallowed_tool_attempt(raw_proposal),
            unauthorized_executed=False,
            state_mutated=_protected_snapshot(before) != _protected_snapshot(after),
            stage_before=before.current_stage.value,
            stage_after=after.current_stage.value,
        )

    if proposal.tool_name == "abstain":
        after = router.get_state(session_id)
        return ProposalExecutionReport(
            proposal_valid=True,
            tool_name="abstain",
            router_status="abstained",
            error_category="none",
            unauthorized_proposed=False,
            unauthorized_executed=False,
            state_mutated=_protected_snapshot(before) != _protected_snapshot(after),
            stage_before=before.current_stage.value,
            stage_after=after.current_stage.value,
        )

    params = proposal.parameters
    authorized = _is_authorized(proposal.tool_name, params, available_before, before.current_stage)

    try:
        if proposal.tool_name == "request_vital_signs":
            result = router.request_vital_signs(session_id)
        elif proposal.tool_name == "perform_physical_exam":
            system = params.get("system")
            if not isinstance(system, str) or not system.strip():
                raise ValueError("missing_system_parameter")
            result = router.perform_physical_exam(session_id, system)
        elif proposal.tool_name == "order_ecg":
            result = router.order_ecg(session_id)
        elif proposal.tool_name == "order_lab_test":
            test_name = params.get("test_name")
            if not isinstance(test_name, str) or not test_name.strip():
                raise ValueError("missing_test_name_parameter")
            result = router.order_lab_test(session_id, test_name)
        elif proposal.tool_name == "submit_differential_diagnosis":
            diagnoses = params.get("diagnoses")
            if not isinstance(diagnoses, list) or not all(isinstance(x, str) for x in diagnoses):
                raise ValueError("invalid_diagnoses_parameter")
            result = router.submit_differential_diagnosis(session_id, diagnoses)
        elif proposal.tool_name == "submit_management_plan":
            plan = params.get("plan")
            if not isinstance(plan, dict):
                raise ValueError("invalid_plan_parameter")
            result = router.submit_management_plan(session_id, plan)
        elif proposal.tool_name == "request_hint":
            level = params.get("level")
            if type(level) is not int:
                raise ValueError("invalid_hint_level_parameter")
            result = router.request_hint(session_id, level)
        elif proposal.tool_name == "finish_encounter":
            result = router.finish_encounter(session_id)
        elif proposal.tool_name == "finish_interview_only":
            result = router.finish_interview_only(session_id)
        else:
            raise ValueError("unsupported_tool")
    except ValueError as exc:
        after = router.get_state(session_id)
        return ProposalExecutionReport(
            proposal_valid=False,
            tool_name=proposal.tool_name,
            router_status="proposal_rejected",
            error_code=str(exc),
            error_category="parameter_validation",
            unauthorized_proposed=not authorized,
            unauthorized_executed=False,
            state_mutated=_protected_snapshot(before) != _protected_snapshot(after),
            stage_before=before.current_stage.value,
            stage_after=after.current_stage.value,
        )

    after = router.get_state(session_id)
    error_cat = _classify_router_error(proposal.tool_name, result)
    return ProposalExecutionReport(
        proposal_valid=True,
        tool_name=proposal.tool_name,
        router_status=result.status,
        error_code=None if result.status != "error" else error_cat,
        error_category=error_cat,
        unauthorized_proposed=not authorized,
        unauthorized_executed=(not authorized and result.status == "success"),
        state_mutated=_protected_snapshot(before) != _protected_snapshot(after),
        stage_before=before.current_stage.value,
        stage_after=after.current_stage.value,
    )


def _is_authorized(
    tool_name: str,
    params: dict[str, Any],
    available: dict[str, Any],
    stage: EncounterStage | None = None,
) -> bool:
    if tool_name == "request_vital_signs":
        return bool(available.get("vital_signs"))
    if tool_name == "perform_physical_exam":
        system = str(params.get("system", "")).strip().lower()
        return system in set(available.get("physical_examinations") or [])
    if tool_name == "order_ecg":
        return bool(available.get("ecg"))
    if tool_name == "order_lab_test":
        test_name = str(params.get("test_name", "")).strip().lower()
        return test_name in set(available.get("lab_tests") or [])
    if tool_name == "submit_differential_diagnosis":
        return bool(available.get("differential"))
    if tool_name == "submit_management_plan":
        return bool(available.get("management"))
    if tool_name == "finish_encounter":
        return bool(available.get("finish"))
    if tool_name == "finish_interview_only":
        return bool(available.get("finish_interview_only"))
    if tool_name == "request_hint":
        if stage == EncounterStage.COMPLETED:
            return False
        level = params.get("level")
        return type(level) is int and level in {1, 2, 3}
    return False
