# CareerOS — Multi-Agent Project Instructions

> **Read this file before making any changes to the project.**  
> This document is the shared source of truth for Antigravity and all four OpenCode agents.

## 1. Project objective

Build **CareerOS**, an AI-powered Student Skill and Career Intelligence Platform. It should understand student profiles, extract skills and experience, recommend suitable career pathways, identify skill gaps, and create personalized learning pathways.

The project must be a working web application with a backend that makes meaningful use of AI. It must be tested against every applicable student profile in the supplied dataset, including incomplete and ambiguous profiles.

CareerOS should be more than a generic career-recommendation chatbot. Its distinctive features are:

1. AI student-profile understanding.
2. Skill extraction and normalization.
3. Project-to-skill evidence extraction.
4. Evidence-based career matching.
5. Skill-gap analysis.
6. Personalized learning roadmaps.
7. **Career Twin** — a continuously updated structured representation of a student's skills and experience.
8. **Career What-If Simulator** — hypothetical skill additions and their effect on career compatibility.
9. **Skill Evidence Graph** — connections between projects, skills, certifications, courses, and roles.
10. Practical skill assessment.
11. Interview-readiness analysis.
12. Explainable AI recommendations.

Use synthetic data where required. Clearly document assumptions.

## 2. Team structure and ownership

There are five working agents: one Antigravity lead and four OpenCode specialists. All agents must work from the same project workspace, or use a genuinely shared coordination directory. Do not claim cross-agent communication is working if the sessions cannot access the same files.

### Antigravity — Team Leader, Architect, and Integrator

Antigravity is responsible for:

- Inspecting the existing repository and environment before changing files.
- Establishing the architecture, project structure, and shared API/data contracts.
- Assigning work and keeping tasks within the ownership boundaries below.
- Reviewing proposals and messages from all four OpenCode agents.
- Resolving disagreements and documenting decisions.
- Maintaining `TEAM_SYNC.md` as the central project coordination board.
- Monitoring integration, resolving interface mismatches, and preventing duplicated work.
- Running the complete application and end-to-end tests.
- Producing a truthful final delivery report.

**Only Antigravity edits `TEAM_SYNC.md` and records final architecture decisions in `coordination/decisions/ARCHITECTURE.md`.** Agents can propose changes in their own message files.

### Agent 1 — ML Engineer

**Owned directories:**

- `ml/`
- `training/`
- `data/training/`
- `models/`
- `scripts/ml/`
- `tests/ml/`

Responsibilities:

- Design and implement **CareerLM**, a specialized model for student skill and career intelligence.
- Inspect available hardware before selecting the exact open-source instruction model.
- Start with a manageable 3B–4B instruction model; consider a larger model only after verifying available VRAM and system memory.
- Build a high-quality supervised fine-tuning dataset in JSONL format.
- Implement a reproducible QLoRA fine-tuning pipeline using Unsloth, Hugging Face, PEFT and/or TRL where appropriate.
- Implement inference interfaces for skill extraction, skill normalization, project-to-skill interpretation, evidence classification, ambiguity handling, and structured output.
- Validate model output against a defined schema.
- Compare the base model with the fine-tuned model on held-out examples.
- Document training hardware, dependencies, training configuration, metrics, limitations, and reproduction steps.
- Provide a usable base-model or mock inference fallback so application development is not blocked while training is in progress.

CareerLM must distinguish:

- Demonstrated skills.
- Assessed skills.
- Certified skills/evidence.
- Self-reported skills.
- Unverified skills.
- Unknown skills.
- Confirmed gaps.

**Critical:** An unmentioned skill is unknown, not proof that the student lacks it. Do not claim fine-tuning completed unless training actually ran and the resulting adapter was evaluated.

### Agent 2 — Backend Engineer

**Owned directories:**

- `backend/`
- `tests/backend/`

Responsibilities:

- Build the backend using Python and FastAPI.
- Implement REST APIs, profile management, CSV ingestion/validation, normalization, database models, persistence, and error handling.
- Integrate the CareerLM inference interface without tightly coupling the backend to one model provider.
- Implement deterministic and explainable career matching.
- Implement skill-gap classification and learning-resource ranking.
- Implement Career Twin persistence and What-If simulation APIs.
- Use Pydantic for request/response validation.
- Document all API request and response schemas.

The matching engine must distinguish required skills, preferred skills, demonstrated skills, assessed skills, self-reported skills, unknown skills, unverified skills, and confirmed gaps. Compatibility scores must be calculated by documented, reproducible backend logic, not invented by the LLM. Keep compatibility, evidence coverage, and confidence as distinct concepts.

