"""Meeting notes capture handlers."""

import re
from telegram import Update
from telegram.ext import ContextTypes

from openclaw import models
from openclaw.formatting import escape_md

# Simple action item detection
ACTION_PATTERNS = [
    re.compile(r"(\w+)\s+(?:to|will|should)\s+", re.IGNORECASE),
    re.compile(r"(?:action|todo|task):\s*", re.IGNORECASE),
    re.compile(r"(?:need to|needs to|must)\s+", re.IGNORECASE),
]


def _looks_like_action_item(text: str) -> bool:
    for pattern in ACTION_PATTERNS:
        if pattern.search(text):
            return True
    return False


async def meeting_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title = " ".join(context.args) if context.args else ""
    if not title:
        await update.message.reply_text(
            "Usage: `/meeting Product Sync`\n"
            "Then send me bullet points and I'll capture them as notes\\.",
            parse_mode="MarkdownV2",
        )
        return

    meeting_id = await models.create_meeting(title)
    context.user_data["active_meeting"] = meeting_id
    context.user_data["active_meeting_title"] = title

    await update.message.reply_text(
        f"\U0001f4dd *{escape_md(title)}* — meeting started\\.\n\n"
        "Send me your notes as messages\\. I'll capture everything\\.\n"
        "Use /meeting\\_end when done\\.",
        parse_mode="MarkdownV2",
    )


async def meeting_note_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle free-text messages during active meeting or as reflections."""
    meeting_id = context.user_data.get("active_meeting")
    if not meeting_id:
        # Check if we're capturing a reflection
        if context.user_data.get("capturing_reflection"):
            from openclaw.handlers.daily import _save_reflection
            await _save_reflection(update, context)
        return

    text = update.message.text.strip()
    if not text:
        return

    # Split by newlines to capture multiple bullet points
    notes = []
    action_items = []

    for line in text.split("\n"):
        line = line.strip().lstrip("-•* ")
        if not line:
            continue

        is_action = _looks_like_action_item(line)
        await models.add_meeting_note(meeting_id, line, is_action=is_action)
        if is_action:
            action_items.append(line)
        else:
            notes.append(line)

    total = len(notes) + len(action_items)
    msg = f"\u2705 Saved {total} note{'s' if total != 1 else ''}"

    if action_items:
        msg += f"\n\n\U0001f4cc *Action items detected:*"
        for item in action_items:
            msg += f"\n  \u2022 {escape_md(item)}"

    await update.message.reply_text(msg, parse_mode="MarkdownV2")
