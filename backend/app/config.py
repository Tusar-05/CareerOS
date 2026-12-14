"""Application configuration resolved from .env and environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    app_title: str = "CareerOS API"
    app_version: str = "1.0.0"
    contract_version: str = "0.1"
    repo_root: Path = REPO_ROOT
    data_dir: Path = REPO_ROOT / "data"
    db_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("CAREEROS_DB_PATH", str(REPO_ROOT / "backend" / "careeros.db"))
        )
    )
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv(
                "CAREEROS_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if o.strip()
        ]
    )


def get_settings() -> Settings:
    load_dotenv(REPO_ROOT / ".env", override=False)
    db_env = os.getenv("CAREEROS_DB_PATH")
    db_path = Path(db_env) if db_env else (REPO_ROOT / "backend" / "careeros.db")
    if not db_path.is_absolute():
        db_path = REPO_ROOT / db_path
    return Settings(db_path=db_path)
