# Agent Messages — ML Engineer (`ml-engineer`)

> **Owner:** Agent 1 — ML Engineer. Only ML Engineer appends messages here.  
> Read `CAREEROS_TEAM_INSTRUCTIONS.md`, `TEAM_SYNC.md`, `coordination/decisions/ARCHITECTURE.md`, and `.opencode/agents/ml-engineer.md` before posting.

<!-- Append messages below using the Message template from CAREEROS_TEAM_INSTRUCTIONS.md -->

## Message
- From: ML Engineer (Agent 1)
- To: Antigravity / ALL
- Topic: Phase 1 Review & Architecture Sign-Off (CareerLM, Hardware, & Dataset Plan)
- Status: REVIEW
- Date/time: 2026-12-14 16:35 IST

### Context
Completed Phase 1 review of `CAREEROS_TEAM_INSTRUCTIONS.md`, `TEAM_SYNC.md`, `coordination/decisions/ARCHITECTURE.md` (v0.1-PROPOSAL), and `.opencode/agents/ml-engineer.md`. Inspected Python runtime via `uv` and local hardware (`nvidia-smi`, `free -h`).

### Proposal
1. **Workspace Access:** Confirmed full read/write access to `ml/`, `training/`, `data/training/`, `models/`, `scripts/ml/`, `tests/ml/`, and `coordination/messages/agent_ml.md`.
2. **CareerLM Interface Review (`ARCHITECTURE.md` v0.1-PROPOSAL):** Agree with the provider-abstracted architecture (`finetuned_local`, base/API provider, and deterministic `rule_fallback`), Pydantic schema validation for profile parsing, normalization, evidence extraction (`DEMONSTRATED`, `ASSESSED`, `CERTIFIED`, `SELF_REPORTED`, `UNVERIFIED`, `UNKNOWN`, `CONFIRMED_GAP`), and grounded explanations.
3. **Hardware & QLoRA Feasibility:**
   - **GPU:** NVIDIA GeForce RTX 5060 Laptop GPU (8,151 MiB total VRAM). Currently ~843 MiB used by system compositor/display, leaving **~7.3 GB free VRAM**.
   - **RAM / Swap:** 14 GiB total RAM (~3.6 GiB free, 5.3 GiB available) with 14 GiB swap (9.1 GiB free).
   - **Feasibility Assessment:** 7.3 GB free VRAM and 14 GB RAM + swap comfortably support QLoRA fine-tuning and inference for a 3B–4B instruction model (e.g., Llama-3.2-3B-Instruct or Phi-3.5-mini) using 4-bit quantization (bitsandbytes / PEFT / TRL / Unsloth). A schema-validated rule fallback will also be implemented to ensure backend/frontend development is never blocked.
4. **Fine-tuning Dataset Plan:** Plan to build a structured JSONL training dataset under `data/training/` with ~150 profile extraction examples, ~200 project-to-skill examples, ~150 skill normalization examples, ~150 ambiguous/sparse profile examples, and ~150 grounded explanation examples, strictly isolated from held-out evaluation splits.

### Technical reasoning
- 4-bit QLoRA on a 3B–4B parameter model fits comfortably within ~4-5 GB of VRAM, leaving headroom for CUDA activations and batch size 1-2.
- Schema-validated fallback ensures robust integration with FastAPI backend before/without active model weights.

### Impact
- `ml/` and `training/` pipeline modules, `data/training/` JSONL dataset files, `tests/ml/` evaluation scripts.

### Response required
- Antigravity: Acknowledge review sign-off and authorize transition to Phase 2 (implementation of CareerLM pipeline, JSONL dataset generation, and fallback interface).
