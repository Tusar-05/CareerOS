"""Deterministic interview readiness service per ML_INTERFACE.md §4."""

from __future__ import annotations

from careerlm.schemas import SkillStatus

from ..schemas.api import (
    CareerTwin,
    InterviewReadinessSummary,
    JobRole,
)
from .matching_engine import score_role

_VERIFIED = {SkillStatus.ASSESSED, SkillStatus.DEMONSTRATED, SkillStatus.CERTIFIED}


def evaluate_interview_readiness(twin: CareerTwin, role: JobRole) -> InterviewReadinessSummary:
    match = score_role(twin, role, include_llm_explanation=False)
    skill_map = {s.canonical_skill.lower(): s for s in twin.skills}

    req_count = max(len(role.required_skills), 1)
    verified_req = [
        sk for sk in role.required_skills
        if (sk.lower() in skill_map and skill_map[sk.lower()].evidence_status in _VERIFIED)
    ]
    verified_required_share = len(verified_req) / req_count

    if twin.assessment_history:
        passed = sum(1 for a in twin.assessment_history if a.passed)
        assessment_pass_rate = passed / len(twin.assessment_history)
    else:
        # Proxy conservatively from verified practical evidence when no formal assessment has run yet
        assessment_pass_rate = min(1.0, len(verified_req) / req_count * 0.7)

    readiness_score = round(
        100.0 * (0.5 * verified_required_share + 0.3 * (match.evidence_coverage / 100.0) + 0.2 * assessment_pass_rate),
        2,
    )

    if readiness_score < 40.0:
        tier = "Not ready"
    elif readiness_score < 60.0:
        tier = "Developing"
    elif readiness_score < 80.0:
        tier = "Interview-ready"
    else:
        tier = "Strong"

    topics: list[str] = []
    for sk in verified_req[:4]:
        topics.append(f"Deep-dive on past projects demonstrating {sk} (architecture, trade-offs, debugging).")
    for sk in match.unverified_or_self_reported[:3]:
        topics.append(f"Verification probe on {sk} (listed without project proof — expect live coding/conceptual check).")
    for sk in match.confirmed_gaps[:3]:
        topics.append(f"Gap mitigation discussion for {sk} (study plan and foundational concepts).")

    actions: list[str] = []
    if match.unverified_or_self_reported:
        actions.append(f"Complete Skill Assessments for unverified claims: {', '.join(match.unverified_or_self_reported)}.")
    if match.confirmed_gaps:
        actions.append(f"Follow the Learning Roadmap to address confirmed gaps: {', '.join(match.confirmed_gaps)}.")
    if match.unknown_skills:
        actions.append(f"Clarify UNKNOWN requirements ({', '.join(match.unknown_skills[:5])}) via profile update or assessment.")
    if not twin.projects:
        actions.append("Add at least 1–2 concrete projects with measurable outcomes to substantiate technical claims.")
    if not actions:
        actions.append("Run mock technical interviews covering system design and core role fundamentals.")

    return InterviewReadinessSummary(
        student_id=twin.student_id,
        role_id=role.role_id,
        role_title=role.role_title,
        readiness_score=readiness_score,
        readiness_tier=tier,  # type: ignore[arg-type]
        verified_strengths=match.matched_required + match.matched_preferred,
        verification_needed=match.unverified_or_self_reported,
        confirmed_gaps=match.confirmed_gaps,
        unknown_areas=match.unknown_skills,
        likely_interview_topics=topics,
        preparation_actions=actions,
        limitations=match.limitations,
    )
