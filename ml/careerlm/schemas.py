"""Pydantic v2 schemas for CareerLM matching coordination/decisions/ML_INTERFACE.md."""

from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field, field_validator


class SkillStatus(str, Enum):
    DEMONSTRATED = "DEMONSTRATED"
    ASSESSED = "ASSESSED"
    CERTIFIED = "CERTIFIED"
    SELF_REPORTED = "SELF_REPORTED"
    UNVERIFIED = "UNVERIFIED"
    UNKNOWN = "UNKNOWN"
    CONFIRMED_GAP = "CONFIRMED_GAP"


class EvidenceSource(str, Enum):
    project = "project"
    course = "course"
    certificate = "certificate"
    assessment = "assessment"
    experience = "experience"
    self_report = "self_report"
    inferred_missing = "inferred_missing"


class VerificationStatus(str, Enum):
    verified = "verified"
    unverified = "unverified"
    unknown = "unknown"
    confirmed_gap = "confirmed_gap"


def status_to_verification(status: SkillStatus) -> VerificationStatus:
    """Derive verification_status strictly from SkillStatus."""
    if status in (SkillStatus.ASSESSED, SkillStatus.DEMONSTRATED, SkillStatus.CERTIFIED):
        return VerificationStatus.verified
    if status in (SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED):
        return VerificationStatus.unverified
    if status == SkillStatus.UNKNOWN:
        return VerificationStatus.unknown
    return VerificationStatus.confirmed_gap


class NormalizedSkill(BaseModel):
    raw: str
    canonical_skill: str | None = None
    matched: bool
    extraction_confidence: float = Field(ge=0.0, le=1.0)
    notes: list[str] = Field(default_factory=list)


class ProjectSkillEvidence(BaseModel):
    canonical_skill: str
    evidence_description: str
    evidence_status: SkillStatus
    proficiency_level: str | None = None
    extraction_confidence: float = Field(ge=0.0, le=1.0)


class ExtractedSkill(BaseModel):
    canonical_skill: str
    raw_mentions: list[str] = Field(default_factory=list)
    evidence_status: SkillStatus
    evidence_source: EvidenceSource
    evidence_description: str
    proficiency_level: str | None = None
    extraction_confidence: float = Field(ge=0.0, le=1.0)
    verification_status: VerificationStatus
    is_hypothetical: bool = False

    @field_validator("verification_status", mode="before")
    @classmethod
    def _ensure_verification(cls, v, info):
        if v is not None:
            return v
        status = info.data.get("evidence_status")
        if isinstance(status, SkillStatus):
            return status_to_verification(status)
        return VerificationStatus.unverified


class ProfileParseOutput(BaseModel):
    extracted_skills: list[ExtractedSkill] = Field(default_factory=list)
    normalization_notes: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    provider_used: str = "rule_fallback"


class GroundedExplanation(BaseModel):
    summary: str
    evidence_points: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    provider_used: str = "rule_fallback"
