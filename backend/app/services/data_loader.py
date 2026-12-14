"""CSV and skill taxonomy loader reading from repo root data/."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from ..config import REPO_ROOT
from ..schemas.api import JobRole, LearningResource, StudentProfile


def _split_pipe(val: str | None) -> list[str]:
    if not val:
        return []
    return [p.strip() for p in str(val).split("|") if p.strip()]


def _parse_skill_importance(raw: str | None, required: list[str], preferred: list[str]) -> dict[str, float]:
    weights: dict[str, float] = {}
    for pair in _split_pipe(raw):
        if ":" in pair:
            sk, wt = pair.rsplit(":", 1)
            try:
                weights[sk.strip()] = float(wt.strip())
            except ValueError:
                weights[sk.strip()] = 0.8
    for sk in required:
        weights.setdefault(sk, 1.0)
    for sk in preferred:
        weights.setdefault(sk, 0.5)
    return weights


@dataclass
class LoadedDatasets:
    students: list[StudentProfile]
    roles: list[JobRole]
    resources: list[LearningResource]
    taxonomy: dict


def load_all_datasets(data_dir: Path | None = None) -> LoadedDatasets:
    d_dir = data_dir or (REPO_ROOT / "data")

    students: list[StudentProfile] = []
    with (d_dir / "student_profiles.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            students.append(
                StudentProfile(
                    student_id=row["student_id"].strip(),
                    education=(row.get("education") or "").strip(),
                    academic_year=(row.get("academic_year") or "").strip(),
                    degree=(row.get("degree") or "").strip(),
                    skills=_split_pipe(row.get("skills")),
                    projects=_split_pipe(row.get("projects")),
                    certifications=_split_pipe(row.get("certifications")),
                    experience=_split_pipe(row.get("experience")),
                    career_interests=_split_pipe(row.get("career_interests")),
                    learning_preferences=_split_pipe(row.get("learning_preferences")),
                )
            )

    roles: list[JobRole] = []
    with (d_dir / "job_roles.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            req = _split_pipe(row.get("required_skills"))
            pref = _split_pipe(row.get("preferred_skills"))
            imp = _parse_skill_importance(row.get("skill_importance"), req, pref)
            roles.append(
                JobRole(
                    role_id=row["role_id"].strip(),
                    role_title=row["role_title"].strip(),
                    role_description=(row.get("role_description") or "").strip(),
                    required_skills=req,
                    preferred_skills=pref,
                    skill_importance=imp,
                    experience_expectations=(row.get("experience_expectations") or "").strip(),
                    career_category=(row.get("career_category") or "").strip(),
                )
            )

    resources: list[LearningResource] = []
    with (d_dir / "learning_resources.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            try:
                hours = float(row.get("estimated_hours") or 1.0)
            except ValueError:
                hours = 1.0
            resources.append(
                LearningResource(
                    resource_id=row["resource_id"].strip(),
                    resource_title=row["resource_title"].strip(),
                    skill=row["skill"].strip(),
                    difficulty_level=(row.get("difficulty_level") or "Beginner").strip(),
                    prerequisites=_split_pipe(row.get("prerequisites")),
                    resource_type=(row.get("resource_type") or "Documentation").strip(),
                    estimated_hours=hours,
                    resource_url=(row.get("resource_url") or "").strip(),
                    learning_outcome=(row.get("learning_outcome") or "").strip(),
                )
            )

    with (d_dir / "skill_taxonomy.json").open("r", encoding="utf-8") as f:
        taxonomy = json.load(f)

    return LoadedDatasets(students=students, roles=roles, resources=resources, taxonomy=taxonomy)
