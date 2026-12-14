"""Pydantic v2 API request and response schemas for CareerOS (/api/v1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from careerlm.schemas import (
    EvidenceSource,
    ExtractedSkill,
    GroundedExplanation,
    SkillStatus,
    VerificationStatus,
)


class DatasetCounts(BaseModel):
    students: int
    roles: int
    resources: int


class HealthResponse(BaseModel):
    status: str = "ok"
    app_version: str
    contract_version: str = "0.1"
    db_connected: bool
    llm_provider: str
    llm_model: str
    finetuned_active: bool
    datasets: DatasetCounts


class StudentSummary(BaseModel):
    student_id: str
    education: str = ""
    academic_year: str = ""
    degree: str = ""
    career_interests: list[str] = Field(default_factory=list)
    skill_count: int = 0
    project_count: int = 0


class StudentProfileCreate(BaseModel):
    student_id: str | None = None
    education: str = ""
    academic_year: str = ""
    degree: str = ""
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    career_interests: list[str] = Field(default_factory=list)
    learning_preferences: list[str] = Field(default_factory=list)
    raw_text: str = ""


class StudentProfile(BaseModel):
    student_id: str
    education: str = ""
    academic_year: str = ""
    degree: str = ""
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    career_interests: list[str] = Field(default_factory=list)
    learning_preferences: list[str] = Field(default_factory=list)
    raw_text: str = ""


class JobRole(BaseModel):
    role_id: str
    role_title: str
    role_description: str
    required_skills: list[str]
    preferred_skills: list[str]
    skill_importance: dict[str, float]
    experience_expectations: str
    career_category: str


class LearningResource(BaseModel):
    resource_id: str
    resource_title: str
    skill: str
    difficulty_level: str
    prerequisites: list[str]
    resource_type: str
    estimated_hours: float
    resource_url: str
    learning_outcome: str


class ProfileParseRequest(BaseModel):
    student_id: str | None = None
    raw_text: str | None = None
    profile: StudentProfileCreate | None = None


class ProfileParseResponse(BaseModel):
    extracted_skills: list[ExtractedSkill]
    normalization_notes: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    provider_used: str


class AssessmentHistoryItem(BaseModel):
    assessment_id: str
    skill: str
    score: float
    passed: bool
    resulting_status: SkillStatus
    feedback: str


class CareerTwin(BaseModel):
    student_id: str
    education: str = ""
    academic_year: str = ""
    degree: str = ""
    career_interests: list[str] = Field(default_factory=list)
    learning_preferences: list[str] = Field(default_factory=list)
    skills: list[ExtractedSkill] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    assessment_history: list[AssessmentHistoryItem] = Field(default_factory=list)
    updated_at: str = ""


class ProfileAnalyzeRequest(BaseModel):
    student_id: str | None = None
    raw_text: str | None = None
    profile: StudentProfileCreate | None = None
    persist_twin: bool = True


class ProfileAnalyzeResponse(BaseModel):
    student_id: str
    career_twin: CareerTwin
    analysis_summary: str
    ambiguities: list[str] = Field(default_factory=list)
    provider_used: str


class SkillScoreDetail(BaseModel):
    skill: str
    group: Literal["required", "preferred"]
    weight: float
    share: float
    status: SkillStatus
    multiplier: float
    contribution: float


class ScoreBreakdown(BaseModel):
    total_weight: float
    known_weight: float
    earned_weight: float
    per_skill: list[SkillScoreDetail]


class RoleMatchResult(BaseModel):
    role_id: str
    role_title: str
    career_category: str
    compatibility_score: float
    evidence_coverage: float
    confidence_score: float
    overall_rank_score: float
    insufficient_evidence_warning: bool = False
    matched_required: list[str] = Field(default_factory=list)
    matched_preferred: list[str] = Field(default_factory=list)
    unverified_or_self_reported: list[str] = Field(default_factory=list)
    unknown_skills: list[str] = Field(default_factory=list)
    confirmed_gaps: list[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    explanation: GroundedExplanation
    limitations: list[str] = Field(default_factory=list)


class CareerMatchesRequest(BaseModel):
    student_id: str
    top_k: int = Field(default=10, ge=1, le=50)
    category: str | None = None


class CareerMatchesResponse(BaseModel):
    student_id: str
    matches: list[RoleMatchResult]
    disclaimer: str = (
        "Compatibility is an evidence-based fit indicator, not a hiring probability or employability guarantee."
    )


class CareerGapsRequest(BaseModel):
    student_id: str
    role_id: str


class RequirementGapItem(BaseModel):
    skill: str
    group: Literal["required", "preferred"]
    importance_weight: float
    status: SkillStatus
    verification_status: VerificationStatus
    evidence_description: str
    action_needed: str


class GapSummary(BaseModel):
    verified_count: int
    unverified_count: int
    unknown_count: int
    confirmed_gap_count: int
    compatibility_score: float
    evidence_coverage: float


class CareerGapsResponse(BaseModel):
    student_id: str
    role_id: str
    role_title: str
    requirements: list[RequirementGapItem]
    summary: GapSummary
    explanation: str


class CareerRoadmapRequest(BaseModel):
    student_id: str
    role_id: str
    weekly_hours: float = Field(default=10.0, gt=0.0, le=80.0)


class RoadmapStep(BaseModel):
    step_order: int
    skill: str
    priority_reason: str
    target_status_before: SkillStatus
    resource: LearningResource
    prerequisites_satisfied: bool
    missing_prerequisites: list[str] = Field(default_factory=list)


class CareerRoadmapResponse(BaseModel):
    student_id: str
    role_id: str
    role_title: str
    total_estimated_hours: float
    estimated_weeks: int
    weekly_hours: float
    steps: list[RoadmapStep]
    coverage_limitations: list[str] = Field(default_factory=list)
    explanation: str


class HypotheticalSkillInput(BaseModel):
    skill: str
    simulated_status: SkillStatus = SkillStatus.DEMONSTRATED


class WhatIfSimulateRequest(BaseModel):
    student_id: str
    role_id: str | None = None
    hypothetical_skills: list[HypotheticalSkillInput] = Field(default_factory=list)


class RoleDelta(BaseModel):
    role_id: str
    role_title: str
    before_compatibility: float
    after_compatibility: float
    delta: float
    before_coverage: float
    after_coverage: float


class WhatIfSimulateResponse(BaseModel):
    student_id: str
    is_hypothetical: bool = True
    persisted_to_twin: bool = False
    hypothetical_skills_applied: list[ExtractedSkill] = Field(default_factory=list)
    baseline_matches: list[RoleMatchResult]
    simulated_matches: list[RoleMatchResult]
    deltas: list[RoleDelta]


class GraphNode(BaseModel):
    id: str
    label: str
    type: Literal["student", "project", "certificate", "skill", "experience", "role"]
    status: SkillStatus | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str
    weight: float = 1.0


class SkillEvidenceGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class InterviewReadinessRequest(BaseModel):
    student_id: str
    role_id: str


class InterviewReadinessSummary(BaseModel):
    student_id: str
    role_id: str
    role_title: str
    readiness_score: float
    readiness_tier: Literal["Not ready", "Developing", "Interview-ready", "Strong"]
    verified_strengths: list[str] = Field(default_factory=list)
    verification_needed: list[str] = Field(default_factory=list)
    confirmed_gaps: list[str] = Field(default_factory=list)
    unknown_areas: list[str] = Field(default_factory=list)
    likely_interview_topics: list[str] = Field(default_factory=list)
    preparation_actions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CareerTwinDetailResponse(BaseModel):
    career_twin: CareerTwin
    evidence_graph: SkillEvidenceGraph
    interview_readiness: InterviewReadinessSummary | None = None


class AssessmentGenerateRequest(BaseModel):
    student_id: str
    skills: list[str] = Field(default_factory=list)
    role_id: str | None = None


class AssessmentQuestion(BaseModel):
    question_id: str
    skill: str
    question_type: Literal["multiple_choice", "short_answer", "practical_task"]
    prompt: str
    options: list[str] = Field(default_factory=list)
    difficulty: str = "Intermediate"


class AssessmentGenerateResponse(BaseModel):
    assessment_id: str
    student_id: str
    questions: list[AssessmentQuestion]


class AssessmentResponseItem(BaseModel):
    question_id: str
    skill: str
    answer: str


class AssessmentEvaluateRequest(BaseModel):
    assessment_id: str
    student_id: str
    responses: list[AssessmentResponseItem]
    persist: bool = True


class SkillAssessmentResult(BaseModel):
    question_id: str
    skill: str
    score: float
    passed: bool
    resulting_status: SkillStatus
    feedback: str


class AssessmentEvaluateResponse(BaseModel):
    assessment_id: str
    student_id: str
    results: list[SkillAssessmentResult]
    updated_twin: CareerTwin


class ResumeUploadResponse(BaseModel):
    filename: str
    extracted_char_count: int
    extracted_text_preview: str
    student_id: str
    career_twin: CareerTwin
    analysis_summary: str
    ambiguities: list[str] = Field(default_factory=list)
    provider_used: str


class AssistantChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class AssistantChatRequest(BaseModel):
    student_id: str
    message: str = Field(..., min_length=1, max_length=2000)
    role_id: str | None = None
    history: list[AssistantChatMessage] = Field(default_factory=list)
    apply_profile_update: bool = False


class AssistantChatResponse(BaseModel):
    student_id: str
    reply: str
    provider_used: str
    model_name: str
    suggested_tab: str | None = None
    suggested_role_id: str | None = None
    suggested_followups: list[str] = Field(default_factory=list)
    detected_skills: list[ExtractedSkill] = Field(default_factory=list)
    updated_twin: CareerTwin | None = None
    citations: list[str] = Field(default_factory=list)

