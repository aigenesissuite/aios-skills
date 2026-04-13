"""Example: Reminder skill that schedules follow-up messages.

Demonstrates:
- Time extraction from natural language
- User memory storage (saving the reminder)
- Tier gating (free users get 3 reminders/day, personal gets 20)
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from skills.base import Skill, SkillResult


class ReminderSkill(Skill):
    name = "reminder"
    description = "Set reminders that come back to you via text"
    triggers = ["remind", "reminder", "don't forget", "alert me"]
    requires_tier = "free"

    DAILY_LIMITS = {"free": 3, "personal": 20, "business": 100, "enterprise": 1000}

    async def execute(
        self, params: dict[str, Any], user_context: dict[str, Any], db: Any = None,
    ) -> SkillResult:
        raw_text = params.get("raw_input", "")
        when = self._parse_time(raw_text)
        what = self._extract_task(raw_text)

        if not what:
            return SkillResult(
                success=False,
                message="What should I remind you about? Try 'remind me to call Sarah in 2 hours'.",
            )

        if not when:
            when = datetime.now(timezone.utc) + timedelta(hours=1)

        tier = user_context.get("tier", "free")
        limit = self.DAILY_LIMITS.get(tier, 3)
        today_count = user_context.get("reminders_today", 0)
        if today_count >= limit:
            return SkillResult(
                success=False,
                message=f"You've hit your {limit} reminder limit for today. Upgrade for more.",
                action_type="reminder_limit_hit",
            )

        return SkillResult(
            success=True,
            message=f"Got it — I'll remind you: \"{what}\" at {when.strftime('%I:%M %p %Z')}.",
            action_type="reminder_set",
            metadata={
                "task": what,
                "remind_at": when.isoformat(),
                "user_id": user_context.get("user_id"),
            },
        )

    def _parse_time(self, text: str) -> datetime | None:
        """Extract relative time from text like 'in 2 hours' or 'in 30 minutes'."""
        now = datetime.now(timezone.utc)

        m = re.search(r"in (\d+)\s*(hour|hr|minute|min|day)s?", text, re.I)
        if m:
            amount = int(m.group(1))
            unit = m.group(2).lower()
            if unit in ("hour", "hr"):
                return now + timedelta(hours=amount)
            elif unit in ("minute", "min"):
                return now + timedelta(minutes=amount)
            elif unit == "day":
                return now + timedelta(days=amount)

        if "tomorrow" in text.lower():
            return now + timedelta(days=1)

        return None

    def _extract_task(self, text: str) -> str:
        """Pull the reminder content from the message."""
        text = re.sub(r"remind me (to )?", "", text, flags=re.I)
        text = re.sub(r"in \d+\s*(hour|hr|minute|min|day)s?", "", text, flags=re.I)
        text = re.sub(r"tomorrow", "", text, flags=re.I)
        return text.strip().rstrip(".!") or ""
