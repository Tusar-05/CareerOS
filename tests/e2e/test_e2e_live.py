"""Pytest live E2E test spawning Uvicorn and verifying HTTP endpoints + built frontend bundle."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.qa.run_e2e_live import run_live_e2e  # noqa: E402


def test_live_uvicorn_and_frontend_bundle():
    run_live_e2e()
