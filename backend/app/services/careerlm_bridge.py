"""CareerLM bridge inserting <repo>/ml into sys.path cleanly per ML_INTERFACE.md."""

from __future__ import annotations

import sys
from pathlib import Path

from ..config import REPO_ROOT

_ML_DIR = REPO_ROOT / "ml"
if str(_ML_DIR) not in sys.path:
    sys.path.insert(0, str(_ML_DIR))

try:
    from careerlm import CareerLMClient, get_client
    from careerlm.schemas import (
        EvidenceSource,
        ExtractedSkill,
        GroundedExplanation,
        ProfileParseOutput,
        SkillStatus,
        VerificationStatus,
        status_to_verification,
    )
    _IMPORT_OK = True
except Exception:
    _IMPORT_OK = False


def get_careerlm() -> CareerLMClient:
    """Return process-wide CareerLMClient singleton (graceful fallback if unavailable)."""
    if _IMPORT_OK:
        return get_client()
    raise RuntimeError("CareerLM package failed to import from ml/careerlm.")
