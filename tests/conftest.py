"""Pytest configuration for CareerOS test suite."""

import sys
from pathlib import Path

# Add project root to path
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pytest


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def data_dir(repo_root: Path) -> Path:
    return repo_root / "data"


@pytest.fixture(scope="session")
def student_profiles(data_dir: Path):
    """Load all student profiles as list of dicts."""
    import csv
    with (data_dir / "student_profiles.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="session")
def job_roles(data_dir: Path):
    """Load all job roles as list of dicts."""
    import csv
    with (data_dir / "job_roles.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="session")
def learning_resources(data_dir: Path):
    """Load all learning resources as list of dicts."""
    import csv
    with (data_dir / "learning_resources.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="session")
def skill_taxonomy(data_dir: Path):
    """Load skill taxonomy."""
    import json
    with (data_dir / "skill_taxonomy.json").open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def canonical_skills(skill_taxonomy: dict) -> set[str]:
    """Set of all canonical skill names."""
    return {s["name"] for s in skill_taxonomy["skills"]}


@pytest.fixture(scope="session")
def skill_aliases(skill_taxonomy: dict) -> dict[str, str]:
    """Map from alias (lowercase) to canonical skill name."""
    alias_map = {}
    for skill in skill_taxonomy["skills"]:
        canonical = skill["name"]
        alias_map[canonical.lower()] = canonical
        for alias in skill.get("aliases", []):
            alias_map[alias.lower()] = canonical
    return alias_map


def resolve_skill(raw: str, aliases: dict[str, str]) -> str | None:
    """Resolve a raw skill string to canonical name via taxonomy."""
    return aliases.get(raw.strip().lower())


@pytest.fixture
def skill_resolver(skill_aliases: dict[str, str]):
    """Fixture providing a skill resolver function."""
    return lambda raw: resolve_skill(raw, skill_aliases)

