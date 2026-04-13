"""Skill routing engine — matches inbound messages to skills.

Loads routing_rules.json and evaluates each rule against the message text
using keyword matching, regex patterns, and confidence scoring.
Falls through to None (regular chat) when nothing matches.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from .base import SkillMatch

log = logging.getLogger("aios.skills.router")

RULES_PATH = Path(__file__).parent / "routing_rules.json"


def _word_boundary_match(keyword: str, text: str) -> bool:
    return bool(re.search(rf"\b{re.escape(keyword)}\b", text))


class SkillRouter:
    """Evaluates messages against routing rules and returns best skill match."""

    def __init__(self, rules_path: Path | str = RULES_PATH):
        self.rules: list[dict] = []
        self.fallback: str = "chat"
        self.thresholds: dict[str, float] = {
            "auto_execute": 0.8,
            "confirm_intent": 0.5,
            "ignore": 0.0,
        }
        self._load_rules(Path(rules_path))

    def _load_rules(self, path: Path) -> None:
        try:
            with open(path) as f:
                data = json.load(f)
            self.rules = data.get("rules", [])
            self.fallback = data.get("fallback", "chat")
            self.thresholds.update(data.get("confidence_thresholds", {}))
            self.rules.sort(key=lambda r: r.get("priority", 999))
            log.info("Loaded %d routing rules from %s", len(self.rules), path)
        except FileNotFoundError:
            log.error("Routing rules not found at %s", path)
        except json.JSONDecodeError as e:
            log.error("Invalid routing rules JSON: %s", e)

    def route(
        self, text: str, user_context: dict[str, Any] | None = None,
    ) -> SkillMatch | None:
        """Evaluate message text against all rules. Returns best match or None."""
        if not text or not text.strip():
            return None

        text_lower = text.strip().lower()
        candidates: list[SkillMatch] = []

        for rule in self.rules:
            match = self._evaluate_rule(rule, text_lower, text)
            if match and match.confidence >= rule.get("min_confidence", 0.5):
                candidates.append(match)

        if not candidates:
            return None

        candidates.sort(key=lambda m: (-m.confidence, self._rule_priority(m.rule_id)))
        return candidates[0]

    def _evaluate_rule(self, rule: dict, text_lower: str, text_original: str) -> SkillMatch | None:
        triggers = rule.get("triggers", {})
        keywords = triggers.get("keywords", [])
        patterns = triggers.get("patterns", [])

        keyword_score = self._score_keywords(text_lower, keywords)
        pattern_score, extracted = self._score_patterns(text_lower, patterns)

        if keyword_score == 0 and pattern_score == 0:
            return None

        confidence = self._compute_confidence(keyword_score, pattern_score, text_lower, keywords)

        return SkillMatch(
            skill_name=rule["skill"],
            confidence=round(confidence, 3),
            extracted_params=extracted,
            rule_id=rule.get("id"),
        )

    def _score_keywords(self, text_lower: str, keywords: list[str]) -> float:
        if not keywords:
            return 0.0
        hits = sum(1 for kw in keywords if _word_boundary_match(kw, text_lower))
        if hits == 0:
            return 0.0
        return min(hits / max(len(keywords), 1), 1.0)

    def _score_patterns(self, text_lower: str, patterns: list[str]) -> tuple[float, dict]:
        if not patterns:
            return 0.0, {}
        extracted: dict[str, Any] = {}
        for pat in patterns:
            try:
                m = re.search(pat, text_lower)
                if m:
                    extracted.update(m.groupdict())
                    return 1.0, extracted
            except re.error:
                continue
        return 0.0, extracted

    def _compute_confidence(
        self, keyword_score: float, pattern_score: float, text_lower: str, keywords: list[str],
    ) -> float:
        if pattern_score >= 1.0:
            return 0.95
        if keyword_score >= 0.6:
            return 0.85
        return max(keyword_score * 0.8, 0.3) if keyword_score > 0 else 0.0

    def _rule_priority(self, rule_id: str | None) -> int:
        if not rule_id:
            return 999
        for i, rule in enumerate(self.rules):
            if rule.get("id") == rule_id:
                return i
        return 999
