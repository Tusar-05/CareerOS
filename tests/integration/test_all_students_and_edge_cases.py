"""Integration tests covering ALL 20 CSV student profiles plus sparse, ambiguous, contradictory, and gap edge cases."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.config import Settings  # noqa: E402
from backend.app.main import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CAREERLM_PROVIDER", "rule_fallback")
    import careerlm.client as cl
    cl._CLIENT_SINGLETON = None
    app = create_app(Settings(db_path=tmp_path / "integration.db"))
    with TestClient(app) as c:
        yield c
    cl._CLIENT_SINGLETON = None


def test_every_supplied_student_profile_end_to_end(client: TestClient):
    with (REPO_ROOT / "data" / "student_profiles.csv").open("r", encoding="utf-8") as f:
        student_ids = [r["student_id"].strip() for r in csv.DictReader(f)]
    with (REPO_ROOT / "data" / "learning_resources.csv").open("r", encoding="utf-8") as f:
        valid_res_ids = {r["resource_id"].strip() for r in csv.DictReader(f)}

    assert len(student_ids) == 20
    sweep_results: list[dict] = []

    for sid in student_ids:
        twin_resp = client.get(f"/api/v1/career-twin/{sid}")
        assert twin_resp.status_code == 200, f"Failed career-twin for {sid}"
        twin_data = twin_resp.json()

        match_resp = client.post("/api/v1/career/matches", json={"student_id": sid, "top_k": 5})
        assert match_resp.status_code == 200
        matches = match_resp.json()["matches"]
        assert len(matches) == 5
        top = matches[0]
        assert 0.0 <= top["compatibility_score"] <= 100.0
        assert 0.0 <= top["evidence_coverage"] <= 100.0
        assert 0.0 <= top["confidence_score"] <= 100.0

        gap_resp = client.post("/api/v1/career/gaps", json={"student_id": sid, "role_id": top["role_id"]})
        assert gap_resp.status_code == 200

        rm_resp = client.post("/api/v1/career/roadmap", json={"student_id": sid, "role_id": top["role_id"]})
        assert rm_resp.status_code == 200
        for step in rm_resp.json()["steps"]:
            assert step["resource"]["resource_id"] in valid_res_ids

        ir_resp = client.post("/api/v1/interview/readiness", json={"student_id": sid, "role_id": top["role_id"]})
        assert ir_resp.status_code == 200

        sweep_results.append(
            {
                "student_id": sid,
                "extracted_skills": len(twin_data["career_twin"]["skills"]),
                "top_role": top["role_id"],
                "compatibility_score": top["compatibility_score"],
                "evidence_coverage": top["evidence_coverage"],
                "readiness_tier": ir_resp.json()["readiness_tier"],
            }
        )

    out_path = REPO_ROOT / "evaluation" / "student_sweep_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(sweep_results, indent=2), encoding="utf-8")


def test_incomplete_contradictory_and_explicit_gap_profiles(client: TestClient):
    # 1. Completely empty sparse profile
    s_empty = client.post("/api/v1/students", json={"education": "", "skills": [], "projects": []}).json()["student_id"]
    m_empty = client.post("/api/v1/career/matches", json={"student_id": s_empty, "top_k": 3}).json()["matches"][0]
    assert m_empty["evidence_coverage"] == 0.0
    assert m_empty["compatibility_score"] == 0.0
    assert m_empty["insufficient_evidence_warning"] is True
    assert len(m_empty["confirmed_gaps"]) == 0
    assert len(m_empty["unknown_skills"]) > 0

    # 2. Contradictory claim + explicit gap + in-progress certification
    analyzed = client.post(
        "/api/v1/profile/analyze",
        json={
            "profile": {
                "education": "B.Sc",
                "skills": ["Machine Learning", "PyTorch"],
                "certifications": ["AWS Solutions Architect — In progress"],
                "raw_text": "I am an expert in AI and ML. I have no experience with Docker or SQL.",
            }
        },
    ).json()
    assert any("contradictory" in a.lower() for a in analyzed["ambiguities"])
    assert any("in progress" in a.lower() for a in analyzed["ambiguities"])
    by_sk = {s["canonical_skill"]: s["evidence_status"] for s in analyzed["career_twin"]["skills"]}
    assert by_sk["Docker"] == "CONFIRMED_GAP"
    assert by_sk["SQL"] == "CONFIRMED_GAP"
    assert by_sk["Machine Learning"] == "SELF_REPORTED"
    assert by_sk["AWS"] == "UNVERIFIED"
