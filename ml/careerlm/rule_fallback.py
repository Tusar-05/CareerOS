"""Deterministic, taxonomy-driven CareerLM rule fallback engine."""

from __future__ import annotations

import re
from typing import Any

from .schemas import (
    EvidenceSource,
    ExtractedSkill,
    GroundedExplanation,
    NormalizedSkill,
    ProfileParseOutput,
    ProjectSkillEvidence,
    SkillStatus,
    status_to_verification,
)
from .taxonomy import SkillTaxonomy, get_taxonomy

_STATUS_RANK: dict[SkillStatus, int] = {
    SkillStatus.ASSESSED: 6,
    SkillStatus.DEMONSTRATED: 5,
    SkillStatus.CERTIFIED: 4,
    SkillStatus.SELF_REPORTED: 3,
    SkillStatus.UNVERIFIED: 2,
    SkillStatus.UNKNOWN: 1,
    SkillStatus.CONFIRMED_GAP: 0,
}

_NEGATION_CLAUSE_RE = re.compile(
    r"(\b(?:have\s+no\s+experience\s+(?:with|in)|no\s+experience\s+(?:with|in)|never\s+(?:used|worked\s+with|learned)|"
    r"don'?t\s+know|do\s+not\s+know|not\s+familiar\s+with|no\s+knowledge\s+of|lack(?:ing)?\s+(?:experience\s+in|knowledge\s+of)?|"
    r"haven'?t\s+(?:used|learned)|weak\s+(?:in|at)|unfamiliar\s+with)\b[^.,;\n]*)",
    re.IGNORECASE,
)

_ADVANCED_CUES = re.compile(
    r"\b(architected|production|deployed|fine-tuned|finetuned|microservic|distributed|9\d%|roc-auc|grpc|pipeline|ci/cd|slas?|custom)\b",
    re.IGNORECASE,
)
_BEGINNER_CUES = re.compile(
    r"\b(simple|basic|todo|calculator|intro|hello\s+world|tutorial|starter|vanilla)\b",
    re.IGNORECASE,
)
_EXPERT_CLAIM_RE = re.compile(r"\b(expert|mastery|master|senior|guru|proficient\s+in\s+all)\b", re.IGNORECASE)


