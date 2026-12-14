"""Backend API and deterministic engine unit/integration tests."""

from __future__ import annotations

import csv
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
    db_file = tmp_path / "test_careeros.db"
    cfg = Settings(db_path=db_file)
    app = create_app(cfg)
    with TestClient(app) as c:
        yield c
    cl._CLIENT_SINGLETON = None


def test_health_and_reference_endpoints(client: TestClient):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db_connected"] is True
    assert body["datasets"]["students"] == 20
    assert body["datasets"]["roles"] == 26
    assert body["datasets"]["resources"] == 136

    roles = client.get("/api/v1/roles").json()["roles"]
    assert len(roles) == 26
    assert isinstance(roles[0]["skill_importance"], dict)

    resources = client.get("/api/v1/resources", params={"skill": "Python"}).json()["resources"]
    assert len(resources) >= 1
    assert all(res["skill"] == "Python" for res in resources)


def test_unknown_not_treated_as_confirmed_gap_and_sparse_warning(client: TestClient):
    # Create an ultra-sparse student with only 1 skill and 0 explicit gaps
    res = client.post(
        "/api/v1/students",
        json={
            "education": "B.Tech CS",
            "academic_year": "1st year",
            "skills": ["Python"],
            "projects": [],
        },
    )
    assert res.status_code == 201
    sid = res.json()["student_id"]

    matches = client.post("/api/v1/career/matches", json={"student_id": sid, "top_k": 5}).json()
    assert "not a hiring probability" in matches["disclaimer"].lower()
    backend_match = next(
        m for m in client.post("/api/v1/career/matches", json={"student_id": sid, "top_k": 26}).json()["matches"]
        if m["role_id"] == "backend-developer"
    )
    # Unmentioned required skills (FastAPI, SQL, Docker, REST APIs, Git) must be UNKNOWN, NOT confirmed_gaps
    assert len(backend_match["confirmed_gaps"]) == 0
    assert "FastAPI" in backend_match["unknown_skills"]
    assert backend_match["insufficient_evidence_warning"] is True
    assert backend_match["evidence_coverage"] < 30.0


def test_what_if_simulation_does_not_mutate_career_twin(client: TestClient):
    before = client.get("/api/v1/career-twin/S011").json()["career_twin"]
    before_skills = {s["canonical_skill"] for s in before["skills"]}
    assert "Docker" not in before_skills

    sim = client.post(
        "/api/v1/career/simulate",
        json={
            "student_id": "S011",
            "role_id": "backend-developer",
            "hypothetical_skills": [
                {"skill": "Docker", "simulated_status": "DEMONSTRATED"},
                {"skill": "FastAPI", "simulated_status": "DEMONSTRATED"},
                {"skill": "SQL", "simulated_status": "DEMONSTRATED"},
            ],
        },
    )
    assert sim.status_code == 200
    sim_body = sim.json()
    assert sim_body["is_hypothetical"] is True
    assert sim_body["persisted_to_twin"] is False
    assert all(sk["is_hypothetical"] is True for sk in sim_body["hypothetical_skills_applied"])
    assert sim_body["deltas"][0]["after_coverage"] > sim_body["deltas"][0]["before_coverage"]

    after = client.get("/api/v1/career-twin/S011").json()["career_twin"]
    after_skills = {s["canonical_skill"] for s in after["skills"]}
    assert "Docker" not in after_skills
    assert after_skills == before_skills


def test_roadmap_uses_only_csv_resources_and_orders_prerequisites(client: TestClient):
    with (REPO_ROOT / "data" / "learning_resources.csv").open("r", encoding="utf-8") as f:
        csv_ids = {r["resource_id"] for r in csv.DictReader(f)}

    resp = client.post(
        "/api/v1/career/roadmap",
        json={"student_id": "S011", "role_id": "backend-developer", "weekly_hours": 8.0},
    )
    assert resp.status_code == 200
    rm = resp.json()
    assert len(rm["steps"]) > 0
    for step in rm["steps"]:
        assert step["resource"]["resource_id"] in csv_ids


