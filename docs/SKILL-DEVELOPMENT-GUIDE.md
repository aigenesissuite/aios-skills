# Skill Development Guide

## Core Concepts

### What is a Skill?
A skill is a Python class that teaches aiOS how to perform a specific action. When a user sends a message, the **Skill Router** evaluates it against all registered skills and routes to the best match.

### Skill Lifecycle

```
1. Message arrives  →  "create a carousel about AI hiring"
2. Router evaluates →  CarouselSkill matched (confidence: 0.92)
3. Tier check       →  User on "personal" tier, skill requires "personal" ✓
4. Execute          →  CarouselSkill.execute() runs with user context
5. Log action       →  "carousel_create" written to action ledger
6. Deliver          →  Result sent back via iMessage/SMS
```

### Confidence Scoring

The router assigns confidence scores to skill matches:

| Score | Behavior |
|-------|----------|
| >= 0.8 | **Auto-execute** — skill runs immediately |
| 0.5 - 0.8 | **Confirm intent** — AI clarifies before executing |
| < 0.5 | **Ignored** — falls through to general chat |

Confidence is computed from:
- **Keyword hits** — how many trigger keywords appear in the message
- **Pattern matches** — regex patterns with named groups get high scores
- **Rule priority** — lower number = higher priority when tied

## Creating a Skill

### Step 1: Subclass `Skill`

```python
from skills.base import Skill, SkillResult

class MySkill(Skill):
    name = "my_skill"
    description = "Does something useful"
    triggers = ["keyword1", "keyword2"]
    requires_tier = "personal"
    
    async def execute(self, params, user_context, db=None):
        # Your logic here
        return SkillResult(success=True, message="Done!")
```

### Step 2: Add Routing Rules

Add an entry to `routing_rules.json`:

```json
{
  "id": "my_skill",
  "skill": "my_skill",
  "priority": 50,
  "min_confidence": 0.5,
  "triggers": {
    "keywords": ["keyword1", "keyword2"],
    "patterns": ["do (?P<action>\\w+) for (?P<target>.+)"]
  }
}
```

**Named groups** in regex patterns (`(?P<name>...)`) are passed to `execute()` as `params`.

### Step 3: Test Locally

```python
import asyncio
from skills.router import SkillRouter

router = SkillRouter()
match = router.route("check the weather in Austin")
print(match)  # SkillMatch(skill_name='weather', confidence=0.95, ...)
```

## Skill Design Principles

### 1. Invisible Upgrades
Users should never see skill names, routing logic, or technical details. The AI just *does things better*. If a user asks for an image, prompt reinforcement skills silently improve the prompt before generation.

### 2. Tier-Aware Limits
Every skill should respect tier limits:

```python
class MySkill(Skill):
    requires_tier = "business"  # Won't execute for free/personal users
    
    async def execute(self, params, user_context, db=None):
        if not self.check_tier(user_context.get("tier", "free")):
            return SkillResult(
                success=False,
                message="This feature is available on Business tier. Text 'upgrade' to learn more.",
            )
        # ... skill logic
```

### 3. Composable
Skills can call other skills:

```python
async def execute(self, params, user_context, db=None):
    # Generate the image first
    media_result = await media_skill.execute(
        {"subject": params["topic"]}, user_context, db
    )
    # Then create a carousel with it
    carousel_result = await carousel_skill.execute(
        {"images": [media_result.data["url"]]}, user_context, db
    )
    return carousel_result
```

### 4. Fail Gracefully
Never crash. Always return a helpful `SkillResult`:

```python
async def execute(self, params, user_context, db=None):
    try:
        result = await self.risky_operation()
        return SkillResult(success=True, message=result)
    except TimeoutError:
        return SkillResult(
            success=False,
            message="That's taking longer than usual. I'll finish this and text you when it's ready.",
        )
    except Exception:
        return SkillResult(
            success=False,
            message="Hit a snag on that one. Want me to try a different approach?",
        )
```

## User Context

The `user_context` dict passed to every skill contains:

| Key | Type | Description |
|-----|------|-------------|
| `user_id` | str | Unique user identifier |
| `phone` | str | User's phone number |
| `tier` | str | "free", "personal", "business", "enterprise" |
| `preferences` | dict | User settings and state |
| `conversation_history` | list | Recent message history |
| `memory` | dict | Persistent user memory (key-value) |
| `timezone` | str | User's timezone (e.g. "America/Los_Angeles") |

## Action Types

Every `SkillResult` should set `action_type` for the ledger:

```
image_generate, video_generate, carousel_create, website_build,
voice_clone, content_create, email_send, email_draft,
calendar_check, calendar_create, reminder_set,
lead_enrich, proposal_draft, call_initiate,
weather_check, search, translate
```

Skills that perform "create" actions (image, video, carousel, website, voice, content) count against the user's daily create limit.

## Testing

```python
import asyncio
from skills.base import SkillResult
from examples.weather_skill import WeatherSkill

async def test():
    skill = WeatherSkill()
    result = await skill.execute(
        params={"location": "San Francisco"},
        user_context={"user_id": "test", "tier": "free"},
    )
    assert result.success
    assert "°F" in result.message
    print("PASS:", result.message)

asyncio.run(test())
```