Learning recommendations must use the supplied Learning Resources CSV. Do not invent courses, resource details, or URLs.

### Agent 3 — Frontend Engineer

**Owned directories:**

- `frontend/`
- `tests/frontend/`

Responsibilities:

- Build a responsive application using React, TypeScript, and Tailwind CSS.
- Create a polished AI SaaS experience with clear typography, consistent visual hierarchy, accessible interactions, responsive layouts, and dark/light theme support where practical.
- Implement the pages and workflows below.
- Ensure every visible button and major interaction works; do not deliver a static mockup disguised as a functional application.
- Use mock data only as a temporary integration aid, then connect to the agreed backend API contract.

Required pages/workflows:

1. Landing page.
2. Student onboarding and profile entry.
3. AI profile analysis.
4. Career intelligence dashboard.
5. Career recommendations and explanations.
6. Skill Evidence Graph.
7. Skill-gap analysis.
8. Personalized learning roadmap.
9. Career Twin.
10. Career What-If Simulator.
11. Skill assessment.
12. Interview readiness.

The dashboard should show the skill portfolio, career compatibility, evidence coverage, strengths, unknown/unverified skills, confirmed gaps, and recommended learning activities.

### Agent 4 — QA, Research, and Evaluation Engineer

**Owned directories:**

- `tests/`
- `docs/`
- `evaluation/`
- `scripts/qa/`

Responsibilities:

- Act as an independent reviewer. Challenge weak assumptions rather than automatically agreeing with other agents.
- Build dataset validation, unit tests, API contract tests, frontend tests, integration tests, and end-to-end tests.
- Test incomplete and ambiguous profiles, contradictory information, unsupported claims, and unknown-versus-gap handling.
- Test the career matching algorithm and learning-resource recommendations.
- Evaluate base model vs. fine-tuned model using held-out data.
- Check schema validity, hallucination risks, security, privacy, and performance.
- Test every applicable student profile in the supplied data.
- Produce a final evaluation report with metrics, test coverage, known limitations, and unresolved defects.

Do not edit another agent's production files without first proposing the change to Antigravity. Report defects with a reproducible test case and severity.

## 3. Shared Markdown communication protocol

All agents must coordinate through project files, not only through chat/session memory.

Create and maintain this structure:

```text
CareerOS/
├── CAREEROS_TEAM_INSTRUCTIONS.md
├── TEAM_SYNC.md
├── coordination/
│   ├── messages/
│   │   ├── agent_ml.md
│   │   ├── agent_backend.md
│   │   ├── agent_frontend.md
│   │   └── agent_qa.md
│   └── decisions/
│       └── ARCHITECTURE.md
├── .opencode/
│   └── agents/
│       ├── ml-engineer.md
│       ├── backend-engineer.md
│       ├── frontend-engineer.md
│       └── qa-engineer.md
├── frontend/
├── backend/
├── ml/
├── data/
├── training/
├── tests/
├── evaluation/
├── scripts/
└── docs/
```

### Required behavior before starting work

Every agent must:

1. Read `CAREEROS_TEAM_INSTRUCTIONS.md`.
2. Read `TEAM_SYNC.md`.
3. Read `coordination/decisions/ARCHITECTURE.md`.
4. Read its own role definition under `.opencode/agents/`.
5. Read relevant messages from other agents.
6. Confirm the shared API and data contracts before implementing integrations.

### Message ownership

- ML Engineer writes to `coordination/messages/agent_ml.md`.
- Backend Engineer writes to `coordination/messages/agent_backend.md`.
- Frontend Engineer writes to `coordination/messages/agent_frontend.md`.
- QA Engineer writes to `coordination/messages/agent_qa.md`.
- Antigravity consolidates messages and is the only writer of `TEAM_SYNC.md` and final architecture decisions.

Each agent should append messages to its own file. Avoid editing another agent's message file. Do not use one file as a simultaneously edited scratchpad.

### Message template

Use this format for proposals, questions, reviews, blockers, and completion reports:

```markdown
## Message
- From: [Agent name]
- To: [Agent name or ALL]
- Topic: [Subject]
- Status: [PROPOSAL / QUESTION / REVIEW / BLOCKER / COMPLETED]
- Date/time: [Local timestamp]

### Context
[Explain the issue or work completed.]

### Proposal
[Suggest the solution, or summarize the result.]

### Technical reasoning
[Explain why this is appropriate.]

### Impact
[List affected components, files, APIs, schemas, or tests.]

### Response required
[Specify who should respond and what decision is required.]

### Final result
[Leave empty until the discussion is resolved; Antigravity may summarize the decision here or in the decision log.]
```

