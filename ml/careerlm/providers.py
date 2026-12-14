"""LLM providers (openai_compatible, base_llm, finetuned_local) with strict Pydantic validation and fallback."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests

from .rule_fallback import RuleFallbackEngine
from .schemas import (
    EvidenceSource,
    ExtractedSkill,
    GroundedExplanation,
    ProfileParseOutput,
    SkillStatus,
    status_to_verification,
)
from .taxonomy import SkillTaxonomy, get_taxonomy


def _extract_json_block(raw: str) -> Any:
    text = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        obj_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
        if obj_match:
            return json.loads(obj_match.group(1))
        raise


def _coerce_status(raw_status: Any) -> SkillStatus:
    s = str(raw_status or "SELF_REPORTED").strip().upper().replace(" ", "_").replace("-", "_")
    aliases = {
        "VERIFIED": "DEMONSTRATED",
        "PROJECT": "DEMONSTRATED",
        "GAP": "CONFIRMED_GAP",
        "MISSING": "UNKNOWN",
    }
    s = aliases.get(s, s)
    try:
        return SkillStatus(s)
    except ValueError:
        return SkillStatus.UNVERIFIED


def _coerce_source(raw_source: Any) -> EvidenceSource:
    s = str(raw_source or "self_report").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {
        "projects": "project",
        "work": "experience",
        "internship": "experience",
        "certification": "certificate",
        "cert": "certificate",
        "self_reported": "self_report",
        "resume": "self_report",
    }
    s = aliases.get(s, s)
    try:
        return EvidenceSource(s)
    except ValueError:
        return EvidenceSource.self_report


def _build_profile_prompt(taxonomy: SkillTaxonomy) -> str:
    allowed_skills = ", ".join(taxonomy.canonical_names[:90])
    return (
        "You are CareerLM, a strict student skill & evidence extractor. "
        "Extract ONLY skills explicitly mentioned in the input. Never invent unmentioned skills, scores, or URLs. "
        "Valid evidence_status values: DEMONSTRATED, ASSESSED, CERTIFIED, SELF_REPORTED, UNVERIFIED, UNKNOWN, CONFIRMED_GAP. "
        "Valid evidence_source values: project, course, certificate, assessment, experience, self_report. "
        "RULES: (1) Only mark DEMONSTRATED if supported by a concrete project, internship, or practical task; "
        "if a skill is merely listed (e.g. 'Listed X' or in a skills list without project proof), mark SELF_REPORTED with evidence_source='self_report'. "
        "(2) Mark in-progress certifications as UNVERIFIED. "
        "(3) Unmentioned skills are UNKNOWN (omit them); ONLY mark CONFIRMED_GAP if the student explicitly says they lack/never used the skill. "
        "Return ONLY valid JSON: {\"extracted_skills\": [{\"canonical_skill\": str, \"raw_mentions\": [str], "
        "\"evidence_status\": str, \"evidence_source\": str, \"evidence_description\": str, "
        "\"proficiency_level\": \"beginner\"|\"intermediate\"|\"advanced\"|null, \"extraction_confidence\": float}], "
        "\"normalization_notes\": [str], \"ambiguities\": [str]}. "
        f"Canonical skill names include: {allowed_skills}."
    )


def _validate_llm_profile_output(
    parsed: dict[str, Any],
    raw_input: str,
    taxonomy: SkillTaxonomy,
    baseline: ProfileParseOutput,
    provider_name: str,
) -> tuple[ProfileParseOutput, bool]:
    by_skill: dict[str, ExtractedSkill] = {}
    input_lower = raw_input.lower()
    for item in parsed.get("extracted_skills", []):
        norm = taxonomy.normalize_one(str(item.get("canonical_skill", "")))
        if not norm.matched or not norm.canonical_skill:
            continue
        mentions = [str(m) for m in item.get("raw_mentions", []) if str(m).strip()]
        if not any(m.lower() in input_lower for m in ([norm.canonical_skill] + mentions)):
            if norm.canonical_skill.lower() not in input_lower:
                continue
        status = _coerce_status(item.get("evidence_status"))
        source = _coerce_source(item.get("evidence_source"))
        conf = max(0.0, min(1.0, float(item.get("extraction_confidence", 0.85))))
        prof_raw = item.get("proficiency_level")
        prof = str(prof_raw).lower() if prof_raw in ("beginner", "intermediate", "advanced") else None
        if norm.canonical_skill not in by_skill:
            by_skill[norm.canonical_skill] = ExtractedSkill(
                canonical_skill=norm.canonical_skill,
                raw_mentions=mentions or [norm.canonical_skill],
                evidence_status=status,
                evidence_source=source,
                evidence_description=str(item.get("evidence_description") or "Extracted by CareerLM"),
                proficiency_level=prof,
                extraction_confidence=round(conf, 3),
                verification_status=status_to_verification(status),
                is_hypothetical=False,
            )

    for b_sk in baseline.extracted_skills:
        if b_sk.canonical_skill not in by_skill:
            by_skill[b_sk.canonical_skill] = b_sk
        elif b_sk.evidence_status == SkillStatus.CONFIRMED_GAP and by_skill[b_sk.canonical_skill].evidence_status != SkillStatus.CONFIRMED_GAP:
            if by_skill[b_sk.canonical_skill].evidence_status in (SkillStatus.UNKNOWN, SkillStatus.UNVERIFIED):
                by_skill[b_sk.canonical_skill] = b_sk

    validated_skills = sorted(by_skill.values(), key=lambda s: s.canonical_skill)
    if not validated_skills and baseline.extracted_skills:
        return baseline, False

    merged_ambiguities = list(
        dict.fromkeys([str(x) for x in parsed.get("ambiguities", []) if str(x).strip()] + baseline.ambiguities)
    )
    return (
        ProfileParseOutput(
            extracted_skills=validated_skills,
            normalization_notes=list(
                dict.fromkeys([str(x) for x in parsed.get("normalization_notes", [])] + baseline.normalization_notes)
            ),
            ambiguities=merged_ambiguities,
            provider_used=provider_name,
        ),
        True,
    )


class OpenAICompatibleProvider:
    """Calls an OpenAI-compatible /v1/chat/completions endpoint with schema repair & fallback."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: float = 20.0,
        taxonomy: SkillTaxonomy | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or "lm-studio"
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.taxonomy = taxonomy or get_taxonomy()
        self.fallback = RuleFallbackEngine(self.taxonomy)

    def _chat_json(self, system_prompt: str, user_prompt: str) -> Any:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "max_tokens": 900,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        try:
            return _extract_json_block(content)
        except Exception:
            repair_payload = {
                "model": self.model,
                "temperature": 0.0,
                "max_tokens": 900,
                "messages": [
                    {"role": "system", "content": "Return ONLY valid JSON matching the requested schema. No prose."},
                    {"role": "user", "content": f"Fix this into valid JSON:\n{content}"},
                ],
            }
            resp2 = requests.post(url, headers=headers, json=repair_payload, timeout=self.timeout_seconds)
            resp2.raise_for_status()
            return _extract_json_block(resp2.json()["choices"][0]["message"]["content"])

    def parse_profile(self, text_or_fields: str | dict[str, Any]) -> tuple[ProfileParseOutput, bool]:
        baseline = self.fallback.parse_profile(text_or_fields)
        raw_input = json.dumps(text_or_fields, ensure_ascii=False) if isinstance(text_or_fields, dict) else text_or_fields
        try:
            parsed = self._chat_json(_build_profile_prompt(self.taxonomy), raw_input)
            return _validate_llm_profile_output(parsed, raw_input, self.taxonomy, baseline, "openai_compatible")
        except Exception:
            return baseline, False

    def explain_recommendation(self, facts: dict[str, Any]) -> tuple[GroundedExplanation, bool]:
        baseline = self.fallback.explain_recommendation(facts)
        sys_prompt = (
            "You are CareerLM. Summarize the supplied role compatibility facts faithfully. "
            "Do NOT invent any numbers, skills, URLs, or hiring guarantees. "
            "Return JSON: {\"summary\": str, \"evidence_points\": [str], \"limitations\": [str]}."
        )
        try:
            parsed = self._chat_json(sys_prompt, json.dumps(facts, ensure_ascii=False))
            return (
                GroundedExplanation(
                    summary=str(parsed["summary"]),
                    evidence_points=[str(x) for x in parsed.get("evidence_points", [])],
                    limitations=[str(x) for x in parsed.get("limitations", [])],
                    provider_used="openai_compatible",
                ),
                True,
            )
        except Exception:
            return baseline, False


