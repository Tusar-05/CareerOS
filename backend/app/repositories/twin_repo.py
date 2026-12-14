"""SQLite repository boundary for students, Career Twins, and assessments."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ..db import get_connection
from ..schemas.api import CareerTwin, StudentProfile


class TwinRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def ping(self) -> bool:
        try:
            with get_connection(self.db_path) as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except Exception:
            return False

    def seed_students(self, students: list[StudentProfile]) -> None:
        with get_connection(self.db_path) as conn:
            for stu in students:
                existing = conn.execute(
                    "SELECT 1 FROM students WHERE student_id = ?", (stu.student_id,)
                ).fetchone()
                if existing is None:
                    conn.execute(
                        "INSERT INTO students (student_id, payload_json) VALUES (?, ?)",
                        (stu.student_id, stu.model_dump_json()),
                    )
            conn.commit()

    def list_students(self) -> list[StudentProfile]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM students ORDER BY student_id ASC"
            ).fetchall()
        return [StudentProfile.model_validate_json(r["payload_json"]) for r in rows]

    def get_student(self, student_id: str) -> StudentProfile | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT payload_json FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
        if row is None:
            return None
        return StudentProfile.model_validate_json(row["payload_json"])

    def upsert_student(self, student: StudentProfile) -> StudentProfile:
        now = datetime.now(timezone.utc).isoformat()
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO students (student_id, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (student.student_id, student.model_dump_json(), now, now),
            )
            conn.commit()
        return student

    def next_student_id(self) -> str:
        with get_connection(self.db_path) as conn:
            rows = conn.execute("SELECT student_id FROM students").fetchall()
        max_num = 0
        for r in rows:
            sid = str(r["student_id"])
            if sid.startswith("S") and sid[1:].isdigit():
                max_num = max(max_num, int(sid[1:]))
        return f"S{max_num + 1:03d}"

    def get_twin(self, student_id: str) -> CareerTwin | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT twin_json FROM career_twins WHERE student_id = ?", (student_id,)
            ).fetchone()
        if row is None:
            return None
        return CareerTwin.model_validate_json(row["twin_json"])

    def save_twin(self, twin: CareerTwin) -> CareerTwin:
        now = datetime.now(timezone.utc).isoformat()
        twin.updated_at = now
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO career_twins (student_id, twin_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    twin_json = excluded.twin_json,
                    updated_at = excluded.updated_at
                """,
                (twin.student_id, twin.model_dump_json(), now),
            )
            conn.commit()
        return twin

    def save_assessment(
        self,
        assessment_id: str,
        student_id: str,
        questions: list[dict],
        answer_key: dict,
    ) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO assessments (assessment_id, student_id, questions_json, answer_key_json)
                VALUES (?, ?, ?, ?)
                """,
                (assessment_id, student_id, json.dumps(questions), json.dumps(answer_key)),
            )
            conn.commit()

    def get_assessment(self, assessment_id: str) -> dict | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM assessments WHERE assessment_id = ?", (assessment_id,)
            ).fetchone()
        if row is None:
            return None
        return {
            "assessment_id": row["assessment_id"],
            "student_id": row["student_id"],
            "questions": json.loads(row["questions_json"]),
            "answer_key": json.loads(row["answer_key_json"]),
            "evaluation": json.loads(row["evaluation_json"]) if row["evaluation_json"] else None,
        }

    def save_assessment_evaluation(self, assessment_id: str, evaluation: list[dict]) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE assessments SET evaluation_json = ? WHERE assessment_id = ?",
                (json.dumps(evaluation), assessment_id),
            )
            conn.commit()
