"""Classify clinical case templates by configured tool capability."""

from __future__ import annotations

from typing import Iterable, Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.case_template_file import ClinicalCaseTemplate
from app.services.case_loader import load_case_templates

CapabilityTier = Literal["full_clinical_tools", "interview_only"]


class CaseCapability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    tier: CapabilityTier
    has_vital_signs: bool
    has_physical_exam: bool
    has_investigations: bool
    can_enter_examination: bool
    can_enter_differential: bool
    can_complete_assessment: bool
    label: str


def classify_case_capability(case: ClinicalCaseTemplate) -> CaseCapability:
    has_vital_signs = case.vital_signs is not None
    has_physical_exam = bool(case.physical_examination)
    has_investigations = bool(case.investigations)
    can_enter_examination = has_vital_signs or has_physical_exam
    can_enter_differential = can_enter_examination and has_investigations
    tier: CapabilityTier = (
        "full_clinical_tools" if can_enter_differential else "interview_only"
    )
    label = (
        "Full clinical tools"
        if tier == "full_clinical_tools"
        else "Interview-only"
    )
    return CaseCapability(
        case_id=case.case_id,
        tier=tier,
        has_vital_signs=has_vital_signs,
        has_physical_exam=has_physical_exam,
        has_investigations=has_investigations,
        can_enter_examination=can_enter_examination,
        can_enter_differential=can_enter_differential,
        can_complete_assessment=True,
        label=label,
    )


def summarize_template_capabilities(
    cases: Iterable[ClinicalCaseTemplate] | None = None,
) -> dict[str, object]:
    loaded = list(cases) if cases is not None else list(load_case_templates())
    classified = [classify_case_capability(case) for case in loaded]
    return {
        "total_templates": len(classified),
        "can_enter_examination": sum(item.can_enter_examination for item in classified),
        "can_enter_differential": sum(item.can_enter_differential for item in classified),
        "can_complete_assessment": sum(item.can_complete_assessment for item in classified),
        "full_clinical_tools_cases": sorted(
            item.case_id for item in classified if item.tier == "full_clinical_tools"
        ),
        "interview_only_cases": sorted(
            item.case_id for item in classified if item.tier == "interview_only"
        ),
    }
