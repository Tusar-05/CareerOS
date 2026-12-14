"""Process-wide CareerLMClient implementing the frozen ML_INTERFACE.md contract."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .providers import LocalTransformersProvider, OpenAICompatibleProvider
from .rule_fallback import RuleFallbackEngine
from .schemas import (
    GroundedExplanation,
    NormalizedSkill,
    ProfileParseOutput,
    ProjectSkillEvidence,
)
from .taxonomy import get_taxonomy

_REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_REPO_ROOT / ".env", override=False)


class CareerLMClient:
    """Provider-abstracted CareerLM client with deterministic rule_fallback safety."""

    def __init__(self, provider: str | None = None) -> None:
        requested = (provider or os.getenv("CAREERLM_PROVIDER", "auto")).strip().lower()
        self.taxonomy = get_taxonomy()
        self.fallback = RuleFallbackEngine(self.taxonomy)
        self._active_provider = "rule_fallback"
        self._openai_provider: OpenAICompatibleProvider | None = None
        self._local_provider: LocalTransformersProvider | None = None

        adapter_env = os.getenv("CAREERLM_ADAPTER_PATH", "models/careerlm-lora")
        adapter_path = Path(adapter_env)
        if not adapter_path.is_absolute():
            adapter_path = _REPO_ROOT / adapter_path
        base_model = os.getenv("CAREERLM_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
        openai_url = os.getenv("CAREERLM_OPENAI_BASE_URL", "").strip()
        openai_key = os.getenv("CAREERLM_OPENAI_API_KEY", "").strip()
        openai_model = os.getenv("CAREERLM_OPENAI_MODEL", "local-model").strip()
        timeout_s = float(os.getenv("CAREERLM_TIMEOUT_SECONDS", "20"))

        if requested == "rule_fallback":
            self._active_provider = "rule_fallback"
        elif requested == "finetuned_local":
            if adapter_path.exists() and (adapter_path / "adapter_config.json").exists():
                self._local_provider = LocalTransformersProvider(base_model, str(adapter_path), self.taxonomy)
                self._active_provider = "finetuned_local"
            else:
                self._active_provider = "rule_fallback"
        elif requested == "base_llm":
            self._local_provider = LocalTransformersProvider(base_model, None, self.taxonomy)
            self._active_provider = "base_llm"
        elif requested == "openai_compatible":
            if openai_url:
                self._openai_provider = OpenAICompatibleProvider(openai_url, openai_key, openai_model, timeout_s, self.taxonomy)
                self._active_provider = "openai_compatible"
            else:
                self._active_provider = "rule_fallback"
        else:
            # auto: prefer trained finetuned_local adapter -> openai_compatible if explicitly configured -> rule_fallback
            if adapter_path.exists() and (adapter_path / "adapter_config.json").exists():
                self._local_provider = LocalTransformersProvider(base_model, str(adapter_path), self.taxonomy)
                self._active_provider = "finetuned_local"
            elif openai_url:
                self._openai_provider = OpenAICompatibleProvider(openai_url, openai_key, openai_model, timeout_s, self.taxonomy)
                self._active_provider = "openai_compatible"
            else:
                self._active_provider = "rule_fallback"

        self._last_provider_used = self._active_provider

    @property
    def provider_used(self) -> str:
        return self._last_provider_used

    def parse_profile(self, text_or_fields: str | dict[str, Any]) -> ProfileParseOutput:
        if self._local_provider is not None:
            out, ok = self._local_provider.parse_profile(text_or_fields)
            self._last_provider_used = out.provider_used if ok else "rule_fallback"
            return out
        if self._openai_provider is not None:
            out, ok = self._openai_provider.parse_profile(text_or_fields)
            self._last_provider_used = out.provider_used if ok else "rule_fallback"
            return out
        self._last_provider_used = "rule_fallback"
        return self.fallback.parse_profile(text_or_fields)

    def extract_project_evidence(self, project_text: str) -> list[ProjectSkillEvidence]:
        self._last_provider_used = self._active_provider if self._active_provider == "rule_fallback" else "rule_fallback"
        return self.fallback.extract_project_evidence(project_text)

    def normalize_skills(self, raw_skills: list[str]) -> list[NormalizedSkill]:
        return self.fallback.normalize_skills(raw_skills)

    def explain_recommendation(self, facts: dict[str, Any]) -> GroundedExplanation:
        if self._local_provider is not None:
            out, ok = self._local_provider.explain_recommendation(facts)
            self._last_provider_used = out.provider_used if ok else "rule_fallback"
            return out
        if self._openai_provider is not None:
            out, ok = self._openai_provider.explain_recommendation(facts)
            self._last_provider_used = out.provider_used if ok else "rule_fallback"
            return out
        self._last_provider_used = "rule_fallback"
        return self.fallback.explain_recommendation(facts)

    def chat(
        self,
        message: str,
        context: dict[str, Any],
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        if self._local_provider is not None:
            res, ok = self._local_provider.chat_reply(message, context, history)
            self._last_provider_used = res.get("provider_used", "finetuned_local") if ok else "rule_fallback"
            return res
        if self._openai_provider is not None:
            res, ok = self._openai_provider.chat_reply(message, context, history)
            self._last_provider_used = res.get("provider_used", "openai_compatible") if ok else "rule_fallback"
            return res
        self._last_provider_used = "rule_fallback"
        return self.fallback.chat_reply(message, context, history)


_CLIENT_SINGLETON: CareerLMClient | None = None


def get_client() -> CareerLMClient:
    """Process-wide singleton honoring CAREERLM_PROVIDER env var."""
    global _CLIENT_SINGLETON
    if _CLIENT_SINGLETON is None:
        _CLIENT_SINGLETON = CareerLMClient()
    return _CLIENT_SINGLETON
