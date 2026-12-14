"""Deterministic gap analysis and CSV-only prerequisite-ordered learning roadmap engine."""

from __future__ import annotations

import math

from careerlm.schemas import SkillStatus, VerificationStatus

from ..schemas.api import (
    CareerGapsResponse,
    CareerRoadmapResponse,
    CareerTwin,
    GapSummary,
    JobRole,
    LearningResource,
    RequirementGapItem,
    RoadmapStep,
)
from .matching_engine import score_role

_VERIFIED = {SkillStatus.ASSESSED, SkillStatus.DEMONSTRATED, SkillStatus.CERTIFIED}
_UNVERIFIED = {SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED}
_DIFF_ORDER = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}


def compute_gaps(twin: CareerTwin, role: JobRole) -> CareerGapsResponse:
    skill_map = {s.canonical_skill.lower(): s for s in twin.skills}
    match = score_role(twin, role, include_llm_explanation=False)

    requirements: list[RequirementGapItem] = []
    verified_count = 0
    unverified_count = 0
    unknown_count = 0
    confirmed_gap_count = 0

    for group_name, sk_list in [("required", role.required_skills), ("preferred", role.preferred_skills)]:
        for sk in sk_list:
            entry = skill_map.get(sk.lower())
            weight = role.skill_importance.get(sk, 1.0 if group_name == "required" else 0.5)
            if entry is None:
                status = SkillStatus.UNKNOWN
                ver = VerificationStatus.unknown
                desc = "Not mentioned in student profile (status UNKNOWN — not treated as a confirmed gap)."
                action = "Take a quick diagnostic or add project/coursework evidence to clarify this skill."
                unknown_count += 1
            else:
                status = entry.evidence_status
                ver = entry.verification_status
                desc = entry.evidence_description
                if status in _VERIFIED:
                    verified_count += 1
                    action = "Maintain or deepen via interview prep and system design."
                elif status in _UNVERIFIED:
                    unverified_count += 1
                    action = "Verify with a practical skill assessment or a documented project."
                elif status == SkillStatus.CONFIRMED_GAP:
                    confirmed_gap_count += 1
                    action = "Close confirmed gap through recommended learning resources and a hands-on mini-project."
                else:
                    unknown_count += 1
                    action = "Clarify evidence via assessment."

            requirements.append(
                RequirementGapItem(
                    skill=sk,
                    group=group_name,  # type: ignore[arg-type]
                    importance_weight=round(weight, 3),
                    status=status,
                    verification_status=ver,
                    evidence_description=desc,
                    action_needed=action,
                )
            )

    summary = GapSummary(
        verified_count=verified_count,
        unverified_count=unverified_count,
        unknown_count=unknown_count,
        confirmed_gap_count=confirmed_gap_count,
        compatibility_score=match.compatibility_score,
        evidence_coverage=match.evidence_coverage,
    )
    explanation = (
        f"For {role.role_title}: {verified_count} verified skills, {unverified_count} unverified/self-reported, "
        f"{unknown_count} unknown (kept distinct from gaps), and {confirmed_gap_count} confirmed gap(s)."
    )
    return CareerGapsResponse(
        student_id=twin.student_id,
        role_id=role.role_id,
        role_title=role.role_title,
        requirements=requirements,
        summary=summary,
        explanation=explanation,
    )


def _priority_key(group: str, status: SkillStatus, weight: float) -> tuple[int, int, float]:
    # Order per ML_INTERFACE.md §4: confirmed gaps -> unverified/self-reported -> unknown required -> preferred
    if status == SkillStatus.CONFIRMED_GAP:
        tier = 0
    elif status in _UNVERIFIED:
        tier = 1
    elif status == SkillStatus.UNKNOWN and group == "required":
        tier = 2
    else:
        tier = 3
    grp_rank = 0 if group == "required" else 1
    return (tier, grp_rank, -weight)


