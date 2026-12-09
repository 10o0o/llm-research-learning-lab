"""Strict Pydantic v2 schemas for the Personal LLM Learning OS."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

TutorStyle = Literal["balanced", "socratic", "accelerated"]
ModuleStatus = Literal["locked", "active", "completed", "skipped"]
ConceptCategory = Literal["concepts", "patterns", "pitfalls"]
MasteryLevel = Literal["unseen", "exposed", "implemented", "explained", "solid"]

KEBAB_CASE_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class StrictModel(BaseModel):
    """Base model enforcing strict field boundaries and immutability."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class LearnerProfile(StrictModel):
    """Schema for root profile.yaml."""

    north_star: str = Field(min_length=1)
    background: str = Field(min_length=1)
    hardware: str = Field(min_length=1)
    weekly_hours: int | float = Field(gt=0)
    tutor_style: TutorStyle
    public_repo: bool
    preferences: list[str] = Field(default_factory=list)

    @field_validator("weekly_hours", mode="before")
    @classmethod
    def _reject_bool_hours(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("weekly_hours must be a positive number, not a boolean")
        return value


class LearningState(StrictModel):
    """Schema for overwrite-only state.yaml."""

    updated_at: date
    active_phase: str = Field(min_length=1)
    active_module: str = Field(min_length=1)
    active_lab: str
    next_action: str = Field(min_length=1)
    blocked_on: list[str] = Field(default_factory=list)
    recent_focus: list[str] = Field(default_factory=list, max_length=5)
    pending_reviews: list[str] = Field(default_factory=list)


class CurriculumModule(StrictModel):
    """Schema for an individual module within a curriculum phase."""

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: ModuleStatus
    primary_source: str = Field(min_length=1)
    lab_dir: str = Field(min_length=1)
    target_concepts: list[str] = Field(default_factory=list)
    definition_of_done: str = Field(min_length=1)


class CurriculumPhase(StrictModel):
    """Schema for a phase within curriculum/plan.yaml."""

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    goal: str = ""
    modules: list[CurriculumModule] = Field(min_length=1)


class CurriculumPlan(StrictModel):
    """Schema for curriculum/plan.yaml with unique phase and module IDs."""

    track_name: str = Field(min_length=1)
    phases: list[CurriculumPhase] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_unique_ids(self) -> CurriculumPlan:
        seen_phases: set[str] = set()
        seen_modules: set[str] = set()
        for phase in self.phases:
            if phase.id in seen_phases:
                raise ValueError(f"Duplicate phase id: {phase.id}")
            seen_phases.add(phase.id)
            for module in phase.modules:
                if module.id in seen_modules:
                    raise ValueError(f"Duplicate module id: {module.id}")
                seen_modules.add(module.id)
        return self


class ConceptFrontmatter(StrictModel):
    """Schema for YAML frontmatter in wiki/{concepts,patterns,pitfalls}/*.md."""

    id: str = Field(pattern=KEBAB_CASE_PATTERN)
    title: str = Field(min_length=1)
    category: ConceptCategory
    summary: str = Field(min_length=1, max_length=160)
    prerequisites: list[str] = Field(default_factory=list)
    mastery: MasteryLevel
    confidence: StrictInt = Field(ge=1, le=5)
    last_reviewed: date | None = None
    next_review: date | None = None
    misconceptions: list[str] = Field(default_factory=list)
    lab_refs: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
