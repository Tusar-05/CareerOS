"""Unit tests for CareerLM (ml/careerlm/) matching ML_INTERFACE.md."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "ml"))

from careerlm import (  # noqa: E402
    CareerLMClient,
    SkillStatus,
    VerificationStatus,
)


def test_skill_normalization_aliases():
    client = CareerLMClient(provider="rule_fallback")
    res = client.normalize_skills(["py", "k8s", "reactjs", "golang", "unknown_xyz_skill"])
    assert res[0].canonical_skill == "Python" and res[0].matched is True
    assert res[1].canonical_skill == "Kubernetes" and res[1].matched is True
    assert res[2].canonical_skill == "React" and res[2].matched is True
    assert res[3].canonical_skill == "Go" and res[3].matched is True
    assert res[4].matched is False and res[4].canonical_skill is None


def test_project_and_self_report_status_separation():
    client = CareerLMClient(provider="rule_fallback")
    out = client.parse_profile(
        {
            "skills": "Python|Docker|Kubernetes",
            "projects": "Built a REST API in Python with FastAPI",
            "certifications": "AWS Solutions Architect — In progress",
        }
    )
    by_skill = {s.canonical_skill: s for s in out.extracted_skills}
    assert by_skill["Python"].evidence_status == SkillStatus.DEMONSTRATED
    assert by_skill["Python"].verification_status == VerificationStatus.verified
    assert by_skill["FastAPI"].evidence_status == SkillStatus.DEMONSTRATED
    assert by_skill["Docker"].evidence_status == SkillStatus.SELF_REPORTED
    assert by_skill["Docker"].verification_status == VerificationStatus.unverified
    assert by_skill["AWS"].evidence_status == SkillStatus.UNVERIFIED
    assert any("in progress" in a.lower() for a in out.ambiguities)


def test_explicit_gap_vs_unmentioned_unknown():
    client = CareerLMClient(provider="rule_fallback")
    out = client.parse_profile("I built a Python script, and I have no experience with Docker or Kubernetes.")
    by_skill = {s.canonical_skill: s for s in out.extracted_skills}
    assert by_skill["Python"].evidence_status == SkillStatus.DEMONSTRATED
    assert by_skill["Docker"].evidence_status == SkillStatus.CONFIRMED_GAP
    assert by_skill["Kubernetes"].evidence_status == SkillStatus.CONFIRMED_GAP
    # Unmentioned skills (e.g. Terraform) are not emitted as CONFIRMED_GAP
    assert "Terraform" not in by_skill


def test_contradictory_expert_claim_flagged():
    client = CareerLMClient(provider="rule_fallback")
    out = client.parse_profile({"skills": "Machine Learning|PyTorch", "raw_text": "I am an expert in AI."})
    assert any("contradictory" in a.lower() for a in out.ambiguities)


def test_grounded_explanation():
    client = CareerLMClient(provider="rule_fallback")
    expl = client.explain_recommendation(
        {
            "role_title": "Backend Developer",
            "compatibility_score": 82.5,
            "evidence_coverage": 50.0,
            "confidence_score": 45.0,
            "matched_required": ["Python", "FastAPI"],
            "unknown_skills": ["Docker"],
            "confirmed_gaps": [],
        }
    )
    assert "82.5%" in expl.summary
    assert "not a hiring probability" in expl.summary.lower()
    assert any("Docker" in lim for lim in expl.limitations)


def test_openai_compatible_provider_anti_hallucination(monkeypatch):
    from careerlm.providers import OpenAICompatibleProvider

    class _FakeResp:
        def __init__(self, content: str):
            self._content = content

        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": self._content}}]}

    # Simulate LLM returning one grounded skill + one hallucinated skill ("Rust") not in input
    fake_json = (
        '{"extracted_skills": ['
        '{"canonical_skill": "FastAPI", "raw_mentions": ["FastAPI"], "evidence_status": "DEMONSTRATED", "evidence_source": "project", "evidence_description": "Built FastAPI service", "proficiency_level": "intermediate", "extraction_confidence": 0.9},'
        '{"canonical_skill": "Rust", "raw_mentions": ["Rust"], "evidence_status": "DEMONSTRATED", "evidence_source": "project", "evidence_description": "Hallucinated", "proficiency_level": "advanced", "extraction_confidence": 0.9}'
        '], "normalization_notes": [], "ambiguities": []}'
    )
    monkeypatch.setattr("requests.post", lambda *a, **kw: _FakeResp(fake_json))

    provider = OpenAICompatibleProvider("http://127.0.0.1:1234/v1", "lm-studio", "meta-llama-3.1-8b-instruct")
    out, ok = provider.parse_profile("Built a FastAPI backend.")
    assert ok is True
    assert out.provider_used == "openai_compatible"
    names = {s.canonical_skill for s in out.extracted_skills}
    assert "FastAPI" in names
    assert "Rust" not in names

