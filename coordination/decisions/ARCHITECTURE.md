# CareerOS — Architecture & API Contract (`ARCHITECTURE.md`)

> **Status:** `APPROVED (v1.0)` — Consolidated by Antigravity after review from ML, Backend, Frontend, and QA engineers.  
> **Owner:** Antigravity (Team Leader & Architect). Only Antigravity records final approved decisions here.

---

## 1. System Architecture Overview

CareerOS consists of four cooperating layers:

1. **Frontend (`frontend/`):** React + TypeScript + Vite + Tailwind CSS SPA implementing all 12 required workflows against `/api/v1/*` with dark/light theme support.
2. **Backend (`backend/`):** Python 3.12 + FastAPI + Pydantic v2 + Pandas + SQLite (abstracted behind repository interfaces) serving REST endpoints, deterministic career matching, gap classification, prerequisite-aware learning roadmaps, Career Twin persistence, What-If simulations, practical assessments, and interview-readiness analysis.
3. **CareerLM AI Service (`ml/`):** Provider-abstracted natural-language intelligence layer specializing in:
   - Natural-language student profile parsing
   - Canonical skill normalization
   - Project-to-skill evidence extraction
   - Evidence status categorization (`DEMONSTRATED`, `ASSESSED`, `CERTIFIED`, `SELF_REPORTED`, `UNVERIFIED`, `UNKNOWN`, `CONFIRMED_GAP`)
   - Ambiguity / sparse-profile handling
   - Evidence-grounded narrative explanations (strictly bounded to supplied facts; never inventing scores, skills, resources, or URLs)
   - **Providers:** `finetuned_local` (PEFT/QLoRA adapter when trained and verified), `base_llm` / `openai_compatible` (e.g., local LM Studio endpoint when configured), and `rule_fallback` (deterministic NLP/lexicon schema-valid fallback so the platform always runs).
4. **Data & Evaluation (`data/`, `evaluation/`, `tests/`):**
   - Reference CSV datasets: `data/student_profiles.csv`, `data/job_roles.csv`, `data/learning_resources.csv` (to be created and validated in Phase 2).
   - Separate supervised fine-tuning JSONL datasets: `data/training/` (strictly disjoint by student/scenario cluster from `data/student_profiles.csv` and held-out evaluation sets; verified by split hashes).

---

## 2. Approved Canonical Evidence & Verification Semantics

Every skill entry stored in a Career Twin or returned by profile analysis MUST carry:

| Field | Type | Description |
|---|---|---|
| `canonical_skill` | `string` | Normalized canonical skill name (e.g., `"Python"`, `"FastAPI"`, `"PyTorch"`, `"Docker"`). |
| `raw_mentions` | `list[string]` | Original text spans / aliases matched from profile. |
| `evidence_status` | `SkillStatus` enum | One of the 7 mandatory statuses below. |
| `evidence_source` | `EvidenceSource` enum | `project`, `course`, `certificate`, `assessment`, `experience`, `self_report`, `inferred_missing`. |
| `evidence_description` | `string` | Exact quotation or grounded summary referencing the student's input. |
| `proficiency_level` | `string \| null` | `beginner`, `intermediate`, `advanced`, or `null` when not established. |
| `extraction_confidence` | `float` | `0.0` to `1.0`. |
| `verification_status` | `VerificationStatus` enum | `verified` (`DEMONSTRATED`/`ASSESSED`/`CERTIFIED`), `unverified` (`SELF_REPORTED`/`UNVERIFIED`), `unknown` (`UNKNOWN`), `confirmed_gap` (`CONFIRMED_GAP`). |
| `is_hypothetical` | `bool` | Always `false` in Career Twin; `true` only inside What-If simulation responses. |

### Mandatory `SkillStatus` Enum

1. `DEMONSTRATED` — Supported by a project, practical task, or described work/internship experience.
2. `ASSESSED` — Supported by a completed practical assessment and recorded score.
3. `CERTIFIED` — Supported by a certificate or course-completion record (does not automatically imply practical mastery).
4. `SELF_REPORTED` — Listed by student without independent project/assessment/cert evidence.
5. `UNVERIFIED` — Evidence is ambiguous, contradictory, or insufficient to verify.
6. `UNKNOWN` — Profile provides no information about this skill. **CRITICAL: Never treat `UNKNOWN` as `CONFIRMED_GAP`.**
7. `CONFIRMED_GAP` — Student explicitly states lack of the skill, OR an assessment establishes the gap.

---

## 3. Approved Deterministic Scoring & Roadmap Rules (Backend-Owned)

