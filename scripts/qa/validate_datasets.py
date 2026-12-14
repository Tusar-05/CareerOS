"""Independent QA dataset validation suite for CareerOS CSVs, taxonomy, and training splits."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

URL_RE = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/.*)?$")
VALID_DIFFICULTIES = {"Beginner", "Intermediate", "Advanced"}
VALID_RESOURCE_TYPES = {"Course", "Documentation", "Tutorial", "Lab", "Book", "Guide", "Interactive"}
REQUIRED_CATEGORIES = {
    "Software Development",
    "AI/ML",
    "Data Science",
    "Cybersecurity",
    "Cloud Computing",
    "DevOps",
    "Embedded Systems",
    "Robotics",
    "IoT",
    "Hardware/VLSI",
    "Networking",
}


def validate_all() -> dict:
    errors: list[str] = []

    tax_path = DATA_DIR / "skill_taxonomy.json"
    tax_data = json.loads(tax_path.read_text(encoding="utf-8"))
    canonical_set = {s["name"] for s in tax_data["skills"]}

    # 1. Validate student_profiles.csv
    stu_ids: set[str] = set()
    stu_projects_lower: set[str] = set()
    with (DATA_DIR / "student_profiles.csv").open("r", encoding="utf-8", newline="") as f:
        stu_rows = list(csv.DictReader(f))
    for i, row in enumerate(stu_rows, start=1):
        sid = (row.get("student_id") or "").strip()
        if not sid:
            errors.append(f"student_profiles.csv row {i}: missing student_id")
        elif sid in stu_ids:
            errors.append(f"student_profiles.csv: duplicate student_id {sid}")
        stu_ids.add(sid)
        if row.get("projects"):
            stu_projects_lower.add(row["projects"].strip().lower())
        for sk in (row.get("skills") or "").split("|"):
            s = sk.strip()
            if s and s not in canonical_set:
                errors.append(f"student_profiles.csv {sid}: non-canonical skill '{s}'")

    # 2. Validate job_roles.csv
    role_ids: set[str] = set()
    categories_seen: set[str] = set()
    with (DATA_DIR / "job_roles.csv").open("r", encoding="utf-8", newline="") as f:
        role_rows = list(csv.DictReader(f))
    for i, row in enumerate(role_rows, start=1):
        rid = (row.get("role_id") or "").strip()
        if not rid:
            errors.append(f"job_roles.csv row {i}: missing role_id")
        elif rid in role_ids:
            errors.append(f"job_roles.csv: duplicate role_id {rid}")
        role_ids.add(rid)
        cat = (row.get("career_category") or "").strip()
        categories_seen.add(cat)
        for col in ("required_skills", "preferred_skills"):
            for sk in (row.get(col) or "").split("|"):
                s = sk.strip()
                if s and s not in canonical_set:
                    errors.append(f"job_roles.csv {rid} ({col}): non-canonical skill '{s}'")

    missing_cats = REQUIRED_CATEGORIES - categories_seen
    if missing_cats:
        errors.append(f"job_roles.csv missing required categories: {sorted(missing_cats)}")

    # 3. Validate learning_resources.csv
    res_ids: set[str] = set()
    with (DATA_DIR / "learning_resources.csv").open("r", encoding="utf-8", newline="") as f:
        res_rows = list(csv.DictReader(f))
    for i, row in enumerate(res_rows, start=1):
        rid = (row.get("resource_id") or "").strip()
        if not rid:
            errors.append(f"learning_resources.csv row {i}: missing resource_id")
        elif rid in res_ids:
            errors.append(f"learning_resources.csv: duplicate resource_id {rid}")
        res_ids.add(rid)

        sk = (row.get("skill") or "").strip()
        if sk not in canonical_set:
            errors.append(f"learning_resources.csv {rid}: non-canonical skill '{sk}'")
        diff = (row.get("difficulty_level") or "").strip()
        if diff not in VALID_DIFFICULTIES:
            errors.append(f"learning_resources.csv {rid}: invalid difficulty '{diff}'")
        rtype = (row.get("resource_type") or "").strip()
        if rtype not in VALID_RESOURCE_TYPES:
            errors.append(f"learning_resources.csv {rid}: invalid resource_type '{rtype}'")
        try:
            hrs = float(row.get("estimated_hours") or 0)
            if hrs <= 0:
                errors.append(f"learning_resources.csv {rid}: estimated_hours must be > 0")
        except ValueError:
            errors.append(f"learning_resources.csv {rid}: non-numeric estimated_hours")
        url = (row.get("resource_url") or "").strip()
        if url and url != "UNVERIFIED" and not URL_RE.match(url):
            errors.append(f"learning_resources.csv {rid}: invalid URL syntax '{url}'")

    # 4. Validate training vs eval split isolation
    train_path = DATA_DIR / "training" / "train.jsonl"
    eval_path = DATA_DIR / "training" / "eval.jsonl"
    train_count = 0
    eval_count = 0
    if train_path.exists() and eval_path.exists():
        train_rows = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        eval_rows = [json.loads(l) for l in eval_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        train_count = len(train_rows)
        eval_count = len(eval_rows)
        train_inputs = {r["messages"][1]["content"] for r in train_rows}
        eval_inputs = {r["messages"][1]["content"] for r in eval_rows}
        overlap = train_inputs & eval_inputs
        if overlap:
            errors.append(f"Train/eval prompt leakage: {len(overlap)} overlapping items")
        if train_inputs & stu_projects_lower:
            errors.append("Training data overlaps with student_profiles.csv projects")

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "counts": {
            "students": len(stu_rows),
            "roles": len(role_rows),
            "resources": len(res_rows),
            "taxonomy_skills": len(canonical_set),
            "categories_covered": len(categories_seen),
            "train_examples": train_count,
            "eval_examples": eval_count,
        },
    }


if __name__ == "__main__":
    summary = validate_all()
    print(json.dumps(summary, indent=2))
    raise SystemExit(0 if summary["valid"] else 1)
