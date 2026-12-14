"""All /api/v1 REST endpoints per ARCHITECTURE.md v1.0-APPROVED and ML_INTERFACE.md."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile

from ..schemas.api import (
    AssessmentEvaluateRequest,
    AssessmentEvaluateResponse,
    AssessmentGenerateRequest,
    AssessmentGenerateResponse,
    AssistantChatMessage,
    AssistantChatRequest,
    AssistantChatResponse,
    CareerGapsRequest,
    CareerGapsResponse,
    CareerMatchesRequest,
    CareerMatchesResponse,
    CareerRoadmapRequest,
    CareerRoadmapResponse,
    CareerTwinDetailResponse,
    DatasetCounts,
    HealthResponse,
    InterviewReadinessRequest,
    InterviewReadinessSummary,
    JobRole,
    LearningResource,
    ProfileAnalyzeRequest,
    ProfileAnalyzeResponse,
    ProfileParseRequest,
    ProfileParseResponse,
    ResumeUploadResponse,
    StudentProfile,
    StudentProfileCreate,
    StudentSummary,
    WhatIfSimulateRequest,
    WhatIfSimulateResponse,
)
from ..services.assessment_service import evaluate_assessment, generate_assessment
from ..services.careerlm_bridge import get_careerlm
from ..services.gap_roadmap_engine import build_roadmap, compute_gaps
from ..services.graph_twin_service import (
    build_evidence_graph,
    build_twin_from_profile,
    simulate_what_if,
)
from ..services.resume_parser import extract_text_from_bytes, structure_resume_text
from ..services.interview_service import evaluate_interview_readiness
from ..services.matching_engine import match_roles
from ..state import AppState

router = APIRouter(prefix="/api/v1", tags=["CareerOS API v1"])


def _state(request: Request) -> AppState:
    return request.app.state.careeros


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    st = _state(request)
    lm = get_careerlm()
    adapter_path = Path(os.getenv("CAREERLM_ADAPTER_PATH", str(st.settings.repo_root / "models" / "careerlm-lora")))
    finetuned_active = (adapter_path / "adapter_config.json").exists() and lm.provider_used == "finetuned_local"
    model_name = os.getenv("CAREERLM_OPENAI_MODEL", "") if lm.provider_used == "openai_compatible" else os.getenv("CAREERLM_BASE_MODEL", "rule-taxonomy-v1.1")
    if lm.provider_used == "rule_fallback":
        model_name = "careerlm-rule-taxonomy-v1.1"
    students = st.repo.list_students()
    return HealthResponse(
        status="ok",
        app_version=st.settings.app_version,
        contract_version=st.settings.contract_version,
        db_connected=st.repo.ping(),
        llm_provider=lm.provider_used,
        llm_model=model_name,
        finetuned_active=finetuned_active,
        datasets=DatasetCounts(
            students=len(students),
            roles=len(st.roles),
            resources=len(st.resources),
        ),
    )


@router.get("/students", response_model=dict[str, list[StudentSummary]])
def list_students(request: Request) -> dict[str, list[StudentSummary]]:
    st = _state(request)
    students = st.repo.list_students()
    summaries = [
        StudentSummary(
            student_id=s.student_id,
            education=s.education,
            academic_year=s.academic_year,
            degree=s.degree,
            career_interests=s.career_interests,
            skill_count=len(s.skills),
            project_count=len(s.projects),
        )
        for s in students
    ]
    return {"students": summaries}


@router.get("/students/{student_id}", response_model=StudentProfile)
def get_student(student_id: str, request: Request) -> StudentProfile:
    st = _state(request)
    student = st.repo.get_student(student_id)
    if student is None:
        raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found")
    return student


@router.post("/students", response_model=StudentProfile, status_code=201)
def create_student(payload: StudentProfileCreate, request: Request) -> StudentProfile:
    st = _state(request)
    sid = (payload.student_id or "").strip() or st.repo.next_student_id()
    profile = StudentProfile(
        student_id=sid,
        education=payload.education,
        academic_year=payload.academic_year,
        degree=payload.degree,
        skills=payload.skills,
        projects=payload.projects,
        certifications=payload.certifications,
        experience=payload.experience,
        career_interests=payload.career_interests,
        learning_preferences=payload.learning_preferences,
        raw_text=payload.raw_text,
    )
    return st.repo.upsert_student(profile)


@router.get("/roles", response_model=dict[str, list[JobRole]])
def list_roles(
    request: Request,
    category: str | None = Query(default=None),
) -> dict[str, list[JobRole]]:
    st = _state(request)
    if category and category.strip().lower() != "all":
        filtered = [r for r in st.roles if r.career_category.lower() == category.strip().lower()]
        return {"roles": filtered}
    return {"roles": st.roles}


@router.get("/resources", response_model=dict[str, list[LearningResource]])
def list_resources(
    request: Request,
    skill: str | None = Query(default=None),
    difficulty_level: str | None = Query(default=None),
) -> dict[str, list[LearningResource]]:
    st = _state(request)
    items = st.resources
    if skill:
        items = [r for r in items if r.skill.lower() == skill.strip().lower()]
    if difficulty_level:
        items = [r for r in items if r.difficulty_level.lower() == difficulty_level.strip().lower()]
    return {"resources": items}


@router.post("/profile/parse", response_model=ProfileParseResponse)
def parse_profile(payload: ProfileParseRequest, request: Request) -> ProfileParseResponse:
    st = _state(request)
    lm = get_careerlm()
    if payload.profile is not None:
        p = payload.profile
        parsed = lm.parse_profile(
            {
                "education": p.education,
                "academic_year": p.academic_year,
                "degree": p.degree,
                "skills": p.skills,
                "projects": p.projects,
                "certifications": p.certifications,
                "experience": p.experience,
                "career_interests": p.career_interests,
                "raw_text": payload.raw_text or p.raw_text,
            }
        )
    elif payload.raw_text:
        parsed = lm.parse_profile(payload.raw_text)
    elif payload.student_id:
        stu = st.repo.get_student(payload.student_id)
        if stu is None:
            raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
        parsed = lm.parse_profile(stu.model_dump())
    else:
        raise HTTPException(status_code=422, detail="Provide raw_text, profile, or student_id.")

    return ProfileParseResponse(
        extracted_skills=parsed.extracted_skills,
        normalization_notes=parsed.normalization_notes,
        ambiguities=parsed.ambiguities,
        provider_used=parsed.provider_used,
    )


@router.post("/profile/analyze", response_model=ProfileAnalyzeResponse)
def analyze_profile(payload: ProfileAnalyzeRequest, request: Request) -> ProfileAnalyzeResponse:
    st = _state(request)
    if payload.profile is not None:
        p = payload.profile
        sid = (payload.student_id or p.student_id or "").strip() or st.repo.next_student_id()
        profile = StudentProfile(
            student_id=sid,
            education=p.education,
            academic_year=p.academic_year,
            degree=p.degree,
            skills=p.skills,
            projects=p.projects,
            certifications=p.certifications,
            experience=p.experience,
            career_interests=p.career_interests,
            learning_preferences=p.learning_preferences,
            raw_text=payload.raw_text or p.raw_text,
        )
        if payload.persist_twin:
            st.repo.upsert_student(profile)
    elif payload.raw_text and not payload.student_id:
        sid = st.repo.next_student_id()
        profile = StudentProfile(student_id=sid, raw_text=payload.raw_text)
        if payload.persist_twin:
            st.repo.upsert_student(profile)
    elif payload.student_id:
        existing = st.repo.get_student(payload.student_id)
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
        profile = existing.model_copy(deep=True)
        if payload.raw_text:
            profile.raw_text = payload.raw_text
    else:
        raise HTTPException(status_code=422, detail="Provide student_id, profile, or raw_text.")

    twin, ambiguities, provider_used = build_twin_from_profile(profile)
    if payload.persist_twin:
        twin = st.repo.save_twin(twin)

    verified_cnt = sum(1 for s in twin.skills if s.verification_status.value == "verified")
    unverified_cnt = sum(1 for s in twin.skills if s.verification_status.value == "unverified")
    gap_cnt = sum(1 for s in twin.skills if s.verification_status.value == "confirmed_gap")
    summary = (
        f"Analyzed profile {twin.student_id} via {provider_used}: extracted {len(twin.skills)} canonical skill(s) "
        f"({verified_cnt} verified, {unverified_cnt} unverified/self-reported, {gap_cnt} confirmed gap(s)). "
        f"Unmentioned role skills remain UNKNOWN."
    )
    return ProfileAnalyzeResponse(
        student_id=twin.student_id,
        career_twin=twin,
        analysis_summary=summary,
        ambiguities=ambiguities,
        provider_used=provider_used,
    )


@router.post("/profile/upload-resume", response_model=ResumeUploadResponse)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    student_id: str | None = Form(default=None),
    persist_twin: bool = Form(default=True),
) -> ResumeUploadResponse:
    st = _state(request)
    raw_bytes = await file.read()
    filename = file.filename or "resume.txt"
    try:
        extracted_text = extract_text_from_bytes(filename, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    structured = structure_resume_text(filename, extracted_text)
    sid = (student_id or "").strip()
    if sid:
        existing = st.repo.get_student(sid)
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Student '{sid}' not found")
        profile = existing.model_copy(deep=True)
        if structured.education and not profile.education:
            profile.education = structured.education
        profile.skills = sorted(set(profile.skills + structured.skills))
        profile.projects = list(dict.fromkeys(profile.projects + structured.projects))
        profile.experience = list(dict.fromkeys(profile.experience + structured.experience))
        profile.certifications = list(dict.fromkeys(profile.certifications + structured.certifications))
        profile.raw_text = extracted_text
    else:
        sid = st.repo.next_student_id()
        profile = StudentProfile(
            student_id=sid,
            education=structured.education,
            skills=structured.skills,
            projects=structured.projects,
            certifications=structured.certifications,
            experience=structured.experience,
            raw_text=extracted_text,
        )

    if persist_twin:
        st.repo.upsert_student(profile)
    twin, ambiguities, provider_used = build_twin_from_profile(profile)
    if persist_twin:
        twin = st.repo.save_twin(twin)

    verified_cnt = sum(1 for s in twin.skills if s.verification_status.value == "verified")
    unverified_cnt = sum(1 for s in twin.skills if s.verification_status.value == "unverified")
    gap_cnt = sum(1 for s in twin.skills if s.verification_status.value == "confirmed_gap")
    summary = (
        f"Parsed resume '{filename}' for {twin.student_id} via {provider_used}: extracted {len(twin.skills)} "
        f"canonical skill(s) ({verified_cnt} verified, {unverified_cnt} unverified/self-reported, {gap_cnt} confirmed gap(s))."
    )
    preview = extracted_text[:1200] + ("..." if len(extracted_text) > 1200 else "")
    return ResumeUploadResponse(
        filename=filename,
        extracted_char_count=len(extracted_text),
        extracted_text_preview=preview,
        student_id=twin.student_id,
        career_twin=twin,
        analysis_summary=summary,
        ambiguities=ambiguities,
        provider_used=provider_used,
    )


@router.post("/career/matches", response_model=CareerMatchesResponse)
def career_matches(payload: CareerMatchesRequest, request: Request) -> CareerMatchesResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    _, twin = res
    matches = match_roles(twin, st.roles, top_k=payload.top_k, category=payload.category)
    return CareerMatchesResponse(student_id=payload.student_id, matches=matches)


@router.post("/career/gaps", response_model=CareerGapsResponse)
def career_gaps(payload: CareerGapsRequest, request: Request) -> CareerGapsResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    role = st.roles_by_id.get(payload.role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Role '{payload.role_id}' not found")
    _, twin = res
    return compute_gaps(twin, role)


@router.post("/career/roadmap", response_model=CareerRoadmapResponse)
def career_roadmap(payload: CareerRoadmapRequest, request: Request) -> CareerRoadmapResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    role = st.roles_by_id.get(payload.role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Role '{payload.role_id}' not found")
    _, twin = res
    return build_roadmap(twin, role, st.resources, weekly_hours=payload.weekly_hours)


@router.post("/career/simulate", response_model=WhatIfSimulateResponse)
def career_simulate(payload: WhatIfSimulateRequest, request: Request) -> WhatIfSimulateResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    if payload.role_id and payload.role_id not in st.roles_by_id:
        raise HTTPException(status_code=404, detail=f"Role '{payload.role_id}' not found")
    _, twin = res
    return simulate_what_if(twin, st.roles, payload.hypothetical_skills, role_id=payload.role_id)


@router.get("/career-twin/{student_id}", response_model=CareerTwinDetailResponse)
def get_career_twin(
    student_id: str,
    request: Request,
    role_id: str | None = Query(default=None),
) -> CareerTwinDetailResponse:
    st = _state(request)
    res = st.get_or_build_twin(student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found")
    _, twin = res
    top_matches = match_roles(twin, st.roles, top_k=3)
    top_roles = [st.roles_by_id[m.role_id] for m in top_matches if m.role_id in st.roles_by_id]
    graph = build_evidence_graph(twin, top_roles)

    target_role = st.roles_by_id.get(role_id) if role_id else (top_roles[0] if top_roles else None)
    if role_id and target_role is None:
        raise HTTPException(status_code=404, detail=f"Role '{role_id}' not found")
    readiness = evaluate_interview_readiness(twin, target_role) if target_role else None

    return CareerTwinDetailResponse(
        career_twin=twin,
        evidence_graph=graph,
        interview_readiness=readiness,
    )


@router.post("/assessment/generate", response_model=AssessmentGenerateResponse)
def assessment_generate(payload: AssessmentGenerateRequest, request: Request) -> AssessmentGenerateResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    _, twin = res

    skills = list(payload.skills)
    if not skills and payload.role_id:
        role = st.roles_by_id.get(payload.role_id)
        if role is None:
            raise HTTPException(status_code=404, detail=f"Role '{payload.role_id}' not found")
        skills = role.required_skills[:4]

    gen_resp, answer_key = generate_assessment(payload.student_id, skills, twin)
    st.repo.save_assessment(
        gen_resp.assessment_id,
        payload.student_id,
        [q.model_dump() for q in gen_resp.questions],
        answer_key,
    )
    return gen_resp


@router.post("/assessment/evaluate", response_model=AssessmentEvaluateResponse)
def assessment_evaluate(payload: AssessmentEvaluateRequest, request: Request) -> AssessmentEvaluateResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    _, twin = res

    stored = st.repo.get_assessment(payload.assessment_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Assessment '{payload.assessment_id}' not found")
    if stored["student_id"] != payload.student_id:
        raise HTTPException(status_code=422, detail="Assessment does not belong to specified student_id.")

    eval_resp, updated_twin = evaluate_assessment(
        payload.assessment_id,
        twin,
        payload.responses,
        stored["answer_key"],
        persist=payload.persist,
    )
    if payload.persist:
        st.repo.save_twin(updated_twin)
        st.repo.save_assessment_evaluation(
            payload.assessment_id,
            [r.model_dump() for r in eval_resp.results],
        )
    return eval_resp


@router.post("/interview/readiness", response_model=InterviewReadinessSummary)
def interview_readiness(payload: InterviewReadinessRequest, request: Request) -> InterviewReadinessSummary:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    role = st.roles_by_id.get(payload.role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Role '{payload.role_id}' not found")
    _, twin = res
    return evaluate_interview_readiness(twin, role)


@router.post("/assistant/chat", response_model=AssistantChatResponse)
def assistant_chat(payload: AssistantChatRequest, request: Request) -> AssistantChatResponse:
    st = _state(request)
    res = st.get_or_build_twin(payload.student_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Student '{payload.student_id}' not found")
    profile, twin = res

    lm = get_careerlm()
    detected_parse = lm.fallback.parse_profile(payload.message)
    detected_skills = detected_parse.extracted_skills
    updated_twin: CareerTwin | None = None

    if payload.apply_profile_update:
        updated_profile = profile.model_copy(deep=True)
        prev_raw = (updated_profile.raw_text or "").strip()
        updated_profile.raw_text = f"{prev_raw}\n{payload.message}".strip() if prev_raw else payload.message
        new_skill_names = [s.canonical_skill for s in detected_skills if s.evidence_status.value != "CONFIRMED_GAP"]
        updated_profile.skills = sorted(set(updated_profile.skills + new_skill_names))
        st.repo.upsert_student(updated_profile)
        rebuilt, _, _ = build_twin_from_profile(updated_profile)
        # Preserve prior assessed skills from assessment history on the twin
        assessed_map = {s.canonical_skill: s for s in twin.skills if s.evidence_status.value == "ASSESSED"}
        for idx, sk in enumerate(rebuilt.skills):
            if sk.canonical_skill in assessed_map and sk.evidence_status.value != "ASSESSED":
                rebuilt.skills[idx] = assessed_map[sk.canonical_skill]
        for cname, ask in assessed_map.items():
            if all(s.canonical_skill != cname for s in rebuilt.skills):
                rebuilt.skills.append(ask)
        rebuilt.assessment_history = list(twin.assessment_history)
        twin = st.repo.save_twin(rebuilt)
        updated_twin = twin

    matches = match_roles(twin, st.roles, top_k=5)
    focused_match = (
        next((m for m in matches if m.role_id == payload.role_id), None)
        if payload.role_id
        else (matches[0] if matches else None)
    )
    if focused_match is None and payload.role_id and payload.role_id in st.roles_by_id:
        focused_all = match_roles(twin, [st.roles_by_id[payload.role_id]], top_k=1)
        focused_match = focused_all[0] if focused_all else None

    target_role = (
        st.roles_by_id.get(payload.role_id)
        if payload.role_id
        else (st.roles_by_id.get(focused_match.role_id) if focused_match else None)
    )
    roadmap_summary: dict[str, object] = {}
    readiness_summary: dict[str, object] = {}
    if target_role is not None:
        rm = build_roadmap(twin, target_role, st.resources, weekly_hours=10)
        ir = evaluate_interview_readiness(twin, target_role)
        roadmap_summary = {
            "total_estimated_hours": rm.total_estimated_hours,
            "estimated_weeks": rm.estimated_weeks,
            "steps": [
                {
                    "skill": s.skill,
                    "priority_reason": s.priority_reason,
                    "resource_title": s.resource.resource_title,
                }
                for s in rm.steps[:5]
            ],
        }
        readiness_summary = {
            "readiness_score": ir.readiness_score,
            "readiness_tier": ir.readiness_tier,
            "likely_interview_topics": ir.likely_interview_topics[:4],
            "preparation_actions": ir.preparation_actions[:3],
        }

    verified = [s.canonical_skill for s in twin.skills if s.verification_status.value == "verified"]
    unverified = [s.canonical_skill for s in twin.skills if s.verification_status.value == "unverified"]
    confirmed_gaps = [s.canonical_skill for s in twin.skills if s.verification_status.value == "confirmed_gap"]
    context = {
        "student_id": twin.student_id,
        "education": twin.education,
        "academic_year": twin.academic_year,
        "verified_skills": verified,
        "unverified_skills": unverified,
        "confirmed_gaps": confirmed_gaps,
        "focused_role": (
            {
                "role_id": focused_match.role_id,
                "role_title": focused_match.role_title,
                "compatibility_score": focused_match.compatibility_score,
                "evidence_coverage": focused_match.evidence_coverage,
                "matched_required": focused_match.matched_required,
                "unknown_skills": focused_match.unknown_skills[:8],
                "confirmed_gaps": focused_match.confirmed_gaps,
            }
            if focused_match
            else {}
        ),
        "top_roles": [
            {"role_title": m.role_title, "compatibility_score": m.compatibility_score, "coverage": m.evidence_coverage}
            for m in matches[:3]
        ],
        "roadmap_summary": roadmap_summary,
        "readiness_summary": readiness_summary,
    }

    history_dicts = [{"role": h.role, "content": h.content} for h in payload.history]
    chat_res = lm.chat(payload.message, context, history_dicts)
    provider_used = str(chat_res.get("provider_used", lm.provider_used))
    model_name = (
        os.getenv("CAREERLM_BASE_MODEL", "unsloth/Qwen2.5-3B-Instruct-bnb-4bit")
        if provider_used in ("finetuned_local", "base_llm")
        else (os.getenv("CAREERLM_OPENAI_MODEL", "local-model") if provider_used == "openai_compatible" else "careerlm-rule-taxonomy-v1.1")
    )

    citations: list[str] = []
    if focused_match:
        citations.append(
            f"{focused_match.role_title}: {focused_match.compatibility_score:.1f}% compatibility ({focused_match.evidence_coverage:.1f}% coverage)"
        )
    if verified:
        citations.append(f"Verified skills ({len(verified)}): {', '.join(verified[:5])}")
    if readiness_summary:
        citations.append(
            f"Interview readiness: {readiness_summary['readiness_score']}/100 ({readiness_summary['readiness_tier']})"
        )

    reply_text = str(chat_res.get("reply", ""))
    if updated_twin is not None and detected_skills:
        reply_text = (
            f"Updated {twin.student_id}'s Career Twin with {len(detected_skills)} skill signal(s) "
            f"({', '.join(s.canonical_skill for s in detected_skills)}). " + reply_text
        )

    return AssistantChatResponse(
        student_id=twin.student_id,
        reply=reply_text,
        provider_used=provider_used,
        model_name=model_name,
        suggested_tab=chat_res.get("suggested_tab"),
        suggested_role_id=focused_match.role_id if focused_match else None,
        suggested_followups=list(chat_res.get("suggested_followups", [])),
        detected_skills=detected_skills,
        updated_twin=updated_twin,
        citations=citations,
    )

