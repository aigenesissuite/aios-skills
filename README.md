# aiOS Skills Framework

Build custom AI capabilities that run through iMessage. Skills are the building blocks of aiOS — each one gives the AI a new superpower.

## What is a Skill?

A skill teaches aiOS how to do something new. When a user texts "create a carousel about productivity", aiOS routes to the marketing skill, which knows how to generate visuals, write copy, and schedule posts.

Skills are:
- **Natural language activated** — users never see skill names or menus
- **Composable** — skills can call other skills
- **Tier-aware** — respect free/personal/business/enterprise limits
- **Observable** — every execution is logged to the action ledger

## Quick Start

```python
# my_skill.py
from skills.base import BaseSkill, SkillResult

class WeatherSkill(BaseSkill):
    name = "weather"
    description = "Get weather forecasts for any location"
    triggers = ["weather", "forecast", "temperature", "rain"]
    
    async def execute(self, user_input: str, context: dict) -> SkillResult:
        # Your logic here
        location = self.extract_location(user_input)
        forecast = await self.fetch_weather(location)
        return SkillResult(
            message=f"Weather in {location}: {forecast}",
            action_type="weather_check",
        )
```

## Architecture

```
User texts "what's the weather in Austin?"
    ↓
aiOS Skill Router (NLP + keyword matching)
    ↓
WeatherSkill.execute()
    ↓
Result sent back via iMessage
```

### Skill Lifecycle

1. **Routing** — incoming message matched to skill via triggers + NLP
2. **Context Loading** — user preferences, memory, tier loaded
3. **Execution** — skill runs with full context
4. **Ledger** — action logged (what was done, for whom, when)
5. **Delivery** — result formatted and sent via transport (iMessage/SMS/web)

## Built-in Skills (50+)

### Personal
| Skill | Description |
|-------|-------------|
| `calendar` | Check availability, schedule/reschedule meetings |
| `email` | Read, triage, draft, and send emails |
| `voice` | Generate voice notes, make AI phone calls |
| `profile` | Manage user preferences and settings |

### Marketing
| Skill | Description |
|-------|-------------|
| `cmo` | Full marketing strategy — content calendar, competitive analysis |
| `social_posting` | Schedule posts to Instagram + LinkedIn |
| `carousel_renderer` | Generate multi-slide carousels |
| `ads` | Create and manage Meta ad campaigns |
| `seo` | Site audits, keyword research, blog generation |
| `analytics` | Engagement reports, growth tracking |

### Creative
| Skill | Description |
|-------|-------------|
| `media` | Generate images, animate photos to video |
| `web` | Build and deploy websites |
| `ui` | Design components and UI mockups |

### Sales
| Skill | Description |
|-------|-------------|
| `sales` | Lead enrichment, pipeline management |
| `sales_brain` | Hormozi-framework outreach sequences |
| `onboarding` | New user activation and guided setup |

### Business Ops
| Skill | Description |
|-------|-------------|
| `ops` | Morning briefs, task routing, department coordination |
| `shopify` | Inventory sync, order management |
| `billing` | Stripe integration, invoicing |
| `support` | Customer support automation |
| `client_context` | Client knowledge base management |

### System
| Skill | Description |
|-------|-------------|
| `prompt_reinforcement` | Invisible quality boosts for all AI outputs |
| `workspace` | Docker VM provisioning and management |

## Creating a Custom Skill

### 1. Define Your Skill

```python
from skills.base import BaseSkill, SkillResult

class InvoiceSkill(BaseSkill):
    name = "invoice"
    description = "Generate and send invoices to clients"
    triggers = ["invoice", "bill", "payment", "charge"]
    requires_tier = "business"  # Only business+ users
    
    async def execute(self, user_input: str, context: dict) -> SkillResult:
        client = self.extract_entity(user_input, "client")
        amount = self.extract_entity(user_input, "amount")
        
        invoice = await self.create_invoice(client, amount)
        
        return SkillResult(
            message=f"Invoice #{invoice.id} created for {client}: ${amount}",
            action_type="invoice_create",
            metadata={"invoice_id": invoice.id, "amount": amount},
        )
```

### 2. Register It

```python
# skills/registry.py
from .invoice_skill import InvoiceSkill

SKILL_REGISTRY = {
    # ... existing skills
    "invoice": InvoiceSkill(),
}
```

### 3. Add Routing Rules

```json
// skills/routing_rules.json
{
  "invoice": {
    "keywords": ["invoice", "bill", "charge", "payment"],
    "patterns": ["send .* invoice", "bill .* for", "charge .* \\$"],
    "priority": 80
  }
}
```

## Skill Base Class API

```python
class BaseSkill:
    name: str                          # Unique identifier
    description: str                   # Human-readable description
    triggers: list[str]                # Keywords that activate this skill
    requires_tier: str = "personal"    # Minimum tier required
    
    async def execute(self, user_input: str, context: dict) -> SkillResult
    
    # Helper methods available to all skills:
    def extract_entity(self, text: str, entity_type: str) -> str
    async def call_claude(self, prompt: str, **kwargs) -> str
    async def get_user_memory(self, key: str) -> Any
    async def set_user_memory(self, key: str, value: Any) -> None
    async def call_skill(self, skill_name: str, input: str) -> SkillResult
```

## Contributing

1. Fork this repo
2. Create a skill in `examples/`
3. Open a PR with:
   - The skill code
   - Test cases
   - Documentation
4. We review, merge, and deploy to all aiOS users

**Build a skill, we deploy it to 100K users.**

## License

MIT — use it, fork it, build on it.

## Links

- [aiOS Website](https://ai-genesis.ai)
- [Live Dashboard](https://ai-genesis.ai/live)
- [Try aiOS Free](https://ai-genesis.ai/personal) — text (949) 313-4290
