"""Abstract skill base and data containers.

Every aiOS skill inherits from `Skill` and implements `execute()`.
The router matches inbound messages to skills via trigger keywords and
regex patterns, then hands off to `execute()` with full user context.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SkillMatch:
    """Result of the routing engine matching a message to a skill."""

    skill_name: str
    confidence: float
    extracted_params: dict[str, Any] = field(default_factory=dict)
    rule_id: str | None = None

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.8

    @property
    def is_medium_confidence(self) -> bool:
        return 0.5 <= self.confidence < 0.8


@dataclass
class SkillResult:
    """Returned by a skill after execution."""

    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    action_type: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class Skill(ABC):
    """Base class for all executable skills.

    Subclass this, set `name`, `description`, and `triggers`,
    then implement `execute()`.
    """

    name: str = ""
    description: str = ""
    triggers: list[str] = []
    requires_tier: str = "personal"

    @abstractmethod
    async def execute(
        self,
        params: dict[str, Any],
        user_context: dict[str, Any],
        db: Any = None,
    ) -> SkillResult:
        """Run the skill and return a result.

        Args:
            params: Extracted parameters from the routing match.
            user_context: Dict with user_id, phone, tier, preferences, memory.
            db: Optional database session for persistence.

        Returns:
            SkillResult with success status, user-facing message, and metadata.
        """
        ...

    def check_tier(self, user_tier: str) -> bool:
        """Return True if the user's tier permits this skill."""
        tier_order = ["free", "personal", "business", "enterprise"]
        required_idx = tier_order.index(self.requires_tier) if self.requires_tier in tier_order else 0
        user_idx = tier_order.index(user_tier) if user_tier in tier_order else 0
        return user_idx >= required_idx

    def __repr__(self) -> str:
        return f"<Skill {self.name}>"
