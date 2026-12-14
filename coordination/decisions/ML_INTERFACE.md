# CareerOS — Frozen Integration Spec (lead ruling, 2026-12-14)

> Owner: Antigravity (lead). This file resolves open questions in `ARCHITECTURE.md` v0.1 and is
> **binding** for Backend, ML, Frontend, and QA until superseded. Do not edit; propose changes in
> your own `coordination/messages/agent_*.md`.

## 0. Data (already normalized — read-only)

- `data/student_profiles.csv` — comma CSV, `|` multi-value, 20 rows. Columns:
  `student_id, education, academic_year, degree, skills, projects, certifications, experience, career_interests, learning_preferences`
- `data/job_roles.csv` — 26 rows. Columns:
  `role_id, role_title, role_description, required_skills, preferred_skills, skill_importance, experience_expectations, career_category`
  - `required_skills` / `preferred_skills`: `|`-separated canonical skill names.
  - `skill_importance`: `|`-separated `Skill:weight` with weight in (0, 1]. Contains required then preferred.
- `data/learning_resources.csv` — 136 rows. Columns:
  `resource_id, resource_title, skill, difficulty_level, prerequisites, resource_type, estimated_hours, resource_url, learning_outcome`
  - `prerequisites`: `|`-separated canonical skills (may be empty).
  - `difficulty_level`: `Beginner|Intermediate|Advanced`. `resource_type`: `Course|Documentation|Tutorial|Lab|Book|Guide|Interactive`.
- `data/skill_taxonomy.json` — version 1.1.0, 177 skills: `{id, name, category, aliases}`.
  Canonical skill matching is case-insensitive on `name` or any `alias`.

Do not modify these files; both apps must load them from the repo root.

## 1. Scoring (Option A — final)

Per role, per skill `s`: `share(s) = 0.75 * w(s)/W_req` if required, else `0.25 * w(s)/W_pref`,
where `w` comes from `skill_importance` and `W_*` is the group weight sum. `total_weight` = 1.0
(0.75 + 0.25 when both groups non-empty; if a group is empty the other group gets its full share).

Evidence multipliers: `ASSESSED` 1.00, `DEMONSTRATED` 0.95, `CERTIFIED` 0.75, `SELF_REPORTED` 0.50,
`UNVERIFIED` 0.30, `CONFIRMED_GAP` 0.00, `UNKNOWN` -> excluded from `known_weight`.

- `known_weight` = sum of shares of skills whose status is not `UNKNOWN`.
- `earned_weight` = sum of `share(s) * multiplier(status(s))` over non-`UNKNOWN` skills.
- `compatibility_score` = `100 * earned_weight / known_weight` if `known_weight > 0` else `0.0`.
- `evidence_coverage` = `100 * known_weight / total_weight` (0..100).
- `confidence_score` = `evidence_coverage * mean(extraction_confidence of matched skills)` (0..100;
  when there are no matched skills use `0`).
- `overall_rank_score` = `compatibility_score * (0.4 + 0.6 * evidence_coverage / 100)`; sort matches by it.
- Never treat `UNKNOWN` as `CONFIRMED_GAP`. Always return both scores plus a `disclaimer`:
  "Compatibility is an evidence-based fit indicator, not a hiring probability or employability guarantee."

Status precedence when one skill has multiple evidences (highest wins):
`ASSESSED > DEMONSTRATED > CERTIFIED > SELF_REPORTED > UNVERIFIED > UNKNOWN > CONFIRMED_GAP` is **wrong** for
gaps: an explicit "no experience with X" statement must yield `CONFIRMED_GAP` even if X was also listed
elsewhere only if no positive evidence exists; any positive evidence wins over `CONFIRMED_GAP`.

## 2. CareerLM interface (frozen)

Package importable as `careerlm` after adding `<repo>/ml` to `sys.path` (backend bridge does this).
`import careerlm` must also work with `<repo>` on `sys.path`.

```python
# ml/careerlm/__init__.py
from .client import CareerLMClient, get_client
from .schemas import (SkillStatus, EvidenceSource, VerificationStatus, ExtractedSkill,
                      ProfileParseOutput, ProjectSkillEvidence, NormalizedSkill, GroundedExplanation)

class CareerLMClient:
    def __init__(self, provider: str | None = None): ...
    @property
    def provider_used(self) -> str: ...   # one of: finetuned_local | base_llm | openai_compatible | rule_fallback
    def parse_profile(self, text_or_fields: str | dict) -> ProfileParseOutput: ...
    def extract_project_evidence(self, project_text: str) -> list[ProjectSkillEvidence]: ...
    def normalize_skills(self, raw_skills: list[str]) -> list[NormalizedSkill]: ...
    def explain_recommendation(self, facts: dict) -> GroundedExplanation: ...

def get_client() -> CareerLMClient: ...  # process-wide singleton honoring CAREERLM_PROVIDER env
```

### Schemas (`ml/careerlm/schemas.py`, Pydantic v2)