class LocalTransformersProvider:
    """Local Hugging Face / QLoRA PEFT adapter inference provider (finetuned_local or base_llm)."""

    def __init__(self, base_model: str, adapter_path: str | None = None, taxonomy: SkillTaxonomy | None = None) -> None:
        self.base_model = base_model
        self.adapter_path = adapter_path
        self.taxonomy = taxonomy or get_taxonomy()
        self.fallback = RuleFallbackEngine(self.taxonomy)
        self._model = None
        self._tokenizer = None
        self._load_error: str | None = None
        self.mode_name = "finetuned_local" if (adapter_path and Path(adapter_path).exists()) else "base_llm"

    def _ensure_loaded(self) -> bool:
        if self._model is not None and self._tokenizer is not None:
            return True
        if self._load_error is not None:
            return False
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

            kwargs: dict[str, Any] = {"device_map": "auto"}
            if torch.cuda.is_available():
                if "bnb-4bit" not in self.base_model.lower():
                    kwargs["quantization_config"] = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_quant_type="nf4",
                        bnb_4bit_use_double_quant=True,
                        bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
                    )
                else:
                    kwargs["torch_dtype"] = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

            if self.adapter_path and Path(self.adapter_path).exists():
                from peft import PeftModel

                tok = AutoTokenizer.from_pretrained(self.adapter_path)
                base = AutoModelForCausalLM.from_pretrained(self.base_model, **kwargs)
                model = PeftModel.from_pretrained(base, self.adapter_path)
            else:
                tok = AutoTokenizer.from_pretrained(self.base_model)
                model = AutoModelForCausalLM.from_pretrained(self.base_model, **kwargs)
            model.eval()
            self._tokenizer = tok
            self._model = model
            return True
        except Exception as exc:
            self._load_error = str(exc)
            return False

    def generate_json(self, system_prompt: str, user_prompt: str) -> Any:
        if not self._ensure_loaded():
            raise RuntimeError(self._load_error or "Local model unavailable")
        import torch

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        prompt = self._tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self._tokenizer(prompt, return_tensors="pt").to(self._model.device)
        with torch.no_grad():
            outputs = self._model.generate(**inputs, max_new_tokens=512, do_sample=False)
        gen = self._tokenizer.decode(outputs[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
        return _extract_json_block(gen)

    def parse_profile(self, text_or_fields: str | dict[str, Any]) -> tuple[ProfileParseOutput, bool]:
        baseline = self.fallback.parse_profile(text_or_fields)
        if not self._ensure_loaded():
            return baseline, False
        raw_input = json.dumps(text_or_fields, ensure_ascii=False) if isinstance(text_or_fields, dict) else text_or_fields
        try:
            parsed = self.generate_json(_build_profile_prompt(self.taxonomy), raw_input)
            return _validate_llm_profile_output(parsed, raw_input, self.taxonomy, baseline, self.mode_name)
        except Exception:
            return baseline, False

    def explain_recommendation(self, facts: dict[str, Any]) -> tuple[GroundedExplanation, bool]:
        baseline = self.fallback.explain_recommendation(facts)
        if not self._ensure_loaded():
            return baseline, False
        try:
            parsed = self.generate_json(
                "Summarize these career match facts as JSON {summary, evidence_points, limitations}. Do not invent numbers.",
                json.dumps(facts, ensure_ascii=False),
            )
            return (
                GroundedExplanation(
                    summary=str(parsed["summary"]),
                    evidence_points=[str(x) for x in parsed.get("evidence_points", [])],
                    limitations=[str(x) for x in parsed.get("limitations", [])],
                    provider_used=self.mode_name,
                ),
                True,
            )
        except Exception:
            return baseline, False