### Communication rules

- Read relevant messages before beginning dependent work and re-check them when integration questions arise.
- Write important technical proposals and questions to the agent's own message file.
- Review relevant proposals from other agents and respond to requests directed to your component.
- Report blockers immediately.
- Antigravity must review messages, resolve conflicts, and record accepted decisions in the architecture decision log and central board.
- Agents must not silently implement conflicting API schemas or change shared interfaces without approval.
- Keep messages concise, actionable, and specific about impacted files and interfaces.
- Markdown communication is file-based coordination, not automatic real-time messaging. Agents must actually read and update the files.

## 4. Central status board: `TEAM_SYNC.md`

Antigravity must create and maintain this file. It should include:

- Project objective and current phase.
- Architecture summary and links to decision records.
- Agent assignments and owned directories.
- Status for each workstream: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `IN REVIEW`, or `DONE`.
- Completed, in-progress, and pending tasks.
- Shared API contracts and schema versions.
- Dataset status and assumptions.
- Model/training status, including whether training has actually completed.
- Open questions, disagreements, and blockers.
- Integration status and latest test results.
- Next actions, owner, and dependencies.

Only Antigravity edits this file. Agent updates should be submitted through the individual message files.

## 5. Architecture and API contract

Agree the architecture and API contract before substantial parallel implementation. Record the approved version in `coordination/decisions/ARCHITECTURE.md`.

Suggested architecture:

- Frontend: React + TypeScript + Tailwind CSS.
- Backend: Python + FastAPI + Pydantic.
- Data processing: Pandas.
- Database: SQLite for a simple local MVP; use migrations and keep persistence behind a service/repository boundary.
- AI: CareerLM inference service with a provider/model abstraction and a fallback.
- Matching: deterministic Python algorithm.
- Training: Unsloth + QLoRA + Hugging Face ecosystem where supported by the selected model and hardware.

Suggested API endpoints:

```text
GET  /api/v1/health
GET  /api/v1/roles
GET  /api/v1/resources
POST /api/v1/profile/parse
POST /api/v1/profile/analyze
POST /api/v1/career/matches
POST /api/v1/career/gaps
POST /api/v1/career/roadmap
POST /api/v1/career/simulate
GET  /api/v1/career-twin/{student_id}
POST /api/v1/assessment/generate
POST /api/v1/assessment/evaluate
```

These are proposed endpoints, not an immutable requirement. Antigravity must coordinate with the frontend, backend, and ML agents, agree exact request/response schemas, document them, and version any changes. Use Pydantic models. The frontend and ML agent must follow the approved contract.

## 6. Required CSV datasets

Create, validate, and document these three CSV files. Use consistent canonical skill names and realistic synthetic examples.

### `data/student_profiles.csv`

Suggested columns:

- `student_id`
- `education`
- `academic_year`
- `degree`
- `skills`
- `projects`
- `certifications`
- `experience`
- `career_interests`
- `learning_preferences`

Include varied student backgrounds, levels of experience, interests, and completeness. Do not make all synthetic students unusually strong or similar.

### `data/job_roles.csv`

Suggested columns:

- `role_id`
- `role_title`
- `role_description`
- `required_skills`
- `preferred_skills`
- `skill_importance`
- `experience_expectations`
- `career_category`

Include roles from software development, AI/ML, data science, cybersecurity, cloud computing, DevOps, embedded systems, robotics, IoT, hardware/VLSI, and networking.

### `data/learning_resources.csv`

Suggested columns:

- `resource_id`
- `resource_title`
- `skill`
- `difficulty_level`
- `prerequisites`
- `resource_type`
- `estimated_hours`
- `resource_url`
- `learning_outcome`

Use real and checked resource URLs when available. Never fabricate course links or claim an unverified resource is official. Record unavailable URLs as blank or explicitly mark them unverified.

### Dataset assumptions and validation

- Document whether data is synthetic or sourced.
- Define delimiters and data types for multi-valued CSV fields.
- Check duplicate IDs, missing required fields, invalid levels, inconsistent skill aliases, and broken or unverified URLs.
- Keep training examples separate from supplied application profiles where necessary.

## 7. Career intelligence and evidence semantics

For each extracted skill, store at least:

- Canonical skill name.
- Evidence description or quotation/reference.
- Evidence source (project, course, certificate, assessment, experience, or self-report).
- Evidence type/status.
- Proficiency information, only when established.
- Extraction confidence, where applicable.
- Verification status.

