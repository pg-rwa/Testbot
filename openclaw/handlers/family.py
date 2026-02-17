"""Family events and personal tasks handlers."""

from telegram import Update
from telegram.ext import ContextTypes

from openclaw import models
from openclaw.formatting import format_family_events, escape_md

CATEGORIES = ("school", "travel", "medical", "errand", "general")


async def family_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    events = await models.get_family_events(status="pending")
    msg = format_family_events(events)
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def family_add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add family event: /family_add Book dentist for Aarav #school next Monday"""
    raw = " ".join(context.args) if context.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: `/family_add Description`\n\n"
            "Optional category tags: `#school` `#travel` `#medical` `#errand`\n\n"
            "Example: `/family_add Book dentist for Aarav #medical`",
            parse_mode="MarkdownV2",
        )
        return

    # Extract category from hashtags
    category = "general"
    for cat in CATEGORIES:
        if f"#{cat}" in raw.lower():
            category = cat
            raw = raw.replace(f"#{cat}", "").replace(f"#{cat.title()}", "").strip()
            break

    event_id = await models.add_family_event(raw, category=category)
    cat_label = f" \\[{escape_md(category)}\\]" if category != "general" else ""
    await update.message.reply_text(
        f"\u2705 Added to Family{cat_label}: \"{escape_md(raw)}\"",
        parse_mode="MarkdownV2",
    )


async def family_done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: `/family_done 2` \\(event ID\\)",
            parse_mode="MarkdownV2",
        )
        return

    try:
        event_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please provide a valid event number\\.", parse_mode="MarkdownV2")
        return

    completed = await models.complete_family_event(event_id)
    if completed:
        await update.message.reply_text("\u2705 Family event marked done\\.", parse_mode="MarkdownV2")
    else:
        await update.message.reply_text("Event not found\\.", parse_mode="MarkdownV2")
