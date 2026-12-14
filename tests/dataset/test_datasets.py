"""Dataset validation tests under tests/dataset/."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.qa.validate_datasets import validate_all  # noqa: E402


def test_all_datasets_and_splits_valid():
    result = validate_all()
    assert result["valid"], f"Dataset validation errors: {result['errors']}"
    assert result["counts"]["students"] >= 20
    assert result["counts"]["roles"] >= 26
    assert result["counts"]["resources"] >= 136
    assert result["counts"]["categories_covered"] >= 11
