# OpenClaw — Founder's Telegram Productivity Bot

A Telegram bot that acts as your personal chief of staff — managing tasks, delegations, meetings, health, and family life from one chat.

## Setup

### 1. Create your Telegram bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the bot token you receive

### 2. Get your Telegram user ID

1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. It will reply with your user ID

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:
- `BOT_TOKEN` — from BotFather
- `OWNER_ID` — your Telegram user ID
- `TIMEZONE` — your timezone (e.g. `Asia/Kolkata`, `America/New_York`)
- `MORNING_BRIEFING` — when to get your daily briefing (default: `07:00`)
- `EVENING_REVIEW` — when to get your evening review (default: `21:00`)

### 4. Install and run

```bash
pip install -e .
openclaw
```

Or run directly:

```bash
pip install -e .
python -m openclaw.bot
```

## Commands

### Tasks
- `/add Buy milk #family` — quick capture with auto-categorization
- `/add Review PR #work !high` — with priority
- `/today` — full morning briefing
- `/done 3` — complete task by ID
- `/list` — all pending tasks
- `/list #work` — filter by tag
- `/delete 3` — remove a task

### Delegation
- `/delegate Priya — finish designs by Friday` — assign with follow-up
- `/followups` — view all pending delegated items
- `/followup_done 2` — mark follow-up resolved

### Meetings
- `/meeting Product Sync` — start capturing meeting notes
- Then send bullet points as messages — action items auto-detected

### Health
- `/workout` — today's workout plan
- `/workout_setup 0 Push Day — Bench 4x8, OHP 3x10` — set up weekly plan
- `/supplements` — supplement checklist with tap-to-mark
- `/supplement_add Omega-3 morning` — add a supplement

### Family
- `/family` — view family events and tasks
- `/family_add Book dentist for Aarav #medical` — add event
- `/family_done 2` — mark done

### Daily Rhythm
- `/today` — morning briefing (also sent automatically)
- `/review` — evening review (also sent automatically)
- `/week` — weekly summary with stats

## How it works

- **Auto-categorization**: Tags like `#work`, `#family`, `#health` assign domains. Keywords in your text are also detected (e.g. "dentist" → health, "investor" → strategy).
- **Priority**: Add `!high`, `!med`, or `!low` to any task.
- **Morning briefing**: Sent daily at your configured time with top priorities, schedule, follow-ups, workout, and supplements.
- **Evening review**: Sent daily with completion summary, carry-over items, and reflection prompt.
- **Carry-over**: Incomplete tasks automatically roll to the next day.
- **Owner-only**: The bot only responds to your Telegram user ID.
