# CareerOS — AI-Powered Student Skill and Career Intelligence Platform

CareerOS analyzes student profiles, extracts and normalizes canonical skills with grounded evidence statuses, computes deterministic role compatibility, distinguishes `UNKNOWN` skills from `CONFIRMED_GAP`s, builds prerequisite-ordered learning roadmaps from verified CSV resources, maintains a persistent **Career Twin**, visualizes a **Skill Evidence Graph**, and supports isolated **What-If** simulations, practical skill assessments, and interview readiness analysis.

## Architecture & Team Coordination

- [CAREEROS_TEAM_INSTRUCTIONS.md](CAREEROS_TEAM_INSTRUCTIONS.md) — Multi-agent charter
- [TEAM_SYNC.md](TEAM_SYNC.md) — Central coordination board
- [coordination/decisions/ARCHITECTURE.md](coordination/decisions/ARCHITECTURE.md) — Approved architecture & `/api/v1` contract (`v1.0-APPROVED`)
- [coordination/decisions/ML_INTERFACE.md](coordination/decisions/ML_INTERFACE.md) — Frozen CareerLM & scoring spec
- [evaluation/EVALUATION_REPORT.md](evaluation/EVALUATION_REPORT.md) — Verified test & evaluation results
- [docs/MODEL_TRAINING.md](docs/MODEL_TRAINING.md) — CareerLM training & fallback guide

## Prerequisites

- Python 3.12 (via `uv`)
- Node.js 20+ (verified on v26.5.0)
- Optional: NVIDIA GPU with CUDA or local OpenAI-compatible server (e.g., LM Studio)

## Installation & Setup

### 1. Python Environment (Backend, CareerLM & QA)
```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python fastapi "uvicorn[standard]" pydantic pandas pytest httpx python-multipart pyyaml scikit-learn requests
cp .env.example .env
```

### 2. Frontend Dependencies
```bash
cd frontend
npm install
```

## Running the Application

### Start Backend (`http://127.0.0.1:8000`)
```bash
.venv/bin/uvicorn backend.app.main:app --reload --port 8000
```

### Start Frontend (`http://localhost:5173`)
```bash
cd frontend
npm run dev
```

## Running Tests & Validation

```bash
# Dataset & split-isolation check
.venv/bin/python scripts/qa/validate_datasets.py

# CareerLM held-out evaluation
.venv/bin/python training/evaluate_careerlm.py

# Full Python test suite (ML, Backend, Dataset, Contract, Integration, Live E2E)
.venv/bin/pytest tests/ml tests/backend tests/dataset tests/contract tests/integration tests/e2e -v

# Frontend production build & Vitest suite
cd frontend && npm run build && npm test
```

## Datasets (Synthetic)

- `data/student_profiles.csv` — 20 synthetic student profiles (`S001–S020`)
- `data/job_roles.csv` — 26 roles across all 11 required engineering categories
- `data/learning_resources.csv` — 136 curated learning resources
- `data/skill_taxonomy.json` — 177 canonical skills with aliases (`v1.1.0`)
- `data/training/` — 682 train / 158 eval synthetic SFT JSONL examples (disjoint from `student_profiles.csv`)