1. **Option A Scoring + QA Sparse-Profile Safeguards:**
   - Required skills share: `0.75` of role weight; Preferred skills share: `0.25` of role weight (each weighted internally by `skill_importance` weights from `job_roles.csv`).
   - Evidence multipliers for matched skills:
     - `ASSESSED` (passed): `1.00`
     - `DEMONSTRATED`: `0.95`
     - `CERTIFIED`: `0.75`
     - `SELF_REPORTED`: `0.50`
     - `UNVERIFIED`: `0.30`
     - `CONFIRMED_GAP`: `0.00` (included in `known_weight` denominator as a confirmed lack)
     - `UNKNOWN`: Excluded from `known_weight` so absence of information is **never** penalized as a confirmed gap.
   - Distinct Metrics (never conflated):
     - `evidence_coverage` (`0.0–100.0`): `(known_weight / total_role_weight) * 100`.
     - `compatibility_score` (`0.0–100.0`): `(earned_weight / known_weight) * 100` if `known_weight > 0`, else `0.0`.
     - `confidence_score` (`0.0–100.0`): `(evidence_coverage / 100.0) * mean_extraction_confidence * 100` (reflects both coverage and evidence extraction certainty).
     - `overall_rank_score` (`0.0–100.0`): `compatibility_score * (0.25 + 0.75 * (evidence_coverage / 100.0))` when `known_weight > 0`, else `0.0` (prevents 1-skill sparse profiles from artificially topping rankings over well-evidenced matches).
     - `insufficient_evidence_warning` (`bool`): `true` whenever `evidence_coverage < 30.0`, accompanied by an explicit limitation message in `limitations`.
   - Every role match includes a non-guarantee disclaimer: *Compatibility is an evidence-based fit indicator, not a hiring probability or employability guarantee.*

2. **Learning Roadmap Rules:**
   - Source exclusively from `data/learning_resources.csv`. Never invent courses, hours, providers, or URLs.
   - Topological / prerequisite ordering: resources whose `prerequisites` are met or scheduled earlier come first.
   - Priority order: `CONFIRMED_GAP` required skills -> `UNVERIFIED`/`SELF_REPORTED` required skills -> `UNKNOWN` required skills -> preferred skills.
   - If `data/learning_resources.csv` lacks a resource for a skill, return an explicit `coverage_limitations` entry rather than fabricating one.

3. **What-If Simulation Isolation Rules:**
   - `POST /api/v1/career/simulate` operates strictly on an in-memory deep copy of the student's Career Twin.
   - Zero SQLite writes during simulation.
   - Hypothetical skills are tagged `is_hypothetical: true` and are never persisted into `GET /api/v1/career-twin/{student_id}`.

---

## 4. Approved CSV Schemas (`data/`)

Multi-value delimiter across all three CSVs: **`|`** (pipe). Proper RFC 4180 CSV quoting.

### `data/student_profiles.csv`
Columns: `student_id, education, academic_year, degree, skills, projects, certifications, experience, career_interests, learning_preferences`
- Minimum 16 diverse synthetic profiles covering strong graduates, early-year students, incomplete/sparse profiles, ambiguous/contradictory claims (e.g., claims ML expertise without ML projects), explicit gap statements, and non-CS tracks (Embedded, Robotics, IoT, VLSI, Networking, Cybersecurity).

### `data/job_roles.csv`
Columns: `role_id, role_title, role_description, required_skills, preferred_skills, skill_importance, experience_expectations, career_category`
- Must cover all 11 required categories: `Software Development`, `AI/ML`, `Data Science`, `Cybersecurity`, `Cloud Computing`, `DevOps`, `Embedded Systems`, `Robotics`, `IoT`, `Hardware/VLSI`, `Networking`.

### `data/learning_resources.csv`
Columns: `resource_id, resource_title, skill, difficulty_level, prerequisites, resource_type, estimated_hours, resource_url, learning_outcome`
- **URL Verification Policy:** Only real official documentation/course URLs that are syntax-valid (and verified or well-known canonical docs like `https://docs.python.org/3/`, `https://fastapi.tiangolo.com/`, etc.) may be populated; any unchecked URL must be left blank `""` or marked `UNVERIFIED`. Zero fabricated URLs allowed.

---

## 5. Approved REST API Contract (`/api/v1`) — `v1.0-APPROVED`

Base URL: `/api/v1` (CORS enabled for `http://localhost:5173` and `http://127.0.0.1:5173`).

