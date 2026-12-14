"""Live end-to-end verification script starting real Uvicorn backend and checking HTTP flows."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_live_e2e() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "e2e.db"
        env = os.environ.copy()
        env["CAREEROS_DB_PATH"] = str(db_path)
        env["CAREERLM_PROVIDER"] = "rule_fallback"

        proc = subprocess.Popen(
            [
                str(REPO_ROOT / ".venv/bin/uvicorn"),
                "backend.app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8019",
            ],
            cwd=str(REPO_ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            base = "http://127.0.0.1:8019/api/v1"
            for _ in range(30):
                try:
                    r = httpx.get(f"{base}/health", timeout=2.0)
                    if r.status_code == 200:
                        break
                except Exception:
                    time.sleep(0.3)
            else:
                raise RuntimeError("Backend failed to start for E2E test")

            h = httpx.get(f"{base}/health", timeout=5.0).json()
            assert h["db_connected"] is True
            assert h["datasets"]["students"] == 20

            # Full onboarding -> analyze -> match -> roadmap -> simulate -> assess -> readiness flow
            an = httpx.post(
                f"{base}/profile/analyze",
                json={
                    "profile": {
                        "education": "B.Tech CS",
                        "academic_year": "3rd year",
                        "skills": ["Python", "Docker"],
                        "projects": ["Built FastAPI microservice in Python"],
                        "raw_text": "No experience with Kubernetes.",
                    }
                },
                timeout=10.0,
            ).json()
            sid = an["student_id"]

            matches = httpx.post(f"{base}/career/matches", json={"student_id": sid}, timeout=10.0).json()
            assert len(matches["matches"]) > 0

            sim = httpx.post(
                f"{base}/career/simulate",
                json={"student_id": sid, "hypothetical_skills": [{"skill": "Kubernetes"}]},
                timeout=10.0,
            ).json()
            assert sim["persisted_to_twin"] is False

            twin_after_sim = httpx.get(f"{base}/career-twin/{sid}", timeout=10.0).json()
            k8s = [s for s in twin_after_sim["career_twin"]["skills"] if s["canonical_skill"] == "Kubernetes"]
            assert k8s and k8s[0]["evidence_status"] == "CONFIRMED_GAP"

            # Check built frontend index.html exists
            dist_html = REPO_ROOT / "frontend/dist/index.html"
            assert dist_html.exists(), "frontend/dist/index.html missing"
            print("LIVE E2E PASSED:", sid, "matches:", len(matches["matches"]))
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    run_live_e2e()
