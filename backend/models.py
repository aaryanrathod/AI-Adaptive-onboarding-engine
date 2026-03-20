"""
backend/models.py - Pydantic request/response models.

Owner: Backend team.
All models match CONTRACTS.md section 3 exactly.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictBaseModel(BaseModel):
    """Base model that rejects unexpected fields to protect the API contract."""

    model_config = ConfigDict(extra="forbid")


class SkillGap(StrictBaseModel):
    """One row in the skill-gap analysis."""

    skill: str
    have: Literal["none", "beginner", "intermediate", "advanced"]
    need: Literal["beginner", "intermediate", "advanced", "expert"]
    gap: Literal["small", "medium", "large"]
    priority: Literal["critical", "high", "medium", "low"]


class PathwayModule(StrictBaseModel):
    """One module in the learning pathway."""

    order: int = Field(ge=1)
    title: str
    duration_hours: float = Field(gt=0)
    level: Literal["beginner", "intermediate", "advanced"]
    addresses: str
    priority: Literal["critical", "high", "medium", "low"]
    reasoning: str


class ResultPayload(StrictBaseModel):
    """Full ML pipeline output - the canonical result schema."""

    candidate_name: str
    target_role: str
    summary: str
    hours_saved: float = Field(ge=0)
    skill_gaps: list[SkillGap]
    pathway: list[PathwayModule]


class UploadResponse(StrictBaseModel):
    """Response from POST /api/upload."""

    job_id: str
    status: Literal["processing"]


class JobStatusResponse(StrictBaseModel):
    """Response from GET /api/status/{job_id}."""

    job_id: str
    status: Literal["processing", "completed", "failed"]
    error: str | None = None


class ResultResponse(StrictBaseModel):
    """Response from GET /api/result/{job_id}."""

    job_id: str
    status: Literal["completed"]
    result: ResultPayload
