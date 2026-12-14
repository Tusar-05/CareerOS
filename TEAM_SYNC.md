# CareerOS — Team Synchronization Board (`TEAM_SYNC.md`)

> **Maintained exclusively by Antigravity (Team Leader, Architect, Integrator).**

## 1. Project Objective & Current Phase

- **Objective:** Build **CareerOS**, an AI-powered Student Skill and Career Intelligence Platform.
- **Current Phase:** **Phase 5 — Delivery & Verification Complete (`DONE`)**
- **Last Updated:** 2026-12-14 16:56 IST

## 2. Environment & Hardware Snapshot (Verified)

- **Workspace:** `/home/tusar/Projects/tcs`
- **CPU / GPU:** AMD Ryzen 7 250 (16 threads), NVIDIA GeForce RTX 5060 Laptop GPU (8,151 MiB VRAM)
- **Python:** `.venv` using Python 3.12.13 via `uv`
- **Node:** v26.5.0 / npm 12.0.2
- **OpenCode:** v1.18.30 (`.opencode/agents/` configured; Phase 1 reviews completed by all 4 agents; Phase 2+ stalled OpenCode runs were taken over and completed directly by Antigravity per operator instruction)

## 3. Workstream Status

| Workstream | Owner | Status | Notes |
|---|---|---|---|
| Phase 1: Coordination, Reviews & Contract Sign-off | All 5 Agents | `DONE` | `ARCHITECTURE.md v1.0-APPROVED` & `ML_INTERFACE.md` |
| CSV Datasets & Taxonomy | Backend / Pre-normalized | `DONE` | 20 students, 26 roles (11 categories), 136 resources, 177 taxonomy skills |
| CareerLM Package, JSONL Dataset, Training Scripts & Eval | Antigravity (ML takeover) | `DONE` | `ml/careerlm/` + `682`/`158` JSONL + 4-bit QLoRA trained (`models/careerlm-lora`) + `finetuned_local` active |
| Backend FastAPI, SQLite, Scoring, Gap, Roadmap, Twin, What-If | Antigravity (Backend takeover) | `DONE` | All 16 `/api/v1/*` endpoints + `/api/v1/profile/upload-resume` implemented & tested |
| Frontend React/TS/Tailwind SPA (All 12 Workflows) | Antigravity (Frontend takeover) | `DONE` | Three.js 3D UI + resume upload + Vitest passing |
| QA Validation, Contract, Integration, 20-Student Sweep & Live E2E | Antigravity (QA takeover) | `DONE` | Dataset validation + Python pytest + Vitest + live `finetuned_local` verification |

## 4. Model & Training Status

- **Fine-tuning completed?** `YES` (`finetuned_adapter_present: true` at `models/careerlm-lora`).
- **Base model & method:** `unsloth/Qwen2.5-3B-Instruct-bnb-4bit` with 4-bit QLoRA (`lora_r=16`, `lora_alpha=32`, `max_steps=150`, RTX 5060 Laptop GPU) -> `train_loss: 0.2624`, `eval_loss: 0.3716`, `eval_mean_token_accuracy: 0.9404`.
- **Active inference mode:** `finetuned_local` (with automatic `rule_fallback` resilience and optional `openai_compatible` LM Studio support).
- **Held-out eval (`data/training/eval.jsonl`):**
  - `rule_fallback` (N=158): `1.00` schema validity, `1.00` task accuracy across all 5 tasks.
  - Base model vs. Fine-tuned QLoRA (N=30, 6/task): Base `0.60` JSON validity / `0.00` accuracy -> Fine-tuned **`1.00` JSON validity / `0.8333` overall accuracy**.

## 5. Latest Test Results (Executed After Final Edits)

- `scripts/qa/validate_datasets.py`: `valid: true`, `0` errors
- `pytest tests/ml tests/backend tests/dataset tests/contract tests/integration tests/e2e -v`: **19 passed**
- `frontend`: `npm run build` (`0` errors) and `npm run test:run` (**3 passed**)
