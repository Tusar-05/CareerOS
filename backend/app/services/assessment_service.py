"""Deterministic practical skill assessment generator and evaluator."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from careerlm.schemas import (
    EvidenceSource,
    ExtractedSkill,
    SkillStatus,
    VerificationStatus,
)

from ..schemas.api import (
    AssessmentEvaluateResponse,
    AssessmentGenerateResponse,
    AssessmentQuestion,
    AssessmentResponseItem,
    AssessmentHistoryItem,
    CareerTwin,
    SkillAssessmentResult,
)
from .careerlm_bridge import get_careerlm

# Curated technical assessment items across core domains (answer keys stored server-side only)
_QUESTION_BANK: dict[str, dict] = {
    "Python": {
        "question_type": "multiple_choice",
        "prompt": "Which Python construct guarantees deterministic cleanup of an open file or DB connection even when an exception is raised?",
        "options": [
            "A context manager using the 'with' statement",
            "A global variable reference",
            "A list comprehension",
            "A lambda expression",
        ],
        "expected": "A context manager using the 'with' statement",
        "keywords": ["with", "context manager", "__exit__"],
        "difficulty": "Beginner",
    },
    "FastAPI": {
        "question_type": "multiple_choice",
        "prompt": "In FastAPI, what handles automatic request body parsing, type validation, and OpenAPI schema generation?",
        "options": [
            "Pydantic models",
            "Jinja2 templates",
            "SQLite triggers",
            "Gunicorn workers",
        ],
        "expected": "Pydantic models",
        "keywords": ["pydantic", "basemodel", "validation"],
        "difficulty": "Intermediate",
    },
    "SQL": {
        "question_type": "multiple_choice",
        "prompt": "Which SQL clause filters aggregated groups produced by GROUP BY?",
        "options": ["HAVING", "WHERE", "ORDER BY", "DISTINCT"],
        "expected": "HAVING",
        "keywords": ["having"],
        "difficulty": "Beginner",
    },
    "Docker": {
        "question_type": "multiple_choice",
        "prompt": "Which Dockerfile instruction defines the default executable and arguments when a container starts and can be overridden on `docker run`?",
        "options": ["CMD", "FROM", "COPY", "ENV"],
        "expected": "CMD",
        "keywords": ["cmd", "entrypoint"],
        "difficulty": "Intermediate",
    },
    "Kubernetes": {
        "question_type": "short_answer",
        "prompt": "Explain the difference between a Kubernetes Deployment and a Service, and how readiness probes prevent traffic from hitting unready pods.",
        "options": [],
        "keywords": ["pod", "replica", "selector", "endpoint", "traffic", "probe", "ready", "load"],
        "difficulty": "Intermediate",
    },
    "React": {
        "question_type": "multiple_choice",
        "prompt": "In React, which hook lets you synchronize a component with an external system (such as fetching data from an API) after render?",
        "options": ["useEffect", "useMemo", "useRef", "useId"],
        "expected": "useEffect",
        "keywords": ["useeffect"],
        "difficulty": "Beginner",
    },
    "TypeScript": {
        "question_type": "multiple_choice",
        "prompt": "What is the safest TypeScript type for an untrusted external JSON value that requires narrowing before property access?",
        "options": ["unknown", "any", "never", "object"],
        "expected": "unknown",
        "keywords": ["unknown", "narrow"],
        "difficulty": "Intermediate",
    },
    "PyTorch": {
        "question_type": "short_answer",
        "prompt": "Why do we call `optimizer.zero_grad()` before `loss.backward()` in a standard PyTorch training loop?",
        "options": [],
        "keywords": ["accumulate", "gradient", "previous", "zero", "backward", "step"],
        "difficulty": "Intermediate",
    },
    "Machine Learning": {
        "question_type": "short_answer",
        "prompt": "Why is it critical to fit feature scalers or imputers only on the training split rather than the full dataset before cross-validation?",
        "options": [],
        "keywords": ["leakage", "data leakage", "test", "validation", "bias", "generalization"],
        "difficulty": "Intermediate",
    },
    "Git": {
        "question_type": "multiple_choice",
        "prompt": "Which Git command creates a new commit that safely undoes the changes of an earlier shared commit without rewriting history?",
        "options": ["git revert", "git reset --hard", "git rebase -f", "git clean -fd"],
        "expected": "git revert",
        "keywords": ["revert"],
        "difficulty": "Beginner",
    },
    "REST APIs": {
        "question_type": "multiple_choice",
        "prompt": "Which HTTP status code indicates a request succeeded and created a new resource on the server?",
        "options": ["201 Created", "204 No Content", "400 Bad Request", "409 Conflict"],
        "expected": "201 Created",
        "keywords": ["201"],
        "difficulty": "Beginner",
    },
    "Linux": {
        "question_type": "multiple_choice",
        "prompt": "Which command inspects active listening TCP/UDP sockets and their owning processes on modern Linux?",
        "options": ["ss -tulpn", "ls -la", "chmod 755", "df -h"],
        "expected": "ss -tulpn",
        "keywords": ["ss", "netstat"],
        "difficulty": "Beginner",
    },
    "Embedded C": {
        "question_type": "short_answer",
        "prompt": "Why must a memory-mapped hardware register or ISR-shared flag in Embedded C be declared with the `volatile` keyword?",
        "options": [],
        "keywords": ["compiler", "optimize", "register", "isr", "interrupt", "cache", "memory", "read"],
        "difficulty": "Intermediate",
    },
    "RTOS": {
        "question_type": "short_answer",
        "prompt": "What is priority inversion in an RTOS and how does priority inheritance mitigate it?",
        "options": [],
        "keywords": ["mutex", "high", "low", "medium", "preempt", "inherit", "block", "priority"],
        "difficulty": "Intermediate",
    },
    "Terraform": {
        "question_type": "short_answer",
        "prompt": "What is the purpose of Terraform state (`terraform.tfstate`) and why should remote state locking be enabled for teams?",
        "options": [],
        "keywords": ["state", "mapping", "drift", "lock", "concurrent", "infrastructure", "resource"],
        "difficulty": "Intermediate",
    },
}


def generate_assessment(
    student_id: str,
    requested_skills: list[str],
    twin: CareerTwin,
) -> tuple[AssessmentGenerateResponse, dict[str, dict]]:
    tax = get_careerlm().taxonomy
    skills_to_test: list[str] = []
    for raw in requested_skills:
        norm = tax.normalize_one(raw)
        cname = norm.canonical_skill or raw.strip()
        if cname and cname not in skills_to_test:
            skills_to_test.append(cname)

    if not skills_to_test:
        # Default to unverified/self-reported skills from twin, or first 3 skills
        unverified = [
            s.canonical_skill
            for s in twin.skills
            if s.evidence_status in (SkillStatus.SELF_REPORTED, SkillStatus.UNVERIFIED)
        ]
        skills_to_test = (unverified or [s.canonical_skill for s in twin.skills])[:4]
    if not skills_to_test:
        skills_to_test = ["Python", "SQL", "Git"]

    assessment_id = f"ASM-{uuid.uuid4().hex[:8].upper()}"
    questions: list[AssessmentQuestion] = []
    answer_key: dict[str, dict] = {}

    for idx, sk in enumerate(skills_to_test[:6], start=1):
        qid = f"Q-{idx}"
        bank = _QUESTION_BANK.get(sk)
        if bank:
            q = AssessmentQuestion(
                question_id=qid,
                skill=sk,
                question_type=bank["question_type"],
                prompt=bank["prompt"],
                options=bank.get("options", []),
                difficulty=bank.get("difficulty", "Intermediate"),
            )
            answer_key[qid] = {
                "skill": sk,
                "question_type": bank["question_type"],
                "expected": bank.get("expected", ""),
                "keywords": bank.get("keywords", []),
            }
        else:
            q = AssessmentQuestion(
                question_id=qid,
                skill=sk,
                question_type="practical_task",
                prompt=(
                    f"Describe a concrete production or project scenario where you applied {sk}: "
                    f"what problem did you solve, what core mechanism/API/tool of {sk} did you use, "
                    f"and how did you verify correctness or handle failure?"
                ),
                options=[],
                difficulty="Intermediate",
            )
            answer_key[qid] = {
                "skill": sk,
                "question_type": "practical_task",
                "expected": "",
                "keywords": [sk.lower(), "verify", "test", "handle", "error", "data", "output", "design", "used", "built"],
            }
        questions.append(q)

    return AssessmentGenerateResponse(assessment_id=assessment_id, student_id=student_id, questions=questions), answer_key


def evaluate_assessment(
    assessment_id: str,
    twin: CareerTwin,
    responses: list[AssessmentResponseItem],
    answer_key: dict[str, dict],
    persist: bool = True,
) -> tuple[AssessmentEvaluateResponse, CareerTwin]:
    results: list[SkillAssessmentResult] = []
    updated_twin = twin.model_copy(deep=True)
    skill_idx = {s.canonical_skill.lower(): idx for idx, s in enumerate(updated_twin.skills)}

    for resp in responses:
        key_entry = answer_key.get(resp.question_id, {})
        sk = key_entry.get("skill") or resp.skill
        qtype = key_entry.get("question_type", "short_answer")
        ans = (resp.answer or "").strip()

        if not ans or ans.lower() in {"i don't know", "idk", "no experience", "none", "n/a", "skip"}:
            score = 0.0
            feedback = f"No valid technical answer supplied for {sk}; recorded as a confirmed skill gap."
        elif qtype == "multiple_choice":
            expected = str(key_entry.get("expected", "")).strip()
            if ans.lower() == expected.lower():
                score = 100.0
                feedback = f"Correct answer for {sk} ({expected})."
            else:
                score = 20.0
                feedback = f"Incorrect option selected for {sk}. Expected concept: {expected}."
        else:
            keywords = [str(k).lower() for k in key_entry.get("keywords", [])]
            ans_low = ans.lower()
            hits = sum(1 for kw in keywords if kw in ans_low)
            word_count = len(ans.split())
            if word_count < 4:
                score = 25.0
                feedback = f"Response too brief to verify practical {sk} proficiency."
            elif hits >= 2 or (hits >= 1 and word_count >= 12):
                score = min(100.0, 60.0 + hits * 15.0)
                feedback = f"Demonstrated practical understanding of {sk} (matched {hits} core concept(s))."
            elif hits == 1:
                score = 50.0
                feedback = f"Partial concept match for {sk}; add concrete verification/failure-handling detail."
            else:
                score = 25.0
                feedback = f"Response lacked expected technical concepts for {sk}."

        passed = score >= 60.0
        resulting_status = SkillStatus.ASSESSED if passed else SkillStatus.CONFIRMED_GAP

        results.append(
            SkillAssessmentResult(
                question_id=resp.question_id,
                skill=sk,
                score=round(score, 1),
                passed=passed,
                resulting_status=resulting_status,
                feedback=feedback,
            )
        )

        # Update Career Twin entry
        new_entry = ExtractedSkill(
            canonical_skill=sk,
            raw_mentions=[sk],
            evidence_status=resulting_status,
            evidence_source=EvidenceSource.assessment,
            evidence_description=f"Practical assessment {assessment_id}: score {score:.1f}/100 — {feedback}",
            proficiency_level="intermediate" if passed else None,
            extraction_confidence=0.98 if passed else 0.95,
            verification_status=VerificationStatus.verified if passed else VerificationStatus.confirmed_gap,
            is_hypothetical=False,
        )
        k = sk.lower()
        if k in skill_idx:
            updated_twin.skills[skill_idx[k]] = new_entry
        else:
            skill_idx[k] = len(updated_twin.skills)
            updated_twin.skills.append(new_entry)

        updated_twin.assessment_history.append(
            AssessmentHistoryItem(
                assessment_id=assessment_id,
                skill=sk,
                score=round(score, 1),
                passed=passed,
                resulting_status=resulting_status,
                feedback=feedback,
            )
        )

    updated_twin.updated_at = datetime.now(timezone.utc).isoformat()
    return (
        AssessmentEvaluateResponse(
            assessment_id=assessment_id,
            student_id=twin.student_id,
            results=results,
            updated_twin=updated_twin,
        ),
        updated_twin,
    )
