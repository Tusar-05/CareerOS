"""API contract verification tests against ARCHITECTURE.md v1.0 & ML_INTERFACE.md."""

from __future__ import annotations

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
    app = create_app(Settings(db_path=tmp_path / "contract.db"))
    with TestClient(app) as c:
        yield c
    cl._CLIENT_SINGLETON = None


def test_all_16_endpoints_contract_shapes(client: TestClient):
    # 1. Health
    h = client.get("/api/v1/health").json()
    for k in ("status", "app_version", "contract_version", "db_connected", "llm_provider", "llm_model", "finetuned_active", "datasets"):
        assert k in h

    # 2-4. Students CRUD
    assert len(client.get("/api/v1/students").json()["students"]) == 20
    assert client.get("/api/v1/students/S001").json()["student_id"] == "S001"
    created = client.post("/api/v1/students", json={"education": "B.Tech", "skills": ["Python"]})
    assert created.status_code == 201
    new_id = created.json()["student_id"]

    # 5-6. Roles & Resources
    roles = client.get("/api/v1/roles").json()["roles"]
    assert isinstance(roles[0]["skill_importance"], dict)
    assert len(client.get("/api/v1/resources").json()["resources"]) == 136

    # 7-8. Parse & Analyze
    parsed = client.post("/api/v1/profile/parse", json={"raw_text": "Built a FastAPI service. No experience with Docker."}).json()
    assert {s["canonical_skill"]: s["evidence_status"] for s in parsed["extracted_skills"]}["Docker"] == "CONFIRMED_GAP"
    analyzed = client.post("/api/v1/profile/analyze", json={"student_id": new_id}).json()
    assert analyzed["career_twin"]["student_id"] == new_id

    # 9-12. Matches, Gaps, Roadmap, Simulate
    matches = client.post("/api/v1/career/matches", json={"student_id": "S001", "top_k": 5}).json()
    m0 = matches["matches"][0]
    for k in ("compatibility_score", "evidence_coverage", "confidence_score", "overall_rank_score", "score_breakdown", "explanation"):
        assert k in m0
    gaps = client.post("/api/v1/career/gaps", json={"student_id": "S001", "role_id": "backend-developer"}).json()
    assert "requirements" in gaps and "summary" in gaps
    roadmap = client.post("/api/v1/career/roadmap", json={"student_id": "S001", "role_id": "backend-developer"}).json()
    assert "steps" in roadmap and "coverage_limitations" in roadmap
    sim = client.post("/api/v1/career/simulate", json={"student_id": "S001", "hypothetical_skills": [{"skill": "Kubernetes"}]}).json()
    assert sim["is_hypothetical"] is True and sim["persisted_to_twin"] is False

    # 13. Career Twin + Evidence Graph
    twin = client.get("/api/v1/career-twin/S001").json()
    assert "nodes" in twin["evidence_graph"] and "edges" in twin["evidence_graph"]
    for node in twin["evidence_graph"]["nodes"]:
        assert node["type"] in {"student", "project", "certificate", "skill", "experience", "role"}

    # 14-16. Assessment & Interview Readiness
    gen = client.post("/api/v1/assessment/generate", json={"student_id": "S001", "skills": ["Python"]}).json()
    q = gen["questions"][0]
    assert "expected" not in q
    ev = client.post(
        "/api/v1/assessment/evaluate",
        json={"assessment_id": gen["assessment_id"], "student_id": "S001", "responses": [{"question_id": q["question_id"], "skill": q["skill"], "answer": q["options"][0]}]},
    ).json()
    assert ev["results"][0]["resulting_status"] == "ASSESSED"
    ir = client.post("/api/v1/interview/readiness", json={"student_id": "S001", "role_id": "backend-developer"}).json()
    assert ir["readiness_tier"] in {"Not ready", "Developing", "Interview-ready", "Strong"}


def test_cors_and_422_validation(client: TestClient):
    r = client.post("/api/v1/profile/parse", json={})
    assert r.status_code == 422
    opt = client.options(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert opt.headers.get("access-control-allow-origin") == "http://localhost:5173"
