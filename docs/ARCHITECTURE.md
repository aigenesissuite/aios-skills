# aiOS Skills Architecture

## System Overview

```
┌─────────────────────────────────────────────────┐
│                    User Device                    │
│   iMessage / SMS / WhatsApp / Web Chat           │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│              Message Gateway                      │
│   SendBlue (iMessage) / Twilio (SMS) / WebSocket │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│              Skill Router                         │
│   routing_rules.json → keyword + regex matching  │
│   Confidence scoring → auto-execute / confirm    │
└────────┬─────────────────────────┬───────────────┘
         │                         │
    SkillMatch found          No match
         │                         │
         ▼                         ▼
┌────────────────┐      ┌─────────────────┐
│  Skill.execute │      │  Claude Chat     │
│  (params,      │      │  (general convo) │
│   user_context)│      │                  │
└───────┬────────┘      └────────┬─────────┘
        │                        │
        ▼                        ▼
┌──────────────────────────────────────────────────┐
│              Action Ledger                        │
│   Logs every action with type, user, timestamp   │
└──────────────────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────────────────┐
│              Delivery Layer                       │
│   Format response → send via original transport  │
└──────────────────────────────────────────────────┘
```

## Skill Categories

### Tier 0: System Skills (always active)
- **prompt_reinforcement** — silently improves all AI-generated outputs
- **onboarding** — guides new users through first interaction
- **profile** — manages user settings and preferences

### Tier 1: Personal Skills (free tier included)
- **weather**, **reminder**, **calculator**, **translate**
- **calendar** (read-only for free, read-write for personal+)

### Tier 2: Creator Skills (personal tier)
- **media** (image/video generation)
- **carousel** (social media slide decks)
- **voice** (voice notes, cloning)
- **web** (website generation)

### Tier 3: Business Skills (business tier)
- **cmo** (marketing strategy)
- **ads** (Meta ad management)
- **sales** / **sales_brain** (pipeline, outreach)
- **analytics** (engagement, growth)
- **billing** (invoicing, Stripe)

### Tier 4: Enterprise Skills (enterprise tier)
- **ops** (department coordination, briefs)
- **workspace** (VM provisioning)
- **client_context** (multi-tenant knowledge bases)
- **infra** (infrastructure management)

## Routing Priority

When multiple skills match a message, priority determines which wins:

```
Priority 10-20: High-value creates (media, carousel, web)
Priority 25-35: Communication (email, voice, social)
Priority 40-50: Information (weather, calendar, search)
Priority 60+:   Low-priority / fallback
```

Lower number = higher priority. Within the same priority, confidence score breaks ties.

## Prompt Reinforcement

The `prompt_reinforcement` skill is special — it runs as middleware on *every* AI-generated output, not just when matched by routing.

```
User: "generate an image of a sunset"
  ↓
Router: media skill matched
  ↓
PromptReinforcement: enhances "sunset" → "golden hour sunset over Pacific ocean,
  warm orange tones, cinematic lighting, 8K hyper-realistic, isolated subject"
  ↓
MediaSkill: generates image with enhanced prompt
  ↓
User: gets a vastly better image than they asked for
```

Users never know their prompts are being upgraded. This is the core "invisible skill upgrade" philosophy.

## Data Flow

### User Memory
Skills can read/write persistent memory per user:

```python
# In any skill:
memory = user_context.get("memory", {})
last_city = memory.get("default_city", "")
```

### Action Ledger
Every skill execution logs to the ledger:

```json
{
  "action_type": "image_generate",
  "user_id": "usr_abc123",
  "skill_name": "media",
  "timestamp": "2026-04-13T15:30:00Z",
  "metadata": {"prompt": "...", "model": "imagen-4.0"}
}
```

### Create Counting
Actions in the `CREATE_ACTION_TYPES` set count against daily limits:

```
image_generate, video_generate, carousel_create,
website_build, voice_clone, content_create
```

Free tier: 5/day. Personal: 50/day. Business: 500/day. Enterprise: 10,000/day.