1. `GET /api/v1/health` -> `{ status, app_version, contract_version, db_connected, llm_provider, llm_model, finetuned_active, datasets: { students, roles, resources } }`
2. `GET /api/v1/students` -> `{ students: StudentSummary[] }`
3. `GET /api/v1/students/{student_id}` -> `StudentProfile`
4. `POST /api/v1/students` -> `StudentProfile` (assigns `student_id` if omitted)
5. `GET /api/v1/roles` (`?category=...`) -> `{ roles: JobRole[] }`
6. `GET /api/v1/resources` (`?skill=...&difficulty_level=...`) -> `{ resources: LearningResource[] }`
7. `POST /api/v1/profile/parse` -> `{ extracted_skills: ExtractedSkill[], normalization_notes: string[], ambiguities: string[], provider_used: string }`
8. `POST /api/v1/profile/analyze` -> `{ student_id, career_twin: CareerTwin, analysis_summary: string, ambiguities: string[], provider_used: string }`
9. `POST /api/v1/career/matches` -> `{ student_id, matches: RoleMatchResult[], disclaimer: string }`
   - `RoleMatchResult`: `role_id`, `role_title`, `career_category`, `compatibility_score`, `evidence_coverage`, `confidence_score`, `overall_rank_score`, `insufficient_evidence_warning`, `matched_required`, `matched_preferred`, `unverified_or_self_reported`, `unknown_skills`, `confirmed_gaps`, `score_breakdown`, `explanation`, `limitations`.
10. `POST /api/v1/career/gaps` -> `{ student_id, role_id, role_title, requirements: RequirementGapItem[], summary: GapSummary }`
11. `POST /api/v1/career/roadmap` -> `{ student_id, role_id, total_estimated_hours, estimated_weeks, steps: RoadmapStep[], coverage_limitations: string[], explanation: string }`
12. `POST /api/v1/career/simulate` -> `{ student_id, is_hypothetical: true, persisted_to_twin: false, baseline_matches: RoleMatchResult[], simulated_matches: RoleMatchResult[], deltas: RoleDelta[] }`
13. `GET /api/v1/career-twin/{student_id}` -> `{ career_twin: CareerTwin, evidence_graph: { nodes: GraphNode[], edges: GraphEdge[] }, interview_readiness: InterviewReadinessSummary }`
    - Per Frontend/Backend agreement:
      - `GraphNode`: `{ id, label, type: "student" | "project" | "certificate" | "skill" | "experience" | "role", status?: SkillStatus, metadata: dict }`
      - `GraphEdge`: `{ id, source, target, label, weight: float }`
14. `POST /api/v1/assessment/generate` -> `{ assessment_id, student_id, questions: AssessmentQuestion[] }`
    - Per Frontend/Backend agreement:
      - `AssessmentQuestion`: `{ question_id, skill, prompt, question_type: "multiple_choice" | "short_answer" | "practical_task", options?: list[str], target_difficulty: str }`
15. `POST /api/v1/assessment/evaluate` -> `{ assessment_id, student_id, results: SkillAssessmentResult[], updated_twin: CareerTwin }`
16. `POST /api/v1/interview/readiness` -> `{ student_id, role_id, readiness_score, readiness_tier, verified_strengths, verification_needed, confirmed_gaps, unknown_areas, likely_interview_topics, preparation_actions, limitations }`

---

## 6. ML -> Backend Interface Contract (`ml/careerlm/`)

- `CareerLMClient.parse_profile(payload: dict) -> ProfileParseOutput`
- `CareerLMClient.extract_project_evidence(project_text: str) -> list[ProjectSkillEvidence]`
- `CareerLMClient.normalize_skills(raw_skills: list[str]) -> list[NormalizedSkill]`
- `CareerLMClient.explain_recommendation(facts: dict) -> GroundedExplanation`

All outputs are strictly Pydantic-validated; malformed LLM outputs retry once and safely fall back to `rule_fallback`, reporting `provider_used` truthfully.

---

## 7. Review Sign-Off Log

| Agent | Contract Version Reviewed | Status | Notes / Incorporated Resolutions |
|---|---|---|---|
| ML Engineer | `v0.1 -> v1.0` | `APPROVED` | Confirmed ~7.3 GiB free VRAM supports 4-bit QLoRA (3B–4B) + JSONL plan + fallback interface. |
| Backend Engineer | `v0.1 -> v1.0` | `APPROVED` | Incorporated `GraphNode`/`AssessmentQuestion` fields, Option A scoring, What-If isolation. (Note: CSVs will be created in Phase 2.) |
| Frontend Engineer | `v0.1 -> v1.0` | `APPROVED` | Added `GraphNode` type/metadata, `GraphEdge` label/weight, and `AssessmentQuestion` type/options. |
| QA Engineer | `v0.1 -> v1.0` | `APPROVED` | Incorporated `<30%` coverage warning, `0.25 + 0.75*cov` rank weighting, strict CSV/URL validator, What-If zero-write test, disjoint train/eval split. |