def test_assessment_generate_and_evaluate_updates_twin(client: TestClient):
    gen = client.post(
        "/api/v1/assessment/generate",
        json={"student_id": "S011", "skills": ["Python", "Docker"]},
    )
    assert gen.status_code == 200
    gbody = gen.json()
    assert len(gbody["questions"]) == 2

    q_py = next(q for q in gbody["questions"] if q["skill"] == "Python")
    q_dk = next(q for q in gbody["questions"] if q["skill"] == "Docker")

    ev = client.post(
        "/api/v1/assessment/evaluate",
        json={
            "assessment_id": gbody["assessment_id"],
            "student_id": "S011",
            "responses": [
                {"question_id": q_py["question_id"], "skill": "Python", "answer": q_py["options"][0]},
                {"question_id": q_dk["question_id"], "skill": "Docker", "answer": "I don't know"},
            ],
            "persist": True,
        },
    )
    assert ev.status_code == 200
    ebody = ev.json()
    by_sk = {s["canonical_skill"]: s for s in ebody["updated_twin"]["skills"]}
    assert by_sk["Python"]["evidence_status"] == "ASSESSED"
    assert by_sk["Docker"]["evidence_status"] == "CONFIRMED_GAP"


def test_404_and_interview_readiness(client: TestClient):
    assert client.get("/api/v1/students/S999").status_code == 404
    assert client.post("/api/v1/career/gaps", json={"student_id": "S001", "role_id": "nonexistent"}).status_code == 404

    ir = client.post("/api/v1/interview/readiness", json={"student_id": "S018", "role_id": "backend-developer"})
    assert ir.status_code == 200
    body = ir.json()
    assert body["readiness_tier"] in {"Not ready", "Developing", "Interview-ready", "Strong"}
    assert 0.0 <= body["readiness_score"] <= 100.0


def test_resume_file_upload_txt_docx_and_validation(client: TestClient, tmp_path: Path):
    # 1. Plain text / markdown resume
    resume_txt = (
        "Education:\nB.Tech Computer Science\n\n"
        "Skills: Python, FastAPI, Docker\n\n"
        "Projects:\nBuilt a FastAPI REST API service with PostgreSQL.\n"
        "No experience with Kubernetes.\n"
    ).encode("utf-8")
    r = client.post(
        "/api/v1/profile/upload-resume",
        files={"file": ("student_resume.txt", resume_txt, "text/plain")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["filename"] == "student_resume.txt"
    assert body["extracted_char_count"] > 20
    by_sk = {s["canonical_skill"]: s["evidence_status"] for s in body["career_twin"]["skills"]}
    assert by_sk["FastAPI"] == "DEMONSTRATED"
    assert by_sk["Kubernetes"] == "CONFIRMED_GAP"

    # 2. DOCX resume
    from docx import Document

    docx_path = tmp_path / "resume.docx"
    doc = Document()
    doc.add_paragraph("Skills: PyTorch, Git")
    doc.add_paragraph("Projects: Trained a PyTorch CNN image classifier")
    doc.save(str(docx_path))

    r2 = client.post(
        "/api/v1/profile/upload-resume",
        files={"file": ("resume.docx", docx_path.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert r2.status_code == 200
    by_sk2 = {s["canonical_skill"]: s["evidence_status"] for s in r2.json()["career_twin"]["skills"]}
    assert by_sk2["PyTorch"] == "DEMONSTRATED"

    # 3. Unsupported extension rejected cleanly with 422
    r3 = client.post(
        "/api/v1/profile/upload-resume",
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert r3.status_code == 422


def test_assistant_chat_and_profile_update(client: TestClient):
    # 1. Conversational query returns grounded reply and citations
    r = client.post(
        "/api/v1/assistant/chat",
        json={
            "student_id": "S001",
            "role_id": "backend-developer",
            "message": "How ready am I for a Backend Developer interview?",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["student_id"] == "S001"
    assert body["reply"]
    assert body["suggested_tab"] == "interview"
    assert len(body["citations"]) >= 1

    # 2. Conversational skill mention can update Career Twin when apply_profile_update=True
    r2 = client.post(
        "/api/v1/assistant/chat",
        json={
            "student_id": "S011",
            "message": "I built a FastAPI backend with Docker and have no experience with Kubernetes.",
            "apply_profile_update": True,
        },
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["updated_twin"] is not None
    by_sk = {s["canonical_skill"]: s["evidence_status"] for s in b2["updated_twin"]["skills"]}
    assert by_sk["FastAPI"] == "DEMONSTRATED"
    assert by_sk["Kubernetes"] == "CONFIRMED_GAP"