def build_roadmap(
    twin: CareerTwin,
    role: JobRole,
    resources: list[LearningResource],
    weekly_hours: float = 10.0,
) -> CareerRoadmapResponse:
    gaps_resp = compute_gaps(twin, role)
    verified_skills = {
        s.canonical_skill.lower() for s in twin.skills if s.evidence_status in _VERIFIED
    }

    # Index CSV resources exclusively by lowercase canonical skill
    by_skill: dict[str, list[LearningResource]] = {}
    for res in resources:
        by_skill.setdefault(res.skill.lower(), []).append(res)
    for sk_key in by_skill:
        by_skill[sk_key].sort(key=lambda r: (_DIFF_ORDER.get(r.difficulty_level, 1), r.estimated_hours))

    targets = [
        req for req in gaps_resp.requirements if req.status not in _VERIFIED
    ]
    targets.sort(key=lambda req: _priority_key(req.group, req.status, req.importance_weight))

    coverage_limitations: list[str] = []
    candidate_items: list[dict] = []
    scheduled_skill_keys: set[str] = set()

    # Collect primary resource for each needed skill, plus any unverified prerequisite if available in CSV
    def _add_skill_resource(skill_name: str, priority_reason: str, target_status: SkillStatus) -> None:
        key = skill_name.lower()
        if key in verified_skills or key in scheduled_skill_keys:
            return
        pool = by_skill.get(key, [])
        if not pool:
            coverage_limitations.append(
                f"No learning resource available in learning_resources.csv for '{skill_name}'; not fabricating external courses."
            )
            return
        chosen = pool[0]
        scheduled_skill_keys.add(key)

        # If prerequisite is not yet verified and exists in CSV, pull it in first
        for prereq in chosen.prerequisites:
            p_key = prereq.lower()
            if p_key not in verified_skills and p_key not in scheduled_skill_keys:
                if p_key in by_skill:
                    _add_skill_resource(
                        prereq,
                        f"Prerequisite for {skill_name} ({chosen.resource_title})",
                        SkillStatus.UNKNOWN,
                    )
                else:
                    coverage_limitations.append(
                        f"Prerequisite '{prereq}' for '{skill_name}' has no resource in learning_resources.csv."
                    )

        candidate_items.append(
            {
                "skill": skill_name,
                "priority_reason": priority_reason,
                "status_before": target_status,
                "resource": chosen,
            }
        )

    for req in targets:
        if req.status == SkillStatus.CONFIRMED_GAP:
            reason = f"Confirmed gap in {req.group} skill (importance {req.importance_weight:.2f})"
        elif req.status in _UNVERIFIED:
            reason = f"Strengthen/verify {req.status.value.lower()} {req.group} skill (importance {req.importance_weight:.2f})"
        else:
            reason = f"Establish evidence for UNKNOWN {req.group} skill (importance {req.importance_weight:.2f})"
        _add_skill_resource(req.skill, reason, req.status)

    # Topological sort on prerequisites among scheduled items while preserving priority order
    ordered: list[dict] = []
    remaining = list(candidate_items)
    completed_keys = set(verified_skills)

    while remaining:
        progressed = False
        for item in list(remaining):
            prereqs = [p.lower() for p in item["resource"].prerequisites]
            # Unblocked if all prerequisites that are in remaining are already completed
            unmet_in_plan = [p for p in prereqs if p not in completed_keys and any(x["skill"].lower() == p for x in remaining)]
            if not unmet_in_plan:
                ordered.append(item)
                completed_keys.add(item["skill"].lower())
                remaining.remove(item)
                progressed = True
                break
        if not progressed:
            # Break cycle gracefully while maintaining priority order
            item = remaining.pop(0)
            ordered.append(item)
            completed_keys.add(item["skill"].lower())

    steps: list[RoadmapStep] = []
    seen_before_step = set(verified_skills)
    total_hours = 0.0
    for idx, item in enumerate(ordered, start=1):
        res: LearningResource = item["resource"]
        missing_prereqs = [p for p in res.prerequisites if p.lower() not in seen_before_step]
        total_hours += res.estimated_hours
        steps.append(
            RoadmapStep(
                step_order=idx,
                skill=item["skill"],
                priority_reason=item["priority_reason"],
                target_status_before=item["status_before"],
                resource=res,
                prerequisites_satisfied=len(missing_prereqs) == 0,
                missing_prerequisites=missing_prereqs,
            )
        )
        seen_before_step.add(item["skill"].lower())

    total_hours = round(total_hours, 1)
    estimated_weeks = math.ceil(total_hours / weekly_hours) if total_hours > 0 else 0
    explanation = (
        f"Generated {len(steps)}-step roadmap totaling {total_hours}h (~{estimated_weeks} weeks at {weekly_hours}h/wk) "
        f"for {role.role_title} using exclusively verified entries from data/learning_resources.csv."
    )
    return CareerRoadmapResponse(
        student_id=twin.student_id,
        role_id=role.role_id,
        role_title=role.role_title,
        total_estimated_hours=total_hours,
        estimated_weeks=estimated_weeks,
        weekly_hours=weekly_hours,
        steps=steps,
        coverage_limitations=coverage_limitations,
        explanation=explanation,
    )
