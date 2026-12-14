"""Career Twin builder, Skill Evidence Graph constructor, and isolated What-If simulator."""

from __future__ import annotations

from datetime import datetime, timezone

from careerlm.schemas import (
    EvidenceSource,
    ExtractedSkill,
    SkillStatus,
    status_to_verification,
)

from ..schemas.api import (
    CareerTwin,
    GraphEdge,
    GraphNode,
    HypotheticalSkillInput,
    JobRole,
    RoleDelta,
    SkillEvidenceGraph,
    StudentProfile,
    WhatIfSimulateResponse,
)
from .careerlm_bridge import get_careerlm
from .matching_engine import match_roles, score_role


def build_twin_from_profile(profile: StudentProfile) -> tuple[CareerTwin, list[str], str]:
    lm = get_careerlm()
    parsed = lm.parse_profile(
        {
            "education": profile.education,
            "academic_year": profile.academic_year,
            "degree": profile.degree,
            "skills": profile.skills,
            "projects": profile.projects,
            "certifications": profile.certifications,
            "experience": profile.experience,
            "career_interests": profile.career_interests,
            "raw_text": profile.raw_text,
        }
    )
    twin = CareerTwin(
        student_id=profile.student_id,
        education=profile.education,
        academic_year=profile.academic_year,
        degree=profile.degree,
        career_interests=profile.career_interests,
        learning_preferences=profile.learning_preferences,
        skills=parsed.extracted_skills,
        projects=profile.projects,
        certifications=profile.certifications,
        experience=profile.experience,
        ambiguities=parsed.ambiguities,
        assessment_history=[],
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    return twin, parsed.ambiguities, parsed.provider_used


def build_evidence_graph(twin: CareerTwin, top_roles: list[JobRole]) -> SkillEvidenceGraph:
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    node_ids: set[str] = set()

    def _add_node(node: GraphNode) -> None:
        if node.id not in node_ids:
            node_ids.add(node.id)
            nodes.append(node)

    student_node_id = f"student:{twin.student_id}"
    _add_node(
        GraphNode(
            id=student_node_id,
            label=f"Student {twin.student_id}",
            type="student",
            metadata={"education": twin.education, "academic_year": twin.academic_year},
        )
    )

    lm_tax = get_careerlm().taxonomy

    # Projects -> demonstrated skills
    for idx, proj in enumerate(twin.projects):
        pid = f"project:{idx}"
        short = proj[:48] + ("..." if len(proj) > 48 else "")
        _add_node(GraphNode(id=pid, label=short, type="project", metadata={"full_text": proj}))
        edges.append(GraphEdge(id=f"e:stu-proj-{idx}", source=student_node_id, target=pid, label="BUILT", weight=1.0))
        for cname, _ in lm_tax.find_mentions_in_text(proj):
            sid = f"skill:{cname}"
            edges.append(GraphEdge(id=f"e:proj-{idx}-{cname}", source=pid, target=sid, label="DEMONSTRATES", weight=0.95))

    # Certifications -> certified / unverified skills
    for idx, cert in enumerate(twin.certifications):
        cid = f"cert:{idx}"
        short = cert[:48] + ("..." if len(cert) > 48 else "")
        _add_node(GraphNode(id=cid, label=short, type="certificate", metadata={"full_text": cert}))
        edges.append(GraphEdge(id=f"e:stu-cert-{idx}", source=student_node_id, target=cid, label="ENROLLED_OR_EARNED", weight=0.8))
        for cname, _ in lm_tax.find_mentions_in_text(cert):
            sid = f"skill:{cname}"
            edges.append(GraphEdge(id=f"e:cert-{idx}-{cname}", source=cid, target=sid, label="CERTIFIES", weight=0.75))

    # Experience -> demonstrated skills
    for idx, exp in enumerate(twin.experience):
        xid = f"exp:{idx}"
        short = exp[:48] + ("..." if len(exp) > 48 else "")
        _add_node(GraphNode(id=xid, label=short, type="experience", metadata={"full_text": exp}))
        edges.append(GraphEdge(id=f"e:stu-exp-{idx}", source=student_node_id, target=xid, label="WORKED", weight=1.0))
        for cname, _ in lm_tax.find_mentions_in_text(exp):
            sid = f"skill:{cname}"
            edges.append(GraphEdge(id=f"e:exp-{idx}-{cname}", source=xid, target=sid, label="APPLIED", weight=0.95))

    # Skills in Career Twin
    for sk in twin.skills:
        sid = f"skill:{sk.canonical_skill}"
        _add_node(
            GraphNode(
                id=sid,
                label=sk.canonical_skill,
                type="skill",
                status=sk.evidence_status,
                metadata={
                    "verification": sk.verification_status.value,
                    "confidence": sk.extraction_confidence,
                    "source": sk.evidence_source.value,
                },
            )
        )
        if sk.evidence_source == EvidenceSource.self_report or sk.evidence_status == SkillStatus.CONFIRMED_GAP:
            lbl = "CONFIRMED_GAP" if sk.evidence_status == SkillStatus.CONFIRMED_GAP else "CLAIMS"
            edges.append(GraphEdge(id=f"e:stu-sk-{sk.canonical_skill}", source=student_node_id, target=sid, label=lbl, weight=0.5))
        elif sk.evidence_source == EvidenceSource.assessment:
            edges.append(GraphEdge(id=f"e:stu-ass-{sk.canonical_skill}", source=student_node_id, target=sid, label="ASSESSED", weight=1.0))

    # Top matching roles -> skills
    twin_skill_names = {s.canonical_skill for s in twin.skills}
    for role in top_roles[:3]:
        rid = f"role:{role.role_id}"
        _add_node(
            GraphNode(
                id=rid,
                label=role.role_title,
                type="role",
                metadata={"category": role.career_category},
            )
        )
        for req in role.required_skills:
            sid = f"skill:{req}"
            if req not in twin_skill_names:
                _add_node(
                    GraphNode(
                        id=sid,
                        label=req,
                        type="skill",
                        status=SkillStatus.UNKNOWN,
                        metadata={"verification": "unknown"},
                    )
                )
            edges.append(GraphEdge(id=f"e:role-{role.role_id}-{req}", source=sid, target=rid, label="REQUIRED_FOR", weight=1.0))

    return SkillEvidenceGraph(nodes=nodes, edges=edges)


def simulate_what_if(
    twin: CareerTwin,
    roles: list[JobRole],
    hypothetical_skills: list[HypotheticalSkillInput],
    role_id: str | None = None,
) -> WhatIfSimulateResponse:
    """Strictly in-memory Career What-If simulation; never mutates DB."""
    if role_id:
        target_roles = [r for r in roles if r.role_id == role_id]
    else:
        top_matches = match_roles(twin, roles, top_k=5)
        top_ids = {m.role_id for m in top_matches}
        target_roles = [r for r in roles if r.role_id in top_ids]

    baseline = [score_role(twin, r, include_llm_explanation=False) for r in target_roles]

    # Deep copy in memory only
    sim_twin = twin.model_copy(deep=True)
    tax = get_careerlm().taxonomy
    applied: list[ExtractedSkill] = []
    skill_index = {s.canonical_skill.lower(): idx for idx, s in enumerate(sim_twin.skills)}

    for item in hypothetical_skills:
        norm = tax.normalize_one(item.skill)
        cname = norm.canonical_skill or item.skill.strip()
        sim_entry = ExtractedSkill(
            canonical_skill=cname,
            raw_mentions=[item.skill],
            evidence_status=item.simulated_status,
            evidence_source=EvidenceSource.project,
            evidence_description=f"HYPOTHETICAL simulation skill ({item.simulated_status.value}) — not verified evidence.",
            proficiency_level="intermediate",
            extraction_confidence=1.0,
            verification_status=status_to_verification(item.simulated_status),
            is_hypothetical=True,
        )
        applied.append(sim_entry)
        key = cname.lower()
        if key in skill_index:
            sim_twin.skills[skill_index[key]] = sim_entry
        else:
            skill_index[key] = len(sim_twin.skills)
            sim_twin.skills.append(sim_entry)

    simulated = [score_role(sim_twin, r, include_llm_explanation=False) for r in target_roles]
    base_by_id = {m.role_id: m for m in baseline}
    sim_by_id = {m.role_id: m for m in simulated}

    deltas: list[RoleDelta] = []
    for r in target_roles:
        b = base_by_id[r.role_id]
        s = sim_by_id[r.role_id]
        deltas.append(
            RoleDelta(
                role_id=r.role_id,
                role_title=r.role_title,
                before_compatibility=b.compatibility_score,
                after_compatibility=s.compatibility_score,
                delta=round(s.compatibility_score - b.compatibility_score, 2),
                before_coverage=b.evidence_coverage,
                after_coverage=s.evidence_coverage,
            )
        )

    deltas.sort(key=lambda d: d.delta, reverse=True)
    simulated.sort(key=lambda m: m.overall_rank_score, reverse=True)

    return WhatIfSimulateResponse(
        student_id=twin.student_id,
        is_hypothetical=True,
        persisted_to_twin=False,
        hypothetical_skills_applied=applied,
        baseline_matches=baseline,
        simulated_matches=simulated,
        deltas=deltas,
    )