def _split_pipe_or_comma(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    text = str(value).strip()
    if not text:
        return []
    if "|" in text:
        return [part.strip() for part in text.split("|") if part.strip()]
    return [part.strip() for part in text.split(",") if part.strip()]


def _infer_proficiency(text: str) -> str | None:
    if _ADVANCED_CUES.search(text):
        return "advanced"
    if _BEGINNER_CUES.search(text):
        return "beginner"
    if len(text.strip()) > 12:
        return "intermediate"
    return None


def _extract_negated_skills(text: str, taxonomy: SkillTaxonomy) -> tuple[dict[str, str], str]:
    """Extract skills explicitly negated in text and return (negated_skill -> quote, cleaned_text)."""
    negated: dict[str, str] = {}
    if not text:
        return negated, ""

    cleaned = text
    for match in _NEGATION_CLAUSE_RE.finditer(text):
        clause = match.group(1).strip()
        found = taxonomy.find_mentions_in_text(clause)
        if not found:
            # Handle trailing negation like "Docker — never used"
            prefix_start = max(0, match.start() - 40)
            prefix = text[prefix_start : match.end()].split("\n")[-1].strip()
            found = taxonomy.find_mentions_in_text(prefix)
            if found:
                clause = prefix
        for cname, _span in found:
            negated[cname] = clause
        cleaned = cleaned.replace(clause, " ")
    return negated, cleaned


class RuleFallbackEngine:
    """Deterministic CareerLM extractor and explainer used directly or as fallback."""

    def __init__(self, taxonomy: SkillTaxonomy | None = None) -> None:
        self.taxonomy = taxonomy or get_taxonomy()

    def normalize_skills(self, raw_skills: list[str]) -> list[NormalizedSkill]:
        return [self.taxonomy.normalize_one(item) for item in raw_skills]

    def extract_project_evidence(self, project_text: str) -> list[ProjectSkillEvidence]:
        negated, positive_text = _extract_negated_skills(project_text, self.taxonomy)
        evidences: list[ProjectSkillEvidence] = []
        seen: set[str] = set()

        for cname, span in self.taxonomy.find_mentions_in_text(positive_text):
            seen.add(cname)
            evidences.append(
                ProjectSkillEvidence(
                    canonical_skill=cname,
                    evidence_description=f"Demonstrated in project ({span}): {project_text.strip()[:220]}",
                    evidence_status=SkillStatus.DEMONSTRATED,
                    proficiency_level=_infer_proficiency(project_text),
                    extraction_confidence=0.9,
                )
            )

        for cname, clause in negated.items():
            if cname in seen:
                continue
            evidences.append(
                ProjectSkillEvidence(
                    canonical_skill=cname,
                    evidence_description=f"Explicit gap statement: \"{clause}\"",
                    evidence_status=SkillStatus.CONFIRMED_GAP,
                    proficiency_level=None,
                    extraction_confidence=0.92,
                )
            )
        return evidences

    def parse_profile(self, text_or_fields: str | dict[str, Any]) -> ProfileParseOutput:
        if isinstance(text_or_fields, str):
            fields: dict[str, Any] = {"raw_text": text_or_fields}
        else:
            fields = dict(text_or_fields or {})

        collected: dict[str, ExtractedSkill] = {}
        normalization_notes: list[str] = []
        ambiguities: list[str] = []
        explicit_gaps: dict[str, str] = {}

        def _register_skill(
            canonical: str,
            raw_mention: str,
            status: SkillStatus,
            source: EvidenceSource,
            description: str,
            proficiency: str | None,
            confidence: float,
        ) -> None:
            existing = collected.get(canonical)
            if existing is None:
                collected[canonical] = ExtractedSkill(
                    canonical_skill=canonical,
                    raw_mentions=[raw_mention] if raw_mention else [canonical],
                    evidence_status=status,
                    evidence_source=source,
                    evidence_description=description,
                    proficiency_level=proficiency,
                    extraction_confidence=round(confidence, 3),
                    verification_status=status_to_verification(status),
                    is_hypothetical=False,
                )
                return

            if raw_mention and raw_mention not in existing.raw_mentions:
                existing.raw_mentions.append(raw_mention)

            # Positive evidence wins over CONFIRMED_GAP per ML_INTERFACE.md §1
            if existing.evidence_status == SkillStatus.CONFIRMED_GAP and status != SkillStatus.CONFIRMED_GAP:
                existing.evidence_status = status
                existing.evidence_source = source
                existing.evidence_description = description
                existing.proficiency_level = proficiency
                existing.extraction_confidence = round(confidence, 3)
                existing.verification_status = status_to_verification(status)
                return

            if _STATUS_RANK[status] > _STATUS_RANK[existing.evidence_status]:
                existing.evidence_status = status
                existing.evidence_source = source
                existing.evidence_description = description
                existing.proficiency_level = proficiency or existing.proficiency_level
                existing.extraction_confidence = round(max(existing.extraction_confidence, confidence), 3)
                existing.verification_status = status_to_verification(status)

        # 1. Projects -> DEMONSTRATED
        projects = _split_pipe_or_comma(fields.get("projects"))
        for proj in projects:
            negated, pos_proj = _extract_negated_skills(proj, self.taxonomy)
            for cname, quote in negated.items():
                explicit_gaps.setdefault(cname, quote)
            for cname, span in self.taxonomy.find_mentions_in_text(pos_proj):
                _register_skill(
                    canonical=cname,
                    raw_mention=span,
                    status=SkillStatus.DEMONSTRATED,
                    source=EvidenceSource.project,
                    description=f"Demonstrated in project: \"{proj}\"",
                    proficiency=_infer_proficiency(proj),
                    confidence=0.92,
                )

        # 2. Experience -> DEMONSTRATED
        experiences = _split_pipe_or_comma(fields.get("experience"))
        for exp in experiences:
            negated, pos_exp = _extract_negated_skills(exp, self.taxonomy)
            for cname, quote in negated.items():
                explicit_gaps.setdefault(cname, quote)
            for cname, span in self.taxonomy.find_mentions_in_text(pos_exp):
                _register_skill(
                    canonical=cname,
                    raw_mention=span,
                    status=SkillStatus.DEMONSTRATED,
                    source=EvidenceSource.experience,
                    description=f"Demonstrated in experience: \"{exp}\"",
                    proficiency=_infer_proficiency(exp),
                    confidence=0.90,
                )

        # 3. Certifications -> CERTIFIED (or UNVERIFIED if explicitly "in progress")
        certs = _split_pipe_or_comma(fields.get("certifications"))
        for cert in certs:
            is_in_progress = bool(re.search(r"\b(in\s*progress|pursuing|enrolled|planned|ongoing)\b", cert, re.IGNORECASE))
            mentions = self.taxonomy.find_mentions_in_text(cert)
            if is_in_progress:
                ambiguities.append(f"Certification in progress (not yet verified as completed): \"{cert}\"")
            for cname, span in mentions:
                _register_skill(
                    canonical=cname,
                    raw_mention=span,
                    status=SkillStatus.UNVERIFIED if is_in_progress else SkillStatus.CERTIFIED,
                    source=EvidenceSource.certificate,
                    description=(
                        f"Certification in progress: \"{cert}\""
                        if is_in_progress
                        else f"Supported by certification: \"{cert}\""
                    ),
                    proficiency="intermediate" if not is_in_progress else None,
                    confidence=0.65 if is_in_progress else 0.85,
                )

        # 4. Self-reported skills list
        raw_skills = _split_pipe_or_comma(fields.get("skills"))
        self_reported_only: list[str] = []
        for raw_sk in raw_skills:
            negated, pos_sk = _extract_negated_skills(raw_sk, self.taxonomy)
            for cname, quote in negated.items():
                explicit_gaps.setdefault(cname, quote)
            if not pos_sk.strip():
                continue
            norm = self.taxonomy.normalize_one(pos_sk)
            normalization_notes.extend(norm.notes)
            if norm.matched and norm.canonical_skill:
                cname = norm.canonical_skill
                if cname not in collected:
                    self_reported_only.append(cname)
                _register_skill(
                    canonical=cname,
                    raw_mention=raw_sk,
                    status=SkillStatus.SELF_REPORTED,
                    source=EvidenceSource.self_report,
                    description=f"Self-reported in profile skills list as \"{raw_sk}\" without independent project/assessment proof.",
                    proficiency=None,
                    confidence=round(min(norm.extraction_confidence, 0.78), 3),
                )
            else:
                ambiguities.append(f"Unrecognized skill token in self-reported skills: \"{raw_sk}\"")

        # 5. Free-text / raw_text / education / career_interests fallback & negation scanning
        raw_text = str(fields.get("raw_text") or "").strip()
        if raw_text:
            negated, pos_raw = _extract_negated_skills(raw_text, self.taxonomy)
            for cname, quote in negated.items():
                explicit_gaps.setdefault(cname, quote)

            # Check sentence-by-sentence in raw_text to assign DEMONSTRATED if project/work verb present, else SELF_REPORTED
            sentences = [s.strip() for s in re.split(r"[.\n;]+", pos_raw) if s.strip()]
            for sent in sentences:
                is_in_progress = bool(re.search(r"\b(in\s*progress|pursuing|enrolled|planned|ongoing)\b", sent, re.IGNORECASE))
                has_practical_context = bool(
                    re.search(r"\b(built|developed|created|implemented|deployed|designed|trained|intern|project|worked|managed|led)\b", sent, re.IGNORECASE)
                )
                has_cert_context = bool(re.search(r"\b(certified|certificate|certification|course|completed|coursera|udemy|aws\s+certified)\b", sent, re.IGNORECASE))
                for cname, span in self.taxonomy.find_mentions_in_text(sent):
                    if has_practical_context and not is_in_progress:
                        _register_skill(
                            canonical=cname,
                            raw_mention=span,
                            status=SkillStatus.DEMONSTRATED,
                            source=EvidenceSource.project,
                            description=f"Demonstrated in profile narrative: \"{sent[:220]}\"",
                            proficiency=_infer_proficiency(sent),
                            confidence=0.86,
                        )
                    elif has_cert_context or is_in_progress:
                        if is_in_progress:
                            ambiguities.append(f"Certification/course in progress (unverified): \"{sent[:180]}\"")
                        _register_skill(
                            canonical=cname,
                            raw_mention=span,
                            status=SkillStatus.UNVERIFIED if is_in_progress else SkillStatus.CERTIFIED,
                            source=EvidenceSource.certificate,
                            description=(
                                f"Certification/course in progress: \"{sent[:220]}\""
                                if is_in_progress
                                else f"Mentioned with certification/course context: \"{sent[:220]}\""
                            ),
                            proficiency=None,
                            confidence=0.65 if is_in_progress else 0.80,
                        )
                    else:
                        if cname not in collected:
                            self_reported_only.append(cname)
                        _register_skill(
                            canonical=cname,
                            raw_mention=span,
                            status=SkillStatus.SELF_REPORTED,
                            source=EvidenceSource.self_report,
                            description=f"Mentioned in profile text without practical project evidence: \"{sent[:220]}\"",
                            proficiency=None,
                            confidence=0.72,
                        )

        # 6. Register explicit gaps where no positive evidence was found
        for cname, quote in explicit_gaps.items():
            if cname not in collected:
                _register_skill(
                    canonical=cname,
                    raw_mention=cname,
                    status=SkillStatus.CONFIRMED_GAP,
                    source=EvidenceSource.self_report,
                    description=f"Explicitly reported gap in profile: \"{quote}\"",
                    proficiency=None,
                    confidence=0.92,
                )

        # 7. Ambiguity & contradiction checks
        combined_text = " ".join(
            str(fields.get(k) or "") for k in ("skills", "projects", "experience", "certifications", "raw_text", "education")
        )
        if _EXPERT_CLAIM_RE.search(combined_text) and not projects and not experiences:
            ambiguities.append(
                "Contradictory claim detected: profile asserts expert/senior proficiency but provides no supporting projects or work experience."
            )
        if self_reported_only:
            ambiguities.append(
                f"Self-reported skills lacking independent project/assessment evidence: {', '.join(sorted(set(self_reported_only)))}."
            )
        verified_count = sum(1 for s in collected.values() if s.verification_status.value == "verified")
        if len(collected) == 0:
            ambiguities.append("Sparse/empty profile: no recognizable canonical skills found; role skills remain UNKNOWN.")
        elif verified_count == 0:
            ambiguities.append("No verified practical or certified evidence yet; all detected skills are self-reported, unverified, or gaps.")

        if not projects and not experiences and not raw_text:
            ambiguities.append("No projects or practical experience supplied; practical proficiency cannot be established.")

        return ProfileParseOutput(
            extracted_skills=sorted(collected.values(), key=lambda s: s.canonical_skill),
            normalization_notes=sorted(set(normalization_notes)),
            ambiguities=ambiguities,
            provider_used="rule_fallback",
        )

    def explain_recommendation(self, facts: dict[str, Any]) -> GroundedExplanation:
        role_title = facts.get("role_title", "Target Role")
        compat = facts.get("compatibility_score", 0.0)
        cov = facts.get("evidence_coverage", 0.0)
        conf = facts.get("confidence_score", 0.0)
        matched_req = facts.get("matched_required", [])
        matched_pref = facts.get("matched_preferred", [])
        unverified = facts.get("unverified_or_self_reported", [])
        unknowns = facts.get("unknown_skills", [])
        gaps = facts.get("confirmed_gaps", [])

        summary = (
            f"{role_title}: {compat:.1f}% evidence-weighted compatibility across {cov:.1f}% known requirement coverage "
            f"(confidence {conf:.1f}%). Compatibility reflects documented fit against known skills, not a hiring probability."
        )
        evidence_points: list[str] = []
        if matched_req:
            evidence_points.append(f"Matched required skills: {', '.join(matched_req)}.")
        if matched_pref:
            evidence_points.append(f"Matched preferred skills: {', '.join(matched_pref)}.")
        if unverified:
            evidence_points.append(f"Skills requiring verification (self-reported/unverified): {', '.join(unverified)}.")

        limitations: list[str] = []
        if unknowns:
            limitations.append(
                f"Unknown skills (not mentioned in profile — NOT penalized as confirmed gaps): {', '.join(unknowns)}."
            )
        if gaps:
            limitations.append(f"Confirmed skill gaps: {', '.join(gaps)}.")
        if cov < 30.0:
            limitations.append(
                f"Insufficient evidence warning: only {cov:.1f}% of role requirements have known evidence; gather assessments or project details."
            )
        if not evidence_points:
            evidence_points.append("No required or preferred skills have confirmed positive evidence yet.")

        return GroundedExplanation(
            summary=summary,
            evidence_points=evidence_points,
            limitations=limitations,
            provider_used="rule_fallback",
        )

    def chat_reply(
        self,
        message: str,
        context: dict[str, Any],
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Deterministic grounded conversational advisor reply used as fallback or in rule_fallback mode."""
        _ = history
        q = (message or "").lower()
        student_id = context.get("student_id", "Student")
        verified = context.get("verified_skills", [])
        unverified = context.get("unverified_skills", [])
        gaps = context.get("confirmed_gaps", [])
        top_role = context.get("focused_role") or {}
        role_title = top_role.get("role_title", "your target role")
        compat = top_role.get("compatibility_score", 0.0)
        cov = top_role.get("evidence_coverage", 0.0)
        matched = top_role.get("matched_required", [])
        unknowns = top_role.get("unknown_skills", [])
        role_gaps = top_role.get("confirmed_gaps", [])
        roadmap = context.get("roadmap_summary") or {}
        readiness = context.get("readiness_summary") or {}

        suggested_tab: str | None = None
        followups = [
            f"What should I learn first for {role_title}?",
            "Which skills do I still need to verify?",
            f"How ready am I for a {role_title} interview?",
        ]

        if any(k in q for k in ("interview", "ready", "prepare", "hiring")):
            r_score = readiness.get("readiness_score", 0.0)
            r_tier = readiness.get("readiness_tier", "Developing")
            topics = readiness.get("likely_interview_topics", [])[:3]
            actions = readiness.get("preparation_actions", [])[:2]
            reply = (
                f"For {role_title}, your current Interview Readiness is {r_score:.1f}/100 ({r_tier}). "
                + (f"Your verified strengths ({', '.join(matched[:4])}) give you a solid base. " if matched else "")
                + (f"Expect interview questions on {', '.join(topics)}. " if topics else "")
                + (f"Recommended next step: {actions[0]}" if actions else "Complete a skill assessment to raise verified readiness.")
            )
            suggested_tab = "interview"
        elif any(k in q for k in ("learn", "roadmap", "study", "plan", "first", "next", "resource", "course")):
            steps = roadmap.get("steps", [])
            hrs = roadmap.get("total_estimated_hours", 0)
            wks = roadmap.get("estimated_weeks", 0)
            if steps:
                first_three = "; ".join(f"{s['skill']} ({s.get('resource_title', 'CSV resource')})" for s in steps[:3])
                reply = (
                    f"Your personalized {role_title} roadmap covers {len(steps)} step(s) (~{hrs} hrs, ~{wks} week(s)). "
                    f"Start with: {first_three}. Each resource comes directly from the curated learning catalog."
                )
            else:
                reply = (
                    f"No additional roadmap steps are needed right now for {role_title} based on your confirmed gaps and unverified skills."
                )
            suggested_tab = "roadmap"
        elif any(k in q for k in ("gap", "missing", "unknown", "unverified", "verify", "weak")):
            parts = []
            if gaps or role_gaps:
                parts.append(f"Confirmed gaps (explicitly lacking): {', '.join(role_gaps or gaps)}.")
            if unverified:
                parts.append(f"Self-reported/unverified skills needing proof or assessment: {', '.join(unverified)}.")
            if unknowns:
                parts.append(
                    f"Unknown areas not yet mentioned (never penalized as gaps): {', '.join(unknowns[:6])}."
                )
            reply = " ".join(parts) if parts else f"You have {len(verified)} verified skills and no confirmed gaps for {role_title}."
            suggested_tab = "gaps" if (gaps or role_gaps or unknowns) else "assessment"
        elif any(k in q for k in ("what if", "what-if", "simulate", "if i learn", "suppose")):
            reply = (
                f"You can test learning new skills safely in the What-If Simulator without altering {student_id}'s Career Twin. "
                f"Adding high-weight skills for {role_title} (such as {', '.join((role_gaps or unknowns)[:3]) or 'Docker or Cloud skills'}) "
                "shows the exact projected compatibility lift before you commit to a study plan."
            )
            suggested_tab = "whatif"
        else:
            reply = (
                f"Hi! Looking at {student_id}'s Career Twin, your strongest match right now is {role_title} at "
                f"{compat:.1f}% compatibility ({cov:.1f}% known requirement coverage). "
                + (f"Verified strengths: {', '.join(verified[:5])}. " if verified else "No verified project skills yet — upload a resume or add a project to boost evidence. ")
                + (f"Priority gaps: {', '.join(role_gaps[:3])}." if role_gaps else "You can verify self-reported skills via a quick Assessment or explore your 3D Evidence Graph.")
            )
            suggested_tab = "recommendations"

        return {
            "reply": reply,
            "suggested_tab": suggested_tab,
            "suggested_followups": followups,
            "provider_used": "rule_fallback",
        }

