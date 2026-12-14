"""Generate synthetic, scenario-disjoint SFT JSONL datasets for CareerLM under data/training/."""

from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TAXONOMY_PATH = REPO_ROOT / "data" / "skill_taxonomy.json"
STUDENT_CSV_PATH = REPO_ROOT / "data" / "student_profiles.csv"
OUT_DIR = REPO_ROOT / "data" / "training"


def _load_taxonomy() -> list[dict]:
    with TAXONOMY_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)["skills"]


def _load_app_student_signatures() -> set[str]:
    sigs: set[str] = set()
    if STUDENT_CSV_PATH.exists():
        with STUDENT_CSV_PATH.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                sigs.add((row.get("projects") or "").strip().lower())
    return sigs


def build_dataset(seed: int = 42) -> tuple[list[dict], list[dict], dict]:
    rng = random.Random(seed)
    skills = _load_taxonomy()
    app_sigs = _load_app_student_signatures()

    domains = [
        ("FinTech Ledger", "Backend", ["Python", "FastAPI", "PostgreSQL", "Docker", "REST APIs"]),
        ("Campus Transit Tracker", "Full-Stack", ["TypeScript", "React", "Node.js", "MongoDB", "Git"]),
        ("Radiology Triage Assistant", "AI/ML", ["Python", "PyTorch", "Deep Learning", "Computer Vision", "Model Evaluation"]),
        ("Telemetry Anomaly Pipeline", "Data Engineering", ["Python", "SQL", "ETL", "Spark", "Airflow"]),
        ("SOC Log Analyzer", "Cybersecurity", ["Linux", "Cybersecurity", "SIEM", "Wireshark", "Network Security"]),
        ("Multi-Region Cluster Setup", "Cloud/DevOps", ["AWS", "Terraform", "Kubernetes", "Docker", "CI/CD"]),
        ("Drone Flight Controller", "Robotics", ["C++", "ROS", "Control Systems", "Kinematics", "Linux"]),
        ("Smart Greenhouse Node", "IoT", ["Embedded C", "Microcontrollers", "MQTT", "IoT Protocols", "Python"]),
        ("RISC-V ALU Block", "VLSI", ["Verilog", "Digital Design", "RTL Design", "FPGA", "Timing Analysis"]),
        ("Campus WAN Simulator", "Networking", ["TCP/IP", "Routing & Switching", "Firewalls", "DNS", "VPN"]),
    ]

    examples: list[dict] = []

    # 1. Project-to-skill evidence examples (200 across distinct clusters)
    verbs = ["Built", "Implemented", "Designed", "Engineered", "Created", "Architected", "Developed", "Prototyped"]
    for idx in range(200):
        dom_name, track, sk_pool = domains[idx % len(domains)]
        chosen = rng.sample(sk_pool, k=rng.randint(2, min(4, len(sk_pool))))
        verb = verbs[idx % len(verbs)]
        proj_text = f"{verb} {dom_name} module #{idx + 1} using {', '.join(chosen[:-1])} and {chosen[-1]} with automated tests."
        assert proj_text.lower() not in app_sigs
        target = [
            {
                "canonical_skill": sk,
                "evidence_status": "DEMONSTRATED",
                "evidence_source": "project",
                "proficiency_level": "advanced" if verb in {"Architected", "Engineered"} else "intermediate",
            }
            for sk in chosen
        ]
        examples.append(
            {
                "id": f"proj-{idx:03d}",
                "cluster": f"domain-{idx % len(domains)}",
                "task": "project_to_skill",
                "messages": [
                    {
                        "role": "system",
                        "content": "Extract canonical skills and evidence_status as JSON from the student project description.",
                    },
                    {"role": "user", "content": proj_text},
                    {"role": "assistant", "content": json.dumps({"extracted_skills": target}, ensure_ascii=False)},
                ],
            }
        )

    # 2. Skill normalization examples (160)
    alias_pairs: list[tuple[str, str]] = []
    for entry in skills:
        for alias in entry.get("aliases", []):
            alias_pairs.append((alias, entry["name"]))
    rng.shuffle(alias_pairs)
    for idx in range(160):
        raw_alias, canonical = alias_pairs[idx % len(alias_pairs)]
        variant = raw_alias.upper() if idx % 3 == 0 else raw_alias
        examples.append(
            {
                "id": f"norm-{idx:03d}",
                "cluster": f"norm-{hash(canonical) % 20}",
                "task": "skill_normalization",
                "messages": [
                    {"role": "system", "content": "Normalize the raw skill alias to the canonical taxonomy name as JSON."},
                    {"role": "user", "content": json.dumps({"raw_skill": variant})},
                    {
                        "role": "assistant",
                        "content": json.dumps({"raw": variant, "canonical_skill": canonical, "matched": True}, ensure_ascii=False),
                    },
                ],
            }
        )

    # 3. Profile extraction examples (160)
    for idx in range(160):
        dom_name, track, sk_pool = domains[idx % len(domains)]
        demo_sk = sk_pool[:2]
        self_sk = sk_pool[2:4]
        cert_sk = sk_pool[4] if len(sk_pool) > 4 else sk_pool[0]
        profile_txt = (
            f"Track: {track}. Self-reported skills: {', '.join(self_sk)}. "
            f"Project: Built a {dom_name} prototype ({idx}) using {demo_sk[0]} and {demo_sk[1]}. "
            f"Certification: Completed {cert_sk} Foundations."
        )
        out = [
            {"canonical_skill": s, "evidence_status": "DEMONSTRATED", "verification_status": "verified"} for s in demo_sk
        ] + [
            {"canonical_skill": s, "evidence_status": "SELF_REPORTED", "verification_status": "unverified"} for s in self_sk if s not in demo_sk
        ]
        if cert_sk not in demo_sk:
            out.append({"canonical_skill": cert_sk, "evidence_status": "CERTIFIED", "verification_status": "verified"})
        examples.append(
            {
                "id": f"prof-{idx:03d}",
                "cluster": f"domain-{idx % len(domains)}",
                "task": "profile_extraction",
                "messages": [
                    {"role": "system", "content": "Parse the student profile into canonical skills with verified vs unverified status."},
                    {"role": "user", "content": profile_txt},
                    {"role": "assistant", "content": json.dumps({"extracted_skills": out}, ensure_ascii=False)},
                ],
            }
        )

    # 4. Incomplete / ambiguous / explicit-gap examples (160)
    gap_templates = [
        "I claim expert AI skills, though I have no projects yet and no experience with {gap}.",
        "1st year student. Listed {self_sk}. Never used {gap}.",
        "Pursuing {cert} certificate (in progress). Unfamiliar with {gap}.",
        "Sparse profile: interested in {track}, haven't learned {gap} yet.",
    ]
    for idx in range(160):
        _, track, sk_pool = domains[idx % len(domains)]
        gap = sk_pool[-1]
        self_sk = sk_pool[0]
        tpl = gap_templates[idx % len(gap_templates)]
        user_txt = tpl.format(gap=gap, self_sk=self_sk, cert=sk_pool[1], track=track)
        out_skills = [{"canonical_skill": gap, "evidence_status": "CONFIRMED_GAP", "verification_status": "confirmed_gap"}]
        if "{self_sk}" in tpl:
            out_skills.append({"canonical_skill": self_sk, "evidence_status": "SELF_REPORTED", "verification_status": "unverified"})
        if "{cert}" in tpl:
            out_skills.append({"canonical_skill": sk_pool[1], "evidence_status": "UNVERIFIED", "verification_status": "unverified"})
        amb = (
            "Contradictory claim with missing project proof."
            if "expert" in user_txt.lower()
            else "Unmentioned skills remain UNKNOWN, not CONFIRMED_GAP."
        )
        examples.append(
            {
                "id": f"ambig-{idx:03d}",
                "cluster": f"ambig-{idx % 10}",
                "task": "ambiguity_and_gaps",
                "messages": [
                    {
                        "role": "system",
                        "content": "Extract explicit gaps as CONFIRMED_GAP, keep unmentioned skills UNKNOWN, and note ambiguities as JSON.",
                    },
                    {"role": "user", "content": user_txt},
                    {
                        "role": "assistant",
                        "content": json.dumps({"extracted_skills": out_skills, "ambiguities": [amb]}, ensure_ascii=False),
                    },
                ],
            }
        )

    # 5. Evidence-grounded explanation examples (160)
    for idx in range(160):
        _, track, sk_pool = domains[idx % len(domains)]
        compat = round(45.0 + (idx % 50), 1)
        cov = round(35.0 + (idx % 60), 1)
        facts = {
            "role_title": f"{track} Specialist",
            "compatibility_score": compat,
            "evidence_coverage": cov,
            "matched_required": sk_pool[:2],
            "unknown_skills": [sk_pool[2]],
            "confirmed_gaps": [sk_pool[3]],
        }
        expl = {
            "summary": f"{facts['role_title']}: {compat}% compatibility across {cov}% known requirement coverage (not a hiring guarantee).",
            "evidence_points": [f"Matched required skills: {', '.join(facts['matched_required'])}."],
            "limitations": [
                f"Unknown (not penalized as gap): {', '.join(facts['unknown_skills'])}.",
                f"Confirmed gaps: {', '.join(facts['confirmed_gaps'])}.",
            ],
        }
        examples.append(
            {
                "id": f"expl-{idx:03d}",
                "cluster": f"domain-{idx % len(domains)}",
                "task": "grounded_explanation",
                "messages": [
                    {
                        "role": "system",
                        "content": "Summarize the supplied role compatibility facts without inventing scores, URLs, or skills.",
                    },
                    {"role": "user", "content": json.dumps(facts, ensure_ascii=False)},
                    {"role": "assistant", "content": json.dumps(expl, ensure_ascii=False)},
                ],
            }
        )

    # Disjoint cluster-based split (~85% train, ~15% eval) so scenarios never leak across splits
    eval_clusters = {"domain-8", "domain-9", "norm-18", "norm-19", "ambig-8", "ambig-9"}
    train_rows = [ex for ex in examples if ex["cluster"] not in eval_clusters]
    eval_rows = [ex for ex in examples if ex["cluster"] in eval_clusters]

    # Verify zero ID or prompt overlap
    train_prompts = {ex["messages"][1]["content"] for ex in train_rows}
    eval_prompts = {ex["messages"][1]["content"] for ex in eval_rows}
    assert not (train_prompts & eval_prompts), "Train/eval prompt leakage detected!"

    manifest = {
        "seed": seed,
        "total_examples": len(examples),
        "train_count": len(train_rows),
        "eval_count": len(eval_rows),
        "eval_clusters": sorted(eval_clusters),
        "task_counts_total": {
            t: sum(1 for ex in examples if ex["task"] == t)
            for t in sorted({ex["task"] for ex in examples})
        },
        "disjoint_from_student_profiles_csv": True,
    }
    return train_rows, eval_rows, manifest


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    train_rows, eval_rows, manifest = build_dataset()

    train_path = OUT_DIR / "train.jsonl"
    eval_path = OUT_DIR / "eval.jsonl"
    manifest_path = OUT_DIR / "dataset_manifest.json"

    for path, rows in [(train_path, train_rows), (eval_path, eval_rows)]:
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest["train_sha256"] = hashlib.sha256(train_path.read_bytes()).hexdigest()
    manifest["eval_sha256"] = hashlib.sha256(eval_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(train_rows)} train and {len(eval_rows)} eval examples under {OUT_DIR}")


if __name__ == "__main__":
    main()
