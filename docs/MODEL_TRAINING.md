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

## 4. Training Status & Reproduction
- **Was local QLoRA fine-tuning executed in this workspace?** **NO.** The base runtime `.venv` was built for FastAPI/Pandas/pytest without downloading the ~3–4 GB PyTorch/CUDA/bitsandbytes + ~3–6 GB model weights, so `models/careerlm-lora` contains no trained adapter (`finetuned_adapter_present: false`).
- **How to reproduce QLoRA fine-tuning on a GPU machine (e.g., RTX 5060 8 GB VRAM with LM Studio closed):**
  ```bash
  uv venv --python 3.12 training/.venv
  uv pip install --python training/.venv/bin/python -r training/requirements.txt
  .venv/bin/python scripts/ml/build_sft_dataset.py
  training/.venv/bin/python training/train_qlora.py --model-id Qwen/Qwen2.5-1.5B-Instruct --max-steps 120
  .venv/bin/python training/evaluate_careerlm.py
  ```
