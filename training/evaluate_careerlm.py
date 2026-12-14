"""Evaluate CareerLM (rule_fallback, base model, and fine-tuned QLoRA adapter) on held-out eval.jsonl."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "ml"))

from careerlm import CareerLMClient  # noqa: E402
from careerlm.providers import LocalTransformersProvider  # noqa: E402


def evaluate_rule_fallback(eval_path: Path) -> dict:
    client = CareerLMClient(provider="rule_fallback")
    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    counts = {"total": len(rows), "schema_valid": 0}
    task_stats: dict[str, dict[str, int]] = {}

    for row in rows:
        task = row["task"]
        user_msg = row["messages"][1]["content"]
        gold = json.loads(row["messages"][2]["content"])
        stat = task_stats.setdefault(task, {"total": 0, "correct": 0})
        stat["total"] += 1

        if task == "skill_normalization":
            raw = json.loads(user_msg)["raw_skill"]
            pred = client.normalize_skills([raw])[0]
            counts["schema_valid"] += 1
            if pred.canonical_skill == gold["canonical_skill"]:
                stat["correct"] += 1
        elif task == "project_to_skill":
            ev = client.extract_project_evidence(user_msg)
            counts["schema_valid"] += 1
            pred_set = {e.canonical_skill for e in ev}
            gold_set = {e["canonical_skill"] for e in gold["extracted_skills"]}
            if gold_set.issubset(pred_set):
                stat["correct"] += 1
        elif task in {"profile_extraction", "ambiguity_and_gaps"}:
            out = client.parse_profile(user_msg)
            counts["schema_valid"] += 1
            pred_map = {s.canonical_skill: s.evidence_status.value for s in out.extracted_skills}
            if all(pred_map.get(g["canonical_skill"]) == g["evidence_status"] for g in gold["extracted_skills"]):
                stat["correct"] += 1
        elif task == "grounded_explanation":
            facts = json.loads(user_msg)
            expl = client.explain_recommendation(facts)
            counts["schema_valid"] += 1
            if str(facts["compatibility_score"]) in expl.summary:
                stat["correct"] += 1

    for st in task_stats.values():
        st["accuracy"] = round(st["correct"] / max(st["total"], 1), 4)

    return {
        "provider": client.provider_used,
        "schema_validity_rate": round(counts["schema_valid"] / max(counts["total"], 1), 4),
        "total_eval_examples": counts["total"],
        "by_task": task_stats,
    }


def evaluate_local_model(
    model_id: str,
    adapter_path: str | None,
    eval_path: Path,
    sample_per_task: int = 5,
) -> dict:
    """Compare raw base model vs fine-tuned LoRA adapter directly on held-out prompts."""
    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_task: dict[str, list[dict]] = {}
    for r in rows:
        by_task.setdefault(r["task"], []).append(r)

    subset: list[dict] = []
    for task in sorted(by_task):
        subset.extend(by_task[task][:sample_per_task])

    provider = LocalTransformersProvider(base_model=model_id, adapter_path=adapter_path)
    if not provider._ensure_loaded():
        return {"error": provider._load_error or "Failed to load model"}

    json_valid = 0
    exact_task_match = 0
    per_task: dict[str, dict[str, int | float]] = {}

    for row in subset:
        task = row["task"]
        sys_msg = row["messages"][0]["content"]
        user_msg = row["messages"][1]["content"]
        gold = json.loads(row["messages"][2]["content"])
        st = per_task.setdefault(task, {"total": 0, "json_valid": 0, "correct": 0})
        st["total"] = int(st["total"]) + 1

        try:
            pred = provider.generate_json(sys_msg, user_msg)
            json_valid += 1
            st["json_valid"] = int(st["json_valid"]) + 1

            ok = False
            if task == "skill_normalization":
                ok = str(pred.get("canonical_skill", "")).lower() == str(gold["canonical_skill"]).lower()
            elif task in {"project_to_skill", "profile_extraction", "ambiguity_and_gaps"}:
                pred_items = pred.get("extracted_skills", []) if isinstance(pred, dict) else []
                pred_map = {
                    str(x.get("canonical_skill", "")).lower(): str(x.get("evidence_status", "")).upper()
                    for x in pred_items
                    if isinstance(x, dict)
                }
                gold_items = gold.get("extracted_skills", [])
                ok = bool(gold_items) and all(
                    pred_map.get(g["canonical_skill"].lower()) == g["evidence_status"]
                    for g in gold_items
                )
            elif task == "grounded_explanation":
                facts = json.loads(user_msg)
                summary = str(pred.get("summary", "")) if isinstance(pred, dict) else ""
                ok = str(facts["compatibility_score"]) in summary

            if ok:
                exact_task_match += 1
                st["correct"] = int(st["correct"]) + 1
        except Exception:
            pass

    for st in per_task.values():
        tot = max(int(st["total"]), 1)
        st["accuracy"] = round(int(st["correct"]) / tot, 4)

    total = max(len(subset), 1)
    result = {
        "model_id": model_id,
        "adapter_path": adapter_path,
        "total_sampled": len(subset),
        "json_validity_rate": round(json_valid / total, 4),
        "overall_accuracy": round(exact_task_match / total, 4),
        "by_task": per_task,
    }
    del provider
    try:
        import gc
        import torch

        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    return result


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--compare-llm", action="store_true", help="Run base vs fine-tuned local GPU comparison")
    p.add_argument("--model-id", default="unsloth/Qwen2.5-3B-Instruct-bnb-4bit")
    p.add_argument("--adapter-dir", default=str(REPO_ROOT / "models/careerlm-lora"))
    p.add_argument("--sample-per-task", type=int, default=6)
    args = p.parse_args()

    eval_path = REPO_ROOT / "data/training/eval.jsonl"
    adapter_exists = (Path(args.adapter_dir) / "adapter_config.json").exists()
    report: dict = {
        "eval_file": str(eval_path),
        "rule_fallback": evaluate_rule_fallback(eval_path),
        "finetuned_adapter_present": adapter_exists,
    }
    if args.compare_llm:
        report["base_model_eval"] = evaluate_local_model(args.model_id, None, eval_path, args.sample_per_task)
        if adapter_exists:
            report["finetuned_model_eval"] = evaluate_local_model(
                args.model_id, args.adapter_dir, eval_path, args.sample_per_task
            )

    out_path = REPO_ROOT / "evaluation/careerlm_eval_metrics.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