Use these semantics consistently:

| Status | Meaning |
|---|---|
| `DEMONSTRATED` | Supported by a project, practical task, or described experience. Do not overstate the depth of proficiency. |
| `ASSESSED` | Supported by an actual assessment and its recorded result. |
| `CERTIFIED` | Supported by a certificate or course-completion record. Certification does not automatically prove practical proficiency. |
| `SELF_REPORTED` | The student claims the skill, but independent evidence is unavailable. |
| `UNVERIFIED` | Evidence is insufficient or has not been checked. |
| `UNKNOWN` | The profile does not provide enough information to determine the student's status. |
| `CONFIRMED_GAP` | The student explicitly reports not knowing the skill, or an appropriate assessment provides sufficient evidence of a gap. |

**Never convert absence of information into a confirmed gap.** Missing, unknown, unverified, and confirmed-gap states must remain distinct in APIs, scoring, explanations, and the UI.

For every recommended role, explain:

- Why it was recommended.
- Which requirements have supporting evidence.
- Which preferred skills are present.
- Which requirements are unknown or unverified.
- Which confirmed gaps exist.
- How the compatibility score was calculated.
- How much evidence supports the evaluation and what its limitations are.

Do not imply that a compatibility score is a hiring probability or guarantee of employability.

## 8. Matching, gap, and learning logic

The backend must own deterministic career scoring and requirement comparisons. Document the scoring formula, weights, treatment of unknowns, and any normalization. Avoid penalizing unknown skills as though they were confirmed gaps. Report evidence coverage separately from role compatibility.

The learning recommendation engine must:

- Use only resources from the supplied Learning Resources CSV.
- Consider target role, known skills, unknown requirements, confirmed gaps, prerequisites, difficulty, and estimated study hours.
- Respect prerequisites when ordering resources.
- Explain why each resource is recommended.
- Avoid inventing courses, providers, estimated hours, outcomes, or URLs.
- Make limitations clear when the dataset does not contain a suitable resource.

For What-If simulations, label added skills as **hypothetical**. Do not write hypothetical skills into the student's verified Career Twin or treat them as achieved evidence.

## 9. CareerLM model integration and fine-tuning

CareerLM should specialize in:

- Natural-language profile extraction.
- Skill normalization.
- Project-to-skill interpretation.
- Evidence extraction and categorization.
- Ambiguity and incomplete-profile handling.
- Structured, evidence-grounded explanations based on supplied facts.

The deterministic backend should own:

- Career compatibility calculations.
- Role requirement comparisons.
- Gap classification.
- Learning-resource ranking.
- Roadmap scheduling.

Do not ask the LLM to invent numerical scores, evidence, qualifications, or resources. Validate all LLM output against schemas and handle malformed output safely.

### Fine-tuning data

The three application CSV files are reference data; they are not automatically a supervised fine-tuning dataset. Build a separate reviewed JSONL dataset with diverse input/output examples for each supported task.

Potential initial dataset target (adjust based on quality and time):

- 150 profile-extraction examples.
- 200 project-to-skill examples.
- 150 skill-normalization examples.
- 150 incomplete/ambiguous-profile examples.
- 150 evidence-grounded explanation examples.

These counts are targets, not guaranteed minimums. Quality, coverage, and consistency matter more than raw volume. Review synthetic examples and avoid training on evaluation/test examples. Split by underlying student/profile or scenario to reduce leakage.

### Fine-tuning requirements

- Inspect available GPU, VRAM, RAM, disk, driver, and CUDA/PyTorch compatibility.
- Select a model with a license suitable for the project and document it.
- Prefer QLoRA for a constrained GPU environment, subject to compatibility checks.
- Record model ID/revision, dataset version, random seed, training configuration, dependency versions, and evaluation metrics.
- Save adapters and provide exact reproduction instructions.
- Compare the base model and fine-tuned model on a fixed held-out evaluation set.
- Do not present a mock model, prompt-only configuration, or untrained adapter as a fine-tuned model.
- Keep a functional fallback so the rest of the project can be developed and demonstrated if local fine-tuning is not feasible in time.

## 10. Development phases

### Phase 1 — Repository inspection and architecture

- Inspect the repository, runtime, and available hardware.
- Preserve useful existing work.
- Create the coordination files and OpenCode role definitions.
- Agree the application architecture, data schemas, and API contract.
- Record assumptions and unresolved questions.

### Phase 2 — Parallel implementation

After contracts are approved:

