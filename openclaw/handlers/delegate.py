"""Delegation and follow-up tracking handlers."""

import re
from telegram import Update
from telegram.ext import ContextTypes

from openclaw import models
from openclaw.formatting import format_delegation_list, escape_md

# Parse: /delegate Priya — finish designs by Friday
DELEGATE_RE = re.compile(
    r"^(.+?)\s*(?:—|-|–)\s*(.+?)(?:\s+by\s+(.+))?$", re.IGNORECASE
)


async def delegate_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(context.args) if context.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: `/delegate Priya — finish designs by Friday`",
            parse_mode="MarkdownV2",
        )
        return

    match = DELEGATE_RE.match(raw)
    if not match:
        await update.message.reply_text(
            "Format: `/delegate Name — task description`\n"
            "Optional: `by Friday` at the end for a due date",
            parse_mode="MarkdownV2",
        )
        return

    person = match.group(1).strip()
    task = match.group(2).strip()
    due = match.group(3).strip() if match.group(3) else None

    delegation_id = await models.add_delegation(person, task, due_date=due)

    due_msg = f" — due {escape_md(due)}" if due else ""
    await update.message.reply_text(
        f"\u2705 Delegated to *{escape_md(person)}*: \"{escape_md(task)}\"{due_msg}\n"
        f"I'll track this follow\\-up for you\\.",
        parse_mode="MarkdownV2",
    )


async def followups_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    delegations = await models.get_delegations(status="pending")
    msg = format_delegation_list(delegations)
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def followup_done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: `/followup_done 2` \\(follow\\-up ID\\)",
            parse_mode="MarkdownV2",
        )
        return

    try:
        d_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please provide a valid follow\\-up number\\.", parse_mode="MarkdownV2")
        return

    delegation = await models.complete_delegation(d_id)
    if delegation:
        await update.message.reply_text(
            f"\u2705 Follow\\-up resolved: *{escape_md(delegation['person'])}* — {escape_md(delegation['task'])}",
            parse_mode="MarkdownV2",
        )
    else:
        await update.message.reply_text("Follow\\-up not found\\.", parse_mode="MarkdownV2")
