"""Daily rhythm — morning briefing, evening review, weekly summary."""

import os
from datetime import time, date, timedelta
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import Application, ContextTypes

from openclaw import models
from openclaw.formatting import (
    format_morning_briefing,
    format_evening_review,
    escape_md,
)
from openclaw.google_auth import is_authorized
from openclaw.google_calendar import get_today_events
from openclaw.google_gmail import get_email_summary, get_important_emails


def _get_tz() -> ZoneInfo:
    return ZoneInfo(os.environ.get("TIMEZONE", "Asia/Kolkata"))


def _get_owner_id() -> int | None:
    owner = os.environ.get("OWNER_ID")
    return int(owner) if owner else None


async def _send_morning_briefing(context: ContextTypes.DEFAULT_TYPE):
    owner_id = _get_owner_id()
    if not owner_id:
        return

    await models.carry_over_tasks()
    tasks = await models.get_tasks(status="pending")
    delegations = await models.get_delegations(status="pending")
    workout = await models.get_today_workout()
    supplements = await models.get_supplement_status_today()
    family = await models.get_family_events(status="pending")

    # Google integrations (if connected)
    calendar_events = None
    email_summary = None
    important_emails = None
    if is_authorized():
        calendar_events = await get_today_events()
        email_summary = await get_email_summary()
        important_emails = await get_important_emails(max_results=3)

    msg = format_morning_briefing(
        tasks, delegations, workout, supplements, family,
        calendar_events=calendar_events,
        email_summary=email_summary,
        important_emails=important_emails,
    )
    await context.bot.send_message(chat_id=owner_id, text=msg, parse_mode="MarkdownV2")


async def _send_evening_review(context: ContextTypes.DEFAULT_TYPE):
    owner_id = _get_owner_id()
    if not owner_id:
        return

    done_tasks = await models.get_tasks(status="done")
    # Filter to today's completions
    today = str(date.today())
    done_today = [t for t in done_tasks if t.get("completed_at", "").startswith(today)]

    pending = await models.get_tasks(status="pending")
    workout = await models.get_today_workout()
    supplements = await models.get_supplement_status_today()

    msg = format_evening_review(done_today, pending, workout, supplements)
    await context.bot.send_message(chat_id=owner_id, text=msg, parse_mode="MarkdownV2")


def schedule_daily_jobs(app: Application):
    """Schedule morning briefing and evening review."""
    tz = _get_tz()

    morning_str = os.environ.get("MORNING_BRIEFING", "07:00")
    h, m = map(int, morning_str.split(":"))
    morning_time = time(h, m, tzinfo=tz)

    evening_str = os.environ.get("EVENING_REVIEW", "21:00")
    h, m = map(int, evening_str.split(":"))
    evening_time = time(h, m, tzinfo=tz)

    app.job_queue.run_daily(_send_morning_briefing, time=morning_time, name="morning_briefing")
    app.job_queue.run_daily(_send_evening_review, time=evening_time, name="evening_review")


async def briefing_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Manual trigger for morning briefing."""
    await models.carry_over_tasks()
    tasks = await models.get_tasks(status="pending")
    delegations = await models.get_delegations(status="pending")
    workout = await models.get_today_workout()
    supplements = await models.get_supplement_status_today()
    family = await models.get_family_events(status="pending")

    # Google integrations (if connected)
    calendar_events = None
    email_summary = None
    important_emails = None
    if is_authorized():
        calendar_events = await get_today_events()
        email_summary = await get_email_summary()
        important_emails = await get_important_emails(max_results=3)

    msg = format_morning_briefing(
        tasks, delegations, workout, supplements, family,
        calendar_events=calendar_events,
        email_summary=email_summary,
        important_emails=important_emails,
    )
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def review_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Manual trigger for evening review."""
    done_tasks = await models.get_tasks(status="done")
    today = str(date.today())
    done_today = [t for t in done_tasks if t.get("completed_at", "").startswith(today)]

    pending = await models.get_tasks(status="pending")
    workout = await models.get_today_workout()
    supplements = await models.get_supplement_status_today()

    msg = format_evening_review(done_today, pending, workout, supplements)
    context.user_data["capturing_reflection"] = True
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def week_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Weekly summary."""
    stats = await models.get_today_stats()
    workout_streak = await models.get_workout_streak()
    delegations = await models.get_delegations(status="pending")
    reflections = await models.get_reflections(limit=7)

    lines = ["\U0001f4ca *Weekly Summary*\n"]

    lines.append(f"\u2705 Tasks pending: {stats['pending']}")
    lines.append(f"\u2705 Completed today: {stats['done_today']}")
    lines.append(f"\U0001f4aa Workout streak: {workout_streak} days")
    lines.append(f"\U0001f465 Open follow\\-ups: {len(delegations)}")

    if reflections:
        lines.append("\n\U0001f4ad *Recent Reflections*")
        for r in reflections[:5]:
            lines.append(f"  _{escape_md(r['date'])}_ — {escape_md(r['content'][:80])}")

    await update.message.reply_text("\n".join(lines), parse_mode="MarkdownV2")


async def _save_reflection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save a reflection from free-text input."""
    text = update.message.text.strip()
    if not text:
        return

    await models.save_reflection(text)
    context.user_data["capturing_reflection"] = False
    await update.message.reply_text(
        f"\U0001f4ad Reflection saved\\. Nice work today\\!",
        parse_mode="MarkdownV2",
    )
