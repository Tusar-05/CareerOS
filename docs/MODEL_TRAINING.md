# CareerLM Model & Training Documentation

## 1. Purpose
**CareerLM** (`ml/careerlm/`) handles natural-language student profile parsing, canonical skill normalization (against `data/skill_taxonomy.json`, 177 skills), project-to-skill evidence extraction, ambiguity/contradiction detection, and evidence-grounded explanations.

## 2. Architecture & Providers
- `rule_fallback`: Deterministic taxonomy + clause-aware regex extractor (active default when no GPU adapter or external endpoint is attached).
- `openai_compatible`: OpenAI-compatible JSON-mode client (e.g., local LM Studio on `http://127.0.0.1:1234/v1`) with anti-hallucination input-grounding filters, 1-retry JSON repair, and automatic fallback to `rule_fallback`.
- `finetuned_local` / `base_llm`: Hugging Face `transformers` + `peft` LoRA inference provider (`CAREERLM_BASE_MODEL`, `CAREERLM_ADAPTER_PATH`).

## 3. Fine-Tuning Dataset (`data/training/`)
Generated deterministically via `scripts/ml/build_sft_dataset.py` (seed `42`):
- `train.jsonl`: **682** examples
- `eval.jsonl`: **158** examples (cluster-disjoint split across all 5 tasks: `project_to_skill`, `skill_normalization`, `profile_extraction`, `ambiguity_and_gaps`, `grounded_explanation`)
- Strictly isolated from `data/student_profiles.csv` (`S001–S020`).

## 4. Training Execution & Observed Metrics
- **Was local QLoRA fine-tuning executed in this workspace?** **YES.** Executed on `NVIDIA GeForce RTX 5060 Laptop GPU` (8,151 MiB VRAM) using 4-bit NF4 QLoRA (`unsloth/Qwen2.5-3B-Instruct-bnb-4bit`, `lora_r=16`, `lora_alpha=32`, `max_steps=150`, `batch_size=2`, `grad_accum=4`, `max_seq_len=512`, `seed=42`).
- **Artifacts Saved (`models/careerlm-lora/`):** `adapter_config.json`, `adapter_model.safetensors`, `training_run_metadata.json`, tokenizer files.
- **Training Run Metrics (`models/careerlm-lora/training_run_metadata.json`):**
  - `train_loss`: `0.2624` (`epoch`: `1.7507`)
  - `eval_loss`: `0.3716` (`eval_mean_token_accuracy`: `0.9404`, `eval_examples`: `158`)
- **Held-Out Base vs. Fine-Tuned Evaluation (`evaluation/careerlm_eval_metrics.json`, N=30 sampled across 5 tasks):**
  - Base `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`: `json_validity_rate: 0.60`, `overall_accuracy: 0.00`
  - Fine-tuned `models/careerlm-lora`: `json_validity_rate: 1.00`, `overall_accuracy: 0.8333` (`ambiguity_and_gaps`: 6/6, `grounded_explanation`: 6/6, `project_to_skill`: 6/6, `skill_normalization`: 4/6, `profile_extraction`: 3/6)
  - Deterministic `rule_fallback` (`eval.jsonl`, N=158): `schema_validity_rate: 1.00`, all 5 tasks `1.00`
- **Reproduction Commands:**
  ```bash
  .venv/bin/python scripts/ml/build_sft_dataset.py
  .venv/bin/python training/train_qlora.py --model-id unsloth/Qwen2.5-3B-Instruct-bnb-4bit --max-steps 150 --batch-size 2 --grad-accum 4 --max-seq-len 512
  .venv/bin/python training/evaluate_careerlm.py --compare-llm --model-id unsloth/Qwen2.5-3B-Instruct-bnb-4bit --sample-per-task 6
  ```