- ML Engineer: datasets, training pipeline, inference interface, and model evaluation.
- Backend Engineer: FastAPI, persistence, profile processing, matching, gap analysis, and learning engine.
- Frontend Engineer: UI pages, interactions, and API integration using the agreed contract.
- QA Engineer: test plans, dataset checks, API tests, evaluation cases, and regression tests.
- Antigravity: coordination, architecture oversight, interface review, and integration planning.

### Phase 3 — Integration

- Connect CareerLM or its documented fallback to the backend.
- Connect frontend to backend.
- Integrate and validate all three CSV files.
- Integrate Career Twin and What-If simulation.
- Resolve API/schema mismatches through the decision process.

### Phase 4 — Testing and evaluation

- Run unit, API-contract, integration, and end-to-end tests.
- Test all applicable supplied student profiles.
- Test incomplete, ambiguous, contradictory, and sparse profiles.
- Test unknown-versus-confirmed-gap classification.
- Evaluate model extraction and evidence performance.
- Verify learning resources against the CSV.
- Fix defects and rerun affected tests.

### Phase 5 — Final delivery

Deliver:

- Complete source code.
- Three validated CSV datasets.
- Fine-tuning dataset and dataset documentation.
- Reproducible training scripts/configuration.
- Model adapters, if training was completed and artifacts can be included.
- Model evaluation report.
- Working frontend and backend.
- API documentation.
- `README.md` and `.env.example`.
- Setup, run, and deployment instructions.
- Architecture and assumptions documentation.
- Demo-ready synthetic student profiles.

## 11. Engineering and safety rules

1. Inspect before editing; preserve existing useful work.
2. Keep code ownership within the assigned directories.
3. Do not let two agents edit the same production file concurrently.
4. Use stubs or mocks temporarily when a dependency is not ready, and label them clearly.
5. Do not overwrite teammates' work.
6. Do not silently change shared schemas, API routes, or database contracts.
7. Do not hardcode API keys, tokens, or passwords. Use environment variables and provide `.env.example` with placeholders only.
8. Do not commit secrets or student personal data.
9. Add input validation, error handling, logging, and reasonable timeouts.
10. Do not claim tests passed unless they were actually run.
11. Do not claim training completed unless it actually ran and was evaluated.
12. Do not fabricate resource links, evidence, qualifications, model metrics, or implemented features.
13. Keep the app runnable throughout development.
14. Avoid unnecessary dependencies and document required setup.
15. If a feature cannot be completed, report it accurately and provide a clear limitation or fallback.
16. QA should report issues with reproducible steps and severity.
17. Antigravity must ensure the final product is one integrated application, not five disconnected implementations.

## 12. OpenCode agent setup

Create project-specific agent definitions under `.opencode/agents/`:

- `ml-engineer.md`
- `backend-engineer.md`
- `frontend-engineer.md`
- `qa-engineer.md`

Each definition must include the relevant role, responsibilities, owned directories, required initial reading, communication rules, and completion-report format from this document.

Open four separate OpenCode sessions from the same CareerOS project directory and assign one role per session. If Antigravity can launch or delegate to these sessions through available tooling, use that capability. Otherwise, give the operator exact instructions for starting the four sessions. Never claim external agents were launched unless they actually were.

## 13. Completion report

At the end of the project, Antigravity must provide a truthful report containing:

1. What works end-to-end.
2. What was tested and the actual test results.
3. Which student profiles were tested.
4. Whether CareerLM was actually fine-tuned; if yes, model, method, dataset, configuration, and evaluation results.
5. What uses a fallback or mock implementation.
6. What remains incomplete.
7. Known limitations and risks.
8. Exact instructions to install dependencies and run the project.
9. Exact instructions to reproduce model training and evaluation.
10. Deployment instructions, if deployment was actually configured and tested.

## 14. First actions — start here

Antigravity must begin by:

1. Inspecting the current repository and environment.
2. Creating `TEAM_SYNC.md` from the requirements in Section 4.
3. Creating the four agent message files under `coordination/messages/`.
4. Creating `coordination/decisions/ARCHITECTURE.md` with initial proposals clearly marked as proposals until agreed.
5. Creating the four OpenCode role definitions under `.opencode/agents/`.
6. Checking whether all five sessions can access the same workspace and coordination files.
7. Agreeing the API contract, data schemas, and directory ownership with the agents.
8. Starting parallel implementation only after the shared contracts are agreed.

**Final objective:** Build one cohesive, functional, testable CareerOS platform. The agents must communicate through the shared Markdown files, challenge technical decisions, resolve integration issues, and report the real state of the implementation. Do not stop after producing a plan; proceed to implementation within the available environment and permissions.
