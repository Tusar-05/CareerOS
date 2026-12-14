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

## 2. CareerLM Held-Out Evaluation (`training/evaluate_careerlm.py`)
- **Active Evaluated Provider:** `rule_fallback`
- **Fine-Tuned Adapter Present:** `false` (QLoRA fine-tuning not executed; see `docs/MODEL_TRAINING.md`)
- **Schema Validity Rate (`eval.jsonl`, N=158):** `1.00` (100%)
- **Accuracy by Task:**
  - `project_to_skill`: 40 / 40 (`1.00`)
  - `skill_normalization`: 22 / 22 (`1.00`)
  - `profile_extraction`: 32 / 32 (`1.00`)
  - `ambiguity_and_gaps`: 32 / 32 (`1.00`)
  - `grounded_explanation`: 32 / 32 (`1.00`)

## 3. Automated Test Results
- **Python Test Suites (`pytest`):** **17 passed** across `tests/ml`, `tests/backend`, `tests/dataset`, `tests/contract`, `tests/integration`, and `tests/e2e`
- **Frontend Build (`npm run build`):** `tsc -b && vite build` exited `0` (221.20 kB JS bundle)
- **Frontend Tests (`npm test` / Vitest):** **1 passed** (`tests/frontend/App.test.tsx`)

## 4. Full 20-Student Profile Sweep (`evaluation/student_sweep_results.json`)
All 20 profiles (`S001–S020`) ran end-to-end through Career Twin creation, deterministic matching, gap analysis, CSV-only roadmap generation, and interview readiness scoring with 0 errors. Examples:
- `S001` -> `fullstack-developer` (`71.53%` compat, `68.77%` coverage, `Developing`)
- `S005` -> `computer-vision-engineer` (`82.14%` compat, `42.0%` coverage)
- `S011` (sparse 1st year) -> `frontend-developer` (`28.13%` coverage -> `insufficient_evidence_warning: true`)
- `S012` -> `cloud-engineer` (`82.14%` compat, `65.62%` coverage, `Developing`)
- `S020` -> `nlp-engineer` (`70.95%` compat, `61.95%` coverage)

## 5. Known Limitations & Risks
1. **No fine-tuned QLoRA weights:** CareerLM currently runs on the deterministic `rule_fallback` engine (with `openai_compatible` and `finetuned_local` ready for activation). Unseen colloquial phrasing outside taxonomy aliases and regex negation templates may require an active LLM provider.
2. **Static assessment bank:** 15 canonical skills have curated MC/short-answer items; other taxonomy skills use a structured practical-scenario rubric.
3. **Frontend Vitest scope:** Vitest verifies rendering, theme toggle, and key tab navigation with mocked `fetch`; live HTTP integration is verified via `scripts/qa/run_e2e_live.py` against Uvicorn.
