# CareerOS Architecture & API Reference

## 1. System Overview
CareerOS separates **natural-language extraction/explanation** (`ml/careerlm/`) from **deterministic scoring, gap classification, roadmap scheduling, and persistence** (`backend/app/`).

- **Frontend (`frontend/`):** React 18 + TypeScript + Vite + Tailwind CSS SPA providing all 12 workflows (`Overview`, `Onboarding`, `AI Analysis`, `Dashboard`, `Recommendations`, `Evidence Graph`, `Skill Gaps`, `Roadmap`, `Career Twin`, `What-If`, `Assessment`, `Interview Prep`) with dark/light theme support.
- **Backend (`backend/app/`):** FastAPI + Pydantic v2 + SQLite (`TwinRepository`), seeding the 20 CSV students on startup and exposing 16 `/api/v1/*` endpoints.
- **CareerLM (`ml/careerlm/`):** Provider-abstracted client (`rule_fallback`, `openai_compatible`, `base_llm`, `finetuned_local`) backed by `data/skill_taxonomy.json` (177 canonical skills).

## 2. Deterministic Scoring Formula (Option A)
- Required skills share: `0.75` (normalized by `skill_importance`), Preferred skills share: `0.25`.
- Multipliers: `ASSESSED=1.00`, `DEMONSTRATED=0.95`, `CERTIFIED=0.75`, `SELF_REPORTED=0.50`, `UNVERIFIED=0.30`, `CONFIRMED_GAP=0.00`.
- `UNKNOWN` skills are excluded from `known_weight` so absence of information is **never** penalized as `CONFIRMED_GAP`.
- `compatibility_score = 100 * earned_weight / known_weight` (`0.0` if `known_weight == 0`)
- `evidence_coverage = 100 * known_weight / total_weight`
- `confidence_score = evidence_coverage * mean_extraction_confidence`
- `overall_rank_score = compatibility_score * (0.4 + 0.6 * evidence_coverage / 100)`
- `insufficient_evidence_warning = evidence_coverage < 30.0`

## 3. REST API Endpoints (`/api/v1`)
- `GET /health`
- `GET /students`, `GET /students/{student_id}`, `POST /students`
- `GET /roles`, `GET /resources`
- `POST /profile/parse`, `POST /profile/analyze`
- `POST /career/matches`, `POST /career/gaps`, `POST /career/roadmap`, `POST /career/simulate`
- `GET /career-twin/{student_id}`
- `POST /assessment/generate`, `POST /assessment/evaluate`
- `POST /interview/readiness`

Full schemas live in `backend/app/schemas/api.py` and `coordination/decisions/ARCHITECTURE.md`.