```python
class SkillStatus(str, Enum): DEMONSTRATED, ASSESSED, CERTIFIED, SELF_REPORTED, UNVERIFIED, UNKNOWN, CONFIRMED_GAP
class EvidenceSource(str, Enum): project, course, certificate, assessment, experience, self_report, inferred_missing
class VerificationStatus(str, Enum): verified, unverified, unknown, confirmed_gap

class NormalizedSkill(BaseModel):
    raw: str; canonical_skill: str | None; matched: bool
    extraction_confidence: float  # 0..1
    notes: list[str] = []

class ProjectSkillEvidence(BaseModel):
    canonical_skill: str; evidence_description: str; evidence_status: SkillStatus
    proficiency_level: str | None; extraction_confidence: float

class ExtractedSkill(BaseModel):
    canonical_skill: str; raw_mentions: list[str]
    evidence_status: SkillStatus; evidence_source: EvidenceSource
    evidence_description: str; proficiency_level: str | None
    extraction_confidence: float; verification_status: VerificationStatus
    is_hypothetical: bool = False

class ProfileParseOutput(BaseModel):
    extracted_skills: list[ExtractedSkill]
    normalization_notes: list[str] = []
    ambiguities: list[str] = []
    provider_used: str

class GroundedExplanation(BaseModel):
    summary: str; evidence_points: list[str] = []; limitations: list[str] = []
    provider_used: str
```

Rules:
- `verification_status` derives from status: verified for `ASSESSED|DEMONSTRATED|CERTIFIED`,
  unverified for `SELF_REPORTED|UNVERIFIED`, `unknown` for `UNKNOWN`, `confirmed_gap` for `CONFIRMED_GAP`.
- Providers: `rule_fallback` (always available, deterministic, taxonomy-driven), `openai_compatible`
  (env `CAREERLM_OPENAI_BASE_URL/_API_KEY/_MODEL/_TIMEOUT_SECONDS`, OpenAI chat-completions JSON mode),
  `finetuned_local` (optional PEFT adapter at `CAREERLM_ADAPTER_PATH`), `base_llm`
  (env `CAREERLM_BASE_MODEL`). Any provider error/timeout/invalid JSON -> one repair retry -> fall
  back to `rule_fallback` and report `provider_used="rule_fallback"` truthfully. `auto` prefers
  finetuned_local if adapter dir exists, else openai_compatible if base URL set, else rule_fallback.
- The LLM must never invent skills not present in input text, scores, URLs, or metrics.
- Explanations must be grounded only in the supplied `facts` dict.

## 3. Backend ↔ ML bridge

`backend/app/services/careerlm_bridge.py` inserts `<repo>/ml` into `sys.path` (repo root =
`Path(__file__).resolve().parents[2]`) and exposes `get_careerlm()`. Import failure must degrade to
an internal minimal rule fallback, never crash the API. Do not vendor a second full copy of the ML package.

## 4. API contract (v0.1, all under `/api/v1`)

Exact paths/fields as `ARCHITECTURE.md` §5, with these rulings:

- `GET /health`: `{status, app_version, contract_version:"0.1", db_connected, llm_provider, llm_model, finetuned_active, datasets:{students,roles,resources}}`.
- `GET /roles`: also return `skill_importance` parsed as `dict[str,float]`.
- `GraphNode`: `{id, label, type, metadata}` where type ∈ `student|project|certificate|skill|experience|role`; `GraphEdge`: `{source, target, label, weight}`.
- `AssessmentQuestion`: `{question_id, skill, question_type: multiple_choice|short_answer|practical_task, prompt, options: list[str] = [], difficulty}` (no correct answer exposed).
- `RoleMatchResult`: `{role_id, role_title, career_category, compatibility_score, evidence_coverage, confidence_score, overall_rank_score, matched_required, matched_preferred, unverified_or_self_reported, unknown_skills, confirmed_gaps, score_breakdown, explanation, limitations}`.
- `RoleMatchResult.score_breakdown`: `{total_weight, known_weight, earned_weight, per_skill:[{skill, group, weight, share, status, multiplier, contribution}]}`.
- `POST /career/roadmap`: `weekly_hours` default 10; steps ordered confirmed gaps -> unverified/self-reported -> unknown required -> preferred, then prerequisite topo-sort; `estimated_weeks = ceil(total_estimated_hours / weekly_hours)`.
- `POST /career/simulate`: never persists; `hypothetical_skills` items `{skill, simulated_status?}` default `DEMONSTRATED`; `deltas` items `{role_id, role_title, before_compatibility, after_compatibility, delta, before_coverage, after_coverage}`.
- `POST /assessment/evaluate`: deterministic keyword-based scoring; score >= 60 -> `ASSESSED`, else `CONFIRMED_GAP`, persist updated twin when `persist=True` (default true).
- `GET /career-twin/{student_id}`: include `career_twin`, `evidence_graph`, `interview_readiness`.
- Interview readiness: `readiness_score` = 100 * (0.5 * verified_required_share + 0.3 * evidence_coverage/100 + 0.2 * assessment_pass_rate); tiers `Not ready` <40, `Developing` 40–59.9, `Interview-ready` 60–79.9, `Strong` >=80.
- Every endpoint returns 404 for unknown `student_id`/`role_id`, 422 for invalid payloads, and CORS allows `CAREEROS_CORS_ORIGINS`.

## 5. Truthfulness rules

- No fabricated resources/URLs/metrics; no claimed fine-tuning unless it actually ran.
- `README.md`/`TEAM_SYNC.md` claims must match reality; QA verifies.
- All generated data is synthetic and labelled as such.
