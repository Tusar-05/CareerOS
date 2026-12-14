"""Shared application state container for FastAPI routes."""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings, get_settings
from .db import init_db
from .repositories.twin_repo import TwinRepository
from .schemas.api import CareerTwin, JobRole, LearningResource, StudentProfile
from .services.data_loader import load_all_datasets
from .services.graph_twin_service import build_twin_from_profile


@dataclass
class AppState:
    settings: Settings
    repo: TwinRepository
    roles: list[JobRole]
    resources: list[LearningResource]
    roles_by_id: dict[str, JobRole]
    csv_student_count: int

    def get_or_build_twin(self, student_id: str) -> tuple[StudentProfile, CareerTwin] | None:
        student = self.repo.get_student(student_id)
        if student is None:
            return None
        twin = self.repo.get_twin(student_id)
        if twin is None:
            twin, _, _ = build_twin_from_profile(student)
            twin = self.repo.save_twin(twin)
        return student, twin


def create_app_state(settings: Settings | None = None) -> AppState:
    cfg = settings or get_settings()
    init_db(cfg.db_path)
    repo = TwinRepository(cfg.db_path)
    datasets = load_all_datasets(cfg.data_dir)
    repo.seed_students(datasets.students)
    return AppState(
        settings=cfg,
        repo=repo,
        roles=datasets.roles,
        resources=datasets.resources,
        roles_by_id={r.role_id: r for r in datasets.roles},
        csv_student_count=len(datasets.students),
    )
