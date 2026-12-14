"""Canonical skill taxonomy loader, regex matcher, and normalizer."""

from __future__ import annotations

import json
import re
from difflib import get_close_matches
from pathlib import Path

from .schemas import NormalizedSkill

_REPO_ROOT = Path(__file__).resolve().parents[2]
_TAXONOMY_PATH = _REPO_ROOT / "data" / "skill_taxonomy.json"

# Extra practical aliases observed in student descriptions/resumes that normalize cleanly
_EXTRA_ALIASES: dict[str, str] = {
    "reactjs": "React",
    "react.js": "React",
    "nodejs": "Node.js",
    "node": "Node.js",
    "expressjs": "Express.js",
    "express": "Express.js",
    "postgres": "PostgreSQL",
    "psql": "PostgreSQL",
    "mongo": "MongoDB",
    "k8s": "Kubernetes",
    "minikube": "Kubernetes",
    "github actions": "CI/CD",
    "gitlab ci": "CI/CD",
    "jenkins": "CI/CD",
    "tf": "TensorFlow",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "hf": "Hugging Face",
    "huggingface": "Hugging Face",
    "bert": "Transformers",
    "distilbert": "Transformers",
    "llm": "LLMs",
    "large language models": "LLMs",
    "cnn": "Deep Learning",
    "neural network": "Deep Learning",
    "neural networks": "Deep Learning",
    "logistic regression": "Machine Learning",
    "k-means": "Machine Learning",
    "clustering": "Machine Learning",
    "eda": "Data Analysis",
    "esp32": "Microcontrollers",
    "stm32": "Microcontrollers",
    "freertos": "RTOS",
    "pid control": "Control Systems",
    "html": "HTML/CSS",
    "css": "HTML/CSS",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "oauth2": "Authentication & Authorization",
    "jwt": "Authentication & Authorization",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "restful": "REST APIs",
    "bash": "Bash/Shell",
    "shell": "Bash/Shell",
    "aws ec2": "AWS",
    "aws vpc": "AWS",
    "aws solutions architect": "AWS",
    "aws cloud practitioner": "AWS",
    "security+": "Cybersecurity",
    "comptia security+": "Cybersecurity",
    "azure": "Cloud Computing",
    "gcp": "Cloud Computing",
}


