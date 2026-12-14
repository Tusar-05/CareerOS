# CareerOS Evaluation & QA Report

> **Generated:** 2026-12-14  
> **Status:** All automated Python, dataset, contract, integration, live E2E, and frontend tests executed and passing.

## 1. Dataset Validation (`scripts/qa/validate_datasets.py`)
- **Result:** `valid: true`, `error_count: 0`
- `data/student_profiles.csv`: **20** profiles (`S001–S020`), all canonical skills valid
- `data/job_roles.csv`: **26** roles covering all **11** required categories (`Software Development`, `AI/ML`, `Data Science`, `Cybersecurity`, `Cloud Computing`, `DevOps`, `Embedded Systems`, `Robotics`, `IoT`, `Hardware/VLSI`, `Networking`)
- `data/learning_resources.csv`: **136** resources, valid difficulties/types/hours, syntax-valid official URLs
- `data/skill_taxonomy.json`: **177** canonical skills (v1.1.0)
- `data/training/`: **682** train examples / **158** held-out eval examples (zero overlap with `eval` or `student_profiles.csv`)

## 2. CareerLM Held-Out Evaluation (`training/evaluate_careerlm.py` & `models/careerlm-lora/training_run_metadata.json`)
- **Fine-Tuned Adapter Present:** `true` (`models/careerlm-lora`, 4-bit QLoRA on `unsloth/Qwen2.5-3B-Instruct-bnb-4bit`, `lora_r=16`, `lora_alpha=32`, `max_steps=150`, RTX 5060 Laptop GPU)
- **QLoRA Training Metrics (`N=682` train / `N=158` eval):**
  - `train_loss`: `0.2624` (`epoch`: `1.7507`)
  - `eval_loss`: `0.3716`, `eval_mean_token_accuracy`: `0.9404`
- **Base vs. Fine-Tuned Comparison (`eval.jsonl`, `N=30` sampled, 6 per task):**
  - **Base Model (`unsloth/Qwen2.5-3B-Instruct-bnb-4bit`, no adapter):** `json_validity_rate = 0.60`, `overall_accuracy = 0.00` (0/6 `profile_extraction` valid, 0/6 `grounded_explanation` valid)
  - **Fine-Tuned Model (`models/careerlm-lora`):** `json_validity_rate = 1.00`, `overall_accuracy = 0.8333`:
    - `ambiguity_and_gaps`: 6 / 6 (`1.00`)
    - `grounded_explanation`: 6 / 6 (`1.00`)
    - `project_to_skill`: 6 / 6 (`1.00`)
    - `skill_normalization`: 4 / 6 (`0.6667`)
    - `profile_extraction`: 3 / 6 (`0.50`)
- **Deterministic `rule_fallback` Baseline (`eval.jsonl`, `N=158`):**
  - `schema_validity_rate`: `1.00` (`158 / 158`)
  - `project_to_skill`: 40/40 (`1.00`), `skill_normalization`: 22/22 (`1.00`), `profile_extraction`: 32/32 (`1.00`), `ambiguity_and_gaps`: 32/32 (`1.00`), `grounded_explanation`: 32/32 (`1.00`)

## 3. Automated Test Results
- **Python Test Suites (`pytest`):** **19 passed** across `tests/ml`, `tests/backend`, `tests/dataset`, `tests/contract`, `tests/integration`, and `tests/e2e`
- **Frontend Build (`npm run build`):** `tsc -b && vite build` exited `0`
- **Frontend Tests (`npm run test:run` / Vitest):** **3 passed** across 2 test files (`tests/frontend/App.test.tsx`, `frontend/src/components/StatusBadge.test.tsx`)

## 4. Full 20-Student Profile Sweep (`evaluation/student_sweep_results.json`)
All 20 profiles (`S001–S020`) ran end-to-end through Career Twin creation, deterministic matching, gap analysis, CSV-only roadmap generation, and interview readiness scoring with 0 errors. Examples:
- `S001` -> `fullstack-developer` (`71.53%` compat, `68.77%` coverage, `Developing`)
- `S005` -> `computer-vision-engineer` (`82.14%` compat, `42.0%` coverage)
- `S011` (sparse 1st year) -> `frontend-developer` (`28.13%` coverage -> `insufficient_evidence_warning: true`)
- `S012` -> `cloud-engineer` (`82.14%` compat, `65.62%` coverage, `Developing`)
- `S020` -> `nlp-engineer` (`70.95%` compat, `61.95%` coverage)

## 5. Known Limitations & Risks
1. **3-bit/4-bit QLoRA latency & partial alias edge cases:** While QLoRA raised held-out `overall_accuracy` from `0.00` to `0.8333` (`1.00` JSON validity), `profile_extraction` (`3/6`) and `skill_normalization` (`4/6`) still miss occasional rare taxonomy casing/aliases, which the post-parse canonical matcher and `rule_fallback` safeguard mitigate at runtime.
2. **Static assessment bank:** 15 canonical skills have curated MC/short-answer items; other taxonomy skills use a structured practical-scenario rubric.
3. **Frontend Vitest scope:** Vitest verifies 3D WebGL fallback, resume upload UI, theme toggle, and tab navigation with mocked `fetch`; live HTTP integration is verified directly against Uvicorn.
