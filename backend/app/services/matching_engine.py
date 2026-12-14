"""Deterministic, explainable career matching engine (Option A per ML_INTERFACE.md)."""

from __future__ import annotations

from careerlm.schemas import SkillStatus

from ..schemas.api import (
    CareerTwin,
    JobRole,
    RoleMatchResult,
    ScoreBreakdown,
    SkillScoreDetail,
)
from .careerlm_bridge import get_careerlm

EVIDENCE_MULTIPLIERS: dict[SkillStatus, float] = {
    SkillStatus.ASSESSED: 1.00,
    SkillStatus.DEMONSTRATED: 0.95,
    SkillStatus.CERTIFIED: 0.75,
    SkillStatus.SELF_REPORTED: 0.50,
    SkillStatus.UNVERIFIED: 0.30,
    SkillStatus.CONFIRMED_GAP: 0.00,
    SkillStatus.UNKNOWN: 0.00,
}

_VERIFIED_STATUSES = {
    SkillStatus.ASSESSED,
    SkillStatus.DEMONSTRATED,
    SkillStatus.CERTIFIED,
}


def score_role(twin: CareerTwin, role: JobRole, include_llm_explanation: bool = True) -> RoleMatchResult:
    skill_map = {s.canonical_skill.lower(): s for s in twin.skills}

    req_weights = [(sk, role.skill_importance.get(sk, 1.0)) for sk in role.required_skills]
    pref_weights = [(sk, role.skill_importance.get(sk, 0.5)) for sk in role.preferred_skills]

    w_req = sum(w for _, w in req_weights)
    w_pref = sum(w for _, w in pref_weights)

    if w_req > 0 and w_pref > 0:
        req_share_total, pref_share_total = 0.75, 0.25
    elif w_req > 0:
        req_share_total, pref_share_total = 1.0, 0.0
    else:
        req_share_total, pref_share_total = 0.0, 1.0

    per_skill: list[SkillScoreDetail] = []
    known_weight = 0.0
    earned_weight = 0.0
    total_weight = 0.0

    matched_required: list[str] = []
    matched_preferred: list[str] = []
    unverified_or_self_reported: list[str] = []
    unknown_skills: list[str] = []
    confirmed_gaps: list[str] = []
    matched_confidences: list[float] = []

    def _eval_group(items: list[tuple[str, float]], group_name: str, group_share: float, group_sum: float) -> None:
        nonlocal known_weight, earned_weight, total_weight
        if group_sum <= 0 or group_share <= 0:
            return
        for sk, w in items:
            share = group_share * (w / group_sum)
            total_weight += share
            entry = skill_map.get(sk.lower())
            status = entry.evidence_status if entry is not None else SkillStatus.UNKNOWN
            mult = EVIDENCE_MULTIPLIERS[status]
            contribution = share * mult

            if status == SkillStatus.UNKNOWN:
                unknown_skills.append(sk)
            else:
                known_weight += share
                earned_weight += contribution
                if status == SkillStatus.CONFIRMED_GAP:
                    confirmed_gaps.append(sk)
                else:
                    if entry is not None:
                        matched_confidences.append(entry.extraction_confidence)
                    if status in _VERIFIED_STATUSES:
                        if group_name == "required":
                            matched_required.append(sk)
                        else:
                            matched_preferred.append(sk)
                    else:
                        unverified_or_self_reported.append(sk)

            per_skill.append(
                SkillScoreDetail(
                    skill=sk,
                    group=group_name,  # type: ignore[arg-type]
                    weight=round(w, 4),
                    share=round(share, 4),
                    status=status,
                    multiplier=mult,
                    contribution=round(contribution, 4),
                )
            )

    _eval_group(req_weights, "required", req_share_total, w_req)
    _eval_group(pref_weights, "preferred", pref_share_total, w_pref)

    compatibility = round(100.0 * earned_weight / known_weight, 2) if known_weight > 0 else 0.0
    coverage = round(100.0 * known_weight / total_weight, 2) if total_weight > 0 else 0.0
    mean_conf = (sum(matched_confidences) / len(matched_confidences)) if matched_confidences else 0.0
    confidence = round(coverage * mean_conf, 2)
    rank_score = round(compatibility * (0.4 + 0.6 * (coverage / 100.0)), 2) if known_weight > 0 else 0.0
    insufficient_warning = coverage < 30.0

    limitations: list[str] = []
    if insufficient_warning:
        limitations.append(
            f"Insufficient evidence warning: only {coverage:.1f}% of role requirements have known status; "
            f"{len(unknown_skills)} skill(s) remain UNKNOWN."
        )
    if unknown_skills:
        limitations.append(
            f"Unknown skills ({len(unknown_skills)}) were NOT penalized as confirmed gaps."
        )
    if unverified_or_self_reported:
        limitations.append(
            f"Unverified/self-reported skills ({', '.join(unverified_or_self_reported)}) receive reduced weight until demonstrated or assessed."
        )

    facts = {
        "role_title": role.role_title,
        "compatibility_score": compatibility,
        "evidence_coverage": coverage,
        "confidence_score": confidence,
        "matched_required": matched_required,
        "matched_preferred": matched_preferred,
        "unverified_or_self_reported": unverified_or_self_reported,
        "unknown_skills": unknown_skills,
        "confirmed_gaps": confirmed_gaps,
    }
    if include_llm_explanation:
        explanation = get_careerlm().explain_recommendation(facts)
    else:
        from careerlm.rule_fallback import RuleFallbackEngine

        explanation = RuleFallbackEngine().explain_recommendation(facts)

    return RoleMatchResult(
        role_id=role.role_id,
        role_title=role.role_title,
        career_category=role.career_category,
        compatibility_score=compatibility,
        evidence_coverage=coverage,
        confidence_score=confidence,
        overall_rank_score=rank_score,
        insufficient_evidence_warning=insufficient_warning,
        matched_required=matched_required,
        matched_preferred=matched_preferred,
        unverified_or_self_reported=unverified_or_self_reported,
        unknown_skills=unknown_skills,
        confirmed_gaps=confirmed_gaps,
        score_breakdown=ScoreBreakdown(
            total_weight=round(total_weight, 4),
            known_weight=round(known_weight, 4),
            earned_weight=round(earned_weight, 4),
            per_skill=per_skill,
        ),
        explanation=explanation,
        limitations=limitations,
    )


def match_roles(
    twin: CareerTwin,
    roles: list[JobRole],
    top_k: int = 10,
    category: str | None = None,
) -> list[RoleMatchResult]:
    filtered = roles
    if category and category.strip().lower() != "all":
        filtered = [r for r in roles if r.career_category.lower() == category.strip().lower()]

    # Score deterministically first without repeating external LLM calls for every role
    raw_results = [score_role(twin, role, include_llm_explanation=False) for role in filtered]
    raw_results.sort(key=lambda m: (m.overall_rank_score, m.compatibility_score, m.evidence_coverage), reverse=True)
    top = raw_results[:top_k]

    # Enrich top match with CareerLM explanation when an LLM provider is active
    lm = get_careerlm()
    if lm.provider_used != "rule_fallback" and top:
        match = top[0]
        facts = {
            "role_title": match.role_title,
            "compatibility_score": match.compatibility_score,
            "evidence_coverage": match.evidence_coverage,
            "confidence_score": match.confidence_score,
            "matched_required": match.matched_required,
            "matched_preferred": match.matched_preferred,
            "unverified_or_self_reported": match.unverified_or_self_reported,
            "unknown_skills": match.unknown_skills,
            "confirmed_gaps": match.confirmed_gaps,
        }
        match.explanation = lm.explain_recommendation(facts)
    return top
