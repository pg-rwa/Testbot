"""Task management handlers — /add, /today, /done, /list, /delete."""

import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from openclaw import models
from openclaw.formatting import (
    format_task_list,
    format_morning_briefing,
    escape_md,
)

# Parse tags (#work), priority (!high), and domain detection
TAG_RE = re.compile(r"#(\w+)")
PRIORITY_RE = re.compile(r"!(high|med|low)", re.IGNORECASE)

DOMAIN_KEYWORDS = {
    "family": ["family", "kids", "school", "travel", "home", "wife", "husband", "parent"],
    "health": ["workout", "gym", "supplement", "exercise", "run", "diet", "doctor", "dentist"],
    "strategy": ["strategy", "okr", "board", "investor", "fundraise", "roadmap", "vision"],
    "personal": ["personal", "hobby", "read", "book", "learn", "course"],
}


def _detect_domain(text: str, tags: list[str]) -> str:
    """Infer domain from text content and tags."""
    all_tags = set(t.lower() for t in tags)
    lower = text.lower()

    for domain, keywords in DOMAIN_KEYWORDS.items():
        if domain in all_tags:
            return domain
        for kw in keywords:
            if kw in lower:
                return domain
    if "work" in all_tags:
        return "work"
    return "work"


def _parse_task_text(raw: str) -> tuple[str, str, str, str]:
    """Parse raw input into (clean_text, domain, priority, tags_csv)."""
    tags = TAG_RE.findall(raw)
    priority_match = PRIORITY_RE.search(raw)
    priority = priority_match.group(1).lower() if priority_match else "med"

    clean = TAG_RE.sub("", raw)
    clean = PRIORITY_RE.sub("", clean).strip()

    domain = _detect_domain(clean, tags)
    # Remove domain tag from tags list if present
    tags = [t for t in tags if t.lower() != domain]
    tags_csv = ",".join(tags) if tags else ""

    return clean, domain, priority, tags_csv


async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(context.args) if context.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: `/add Buy milk #family`\n"
            "Tags: `#work` `#family` `#health` `#personal`\n"
            "Priority: `!high` `!med` `!low`",
            parse_mode="MarkdownV2",
        )
        return

    text, domain, priority, tags = _parse_task_text(raw)
    task_id = await models.add_task(text, domain=domain, priority=priority, tags=tags)

    icon = {"high": "\U0001f534", "med": "\U0001f7e1", "low": "\u26aa"}.get(priority, "")
    tag_str = " ".join(f"\\[{escape_md(t)}\\]" for t in tags.split(",") if t)
    if tag_str:
        tag_str = " " + tag_str

    await update.message.reply_text(
        f"\u2705 Added: \"{escape_md(text)}\" {icon} \\[{escape_md(domain)}\\]{tag_str}",
        parse_mode="MarkdownV2",
    )


async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tasks = await models.get_tasks(status="pending")
    delegations = await models.get_delegations(status="pending")
    workout = await models.get_today_workout()
    supplements = await models.get_supplement_status_today()
    family = await models.get_family_events(status="pending")

    msg = format_morning_briefing(tasks, delegations, workout, supplements, family)

    keyboard = []
    if tasks:
        keyboard.append([
            InlineKeyboardButton("\u2705 Complete a task", callback_data="prompt_done"),
        ])
    keyboard.append([
        InlineKeyboardButton("\u2795 Add task", callback_data="prompt_add"),
        InlineKeyboardButton("\U0001f465 Follow-ups", callback_data="show_followups"),
    ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(msg, parse_mode="MarkdownV2", reply_markup=reply_markup)


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: `/done 3` \\(task ID from /list or /today\\)",
            parse_mode="MarkdownV2",
        )
        return

    try:
        task_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please provide a valid task number\\.", parse_mode="MarkdownV2")
        return

    task = await models.complete_task(task_id)
    if task:
        await update.message.reply_text(
            f"\u2705 Done: \"{escape_md(task['text'])}\"",
            parse_mode="MarkdownV2",
        )
    else:
        await update.message.reply_text("Task not found\\.", parse_mode="MarkdownV2")


async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tag = None
    domain = None

    for arg in (context.args or []):
        if arg.startswith("#"):
            tag = arg[1:]
        elif arg in ("work", "family", "health", "personal", "strategy"):
            domain = arg

    tasks = await models.get_tasks(status="pending", domain=domain, tag=tag)
    title = "All Tasks"
    if domain:
        title = f"{domain.title()} Tasks"
    if tag:
        title = f"Tasks \\#{escape_md(tag)}"

    msg = format_task_list(tasks, title=title)
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: `/delete 3` \\(task ID\\)",
            parse_mode="MarkdownV2",
        )
        return

    try:
        task_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please provide a valid task number\\.", parse_mode="MarkdownV2")
        return

    deleted = await models.delete_task(task_id)
    if deleted:
        await update.message.reply_text("\U0001f5d1 Task deleted\\.", parse_mode="MarkdownV2")
    else:
        await update.message.reply_text("Task not found\\.", parse_mode="MarkdownV2")
