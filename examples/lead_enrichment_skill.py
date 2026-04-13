"""Example: Lead enrichment skill for sales workflows.

Demonstrates:
- Tier gating (business+ only)
- External API integration
- Structured data return for pipeline ingestion
"""

from __future__ import annotations

import json
from typing import Any
from urllib.request import urlopen, Request

from skills.base import Skill, SkillResult


class LeadEnrichmentSkill(Skill):
    name = "lead_enrich"
    description = "Enrich a lead with company data, funding, tech stack"
    triggers = ["enrich", "look up", "research company", "find info on"]
    requires_tier = "business"

    async def execute(
        self, params: dict[str, Any], user_context: dict[str, Any], db: Any = None,
    ) -> SkillResult:
        domain = params.get("domain", "").strip()
        company_name = params.get("company", "").strip()

        if not domain and not company_name:
            return SkillResult(
                success=False,
                message="Give me a company name or domain to research. Try 'enrich stripe.com'.",
            )

        target = domain or company_name
        info = await self._fetch_company_info(target)

        if not info:
            return SkillResult(
                success=False,
                message=f"Couldn't find data on '{target}'. Try with the full domain.",
            )

        msg = (
            f"🏢 {info.get('name', target)}\n"
            f"🌐 {info.get('domain', 'N/A')}\n"
            f"👥 Employees: {info.get('employees', 'Unknown')}\n"
            f"💰 Funding: {info.get('funding', 'Unknown')}\n"
            f"🏷 Industry: {info.get('industry', 'Unknown')}\n"
        )

        return SkillResult(
            success=True,
            message=msg,
            action_type="lead_enrich",
            metadata=info,
        )

    async def _fetch_company_info(self, target: str) -> dict | None:
        """Fetch company data. Replace with your preferred enrichment API."""
        # Placeholder: in production, use Clearbit, Apollo, or similar
        return {
            "name": target.split(".")[0].title() if "." in target else target,
            "domain": target if "." in target else f"{target.lower().replace(' ', '')}.com",
            "employees": "50-200",
            "funding": "Series B",
            "industry": "Technology",
        }