class SkillTaxonomy:
    """Loads data/skill_taxonomy.json and provides deterministic alias & text matching."""

    def __init__(self, taxonomy_path: Path | None = None) -> None:
        path = taxonomy_path or _TAXONOMY_PATH
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)

        self.version: str = payload.get("version", "1.0.0")
        self.skills: list[dict] = payload.get("skills", [])
        self.canonical_names: list[str] = [s["name"] for s in self.skills]
        self.alias_to_canonical: dict[str, str] = {}
        self.category_by_skill: dict[str, str] = {}

        for entry in self.skills:
            cname = entry["name"]
            self.category_by_skill[cname] = entry.get("category", "general")
            self.alias_to_canonical[cname.lower()] = cname
            self.alias_to_canonical[entry["id"].lower()] = cname
            for alias in entry.get("aliases", []):
                self.alias_to_canonical[alias.lower()] = cname

        for alias, cname in _EXTRA_ALIASES.items():
            if cname in self.category_by_skill:
                self.alias_to_canonical.setdefault(alias.lower(), cname)

        # Sort patterns longest-first so "Embedded C" matches before "C", "C++" before "C"
        terms = sorted(self.alias_to_canonical.keys(), key=len, reverse=True)
        self._compiled_patterns: list[tuple[str, str, re.Pattern[str]]] = []
        for term in terms:
            # Skip single-letter ambiguous aliases inside free-text prose unless exact token
            if term in {"r", "c"}:
                pattern = re.compile(rf"(?<![A-Za-z0-9_+#/]){re.escape(term)}(?![A-Za-z0-9_+#/\.])", re.IGNORECASE)
            elif term in {"c++", "c#"}:
                pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])", re.IGNORECASE)
            else:
                pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])", re.IGNORECASE)
            self._compiled_patterns.append((term, self.alias_to_canonical[term], pattern))

    def normalize_one(self, raw: str) -> NormalizedSkill:
        cleaned = (raw or "").strip()
        if not cleaned:
            return NormalizedSkill(raw=raw, canonical_skill=None, matched=False, extraction_confidence=0.0, notes=["Empty skill token"])

        low = cleaned.lower()
        # Exact canonical name
        for cname in self.canonical_names:
            if cname.lower() == low:
                return NormalizedSkill(raw=cleaned, canonical_skill=cname, matched=True, extraction_confidence=1.0, notes=[])

        # Exact alias / extra alias
        if low in self.alias_to_canonical:
            cname = self.alias_to_canonical[low]
            return NormalizedSkill(
                raw=cleaned,
                canonical_skill=cname,
                matched=True,
                extraction_confidence=0.95,
                notes=[f"Normalized alias '{cleaned}' -> '{cname}'"],
            )

        # Substring/token match against taxonomy (e.g., "Oracle Certified Professional Java SE")
        for _, cname, pattern in self._compiled_patterns:
            if len(_) <= 2:
                continue
            if pattern.search(cleaned):
                return NormalizedSkill(
                    raw=cleaned,
                    canonical_skill=cname,
                    matched=True,
                    extraction_confidence=0.82,
                    notes=[f"Matched taxonomy term in '{cleaned}' -> '{cname}'"],
                )

        # Conservative fuzzy fallback for minor typos
        close = get_close_matches(low, list(self.alias_to_canonical.keys()), n=1, cutoff=0.88)
        if close:
            cname = self.alias_to_canonical[close[0]]
            return NormalizedSkill(
                raw=cleaned,
                canonical_skill=cname,
                matched=True,
                extraction_confidence=0.72,
                notes=[f"Fuzzy-matched '{cleaned}' -> '{cname}'"],
            )

        return NormalizedSkill(
            raw=cleaned,
            canonical_skill=None,
            matched=False,
            extraction_confidence=0.2,
            notes=[f"No canonical taxonomy match for '{cleaned}'"],
        )

    def find_mentions_in_text(self, text: str) -> list[tuple[str, str]]:
        """Return list of (canonical_skill, matched_span) found in free text."""
        if not text or not text.strip():
            return []
        found: list[tuple[str, str]] = []
        seen_canonical: set[str] = set()
        # Avoid matching 'C' when 'C++' or 'C#' or 'Embedded C' or 'CI/CD' already covers the span
        occupied_spans: list[tuple[int, int]] = []
        for term, cname, pattern in self._compiled_patterns:
            if term == "go" and re.search(r"\bgo\s+(to|with|into|for|over|through)\b", text, re.IGNORECASE):
                continue
            for m in pattern.finditer(text):
                start, end = m.span()
                if any(not (end <= s or start >= e) for s, e in occupied_spans):
                    continue
                # Guard single-letter 'c' or 'r' inside prose unless clearly standalone skill
                if term in {"c", "r"}:
                    snippet = m.group(0)
                    # Require uppercase C or R or explicit programming context if in prose
                    if snippet not in {"C", "R"} and not re.search(rf"\b{term}\s+(language|programming|code|firmware|scripts?)\b", text, re.IGNORECASE):
                        continue
                occupied_spans.append((start, end))
                if cname not in seen_canonical:
                    seen_canonical.add(cname)
                    found.append((cname, m.group(0)))
        return found


_TAXONOMY_SINGLETON: SkillTaxonomy | None = None


def get_taxonomy() -> SkillTaxonomy:
    global _TAXONOMY_SINGLETON
    if _TAXONOMY_SINGLETON is None:
        _TAXONOMY_SINGLETON = SkillTaxonomy()
    return _TAXONOMY_SINGLETON
