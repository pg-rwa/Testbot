"""Unified callback query handler for inline buttons."""

from telegram import Update
from telegram.ext import ContextTypes

from openclaw.handlers.health import workout_done_callback, supplement_taken_callback


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Route inline button callbacks to the right handler."""
    query = update.callback_query
    data = query.data

    if data.startswith("workout_done:"):
        await workout_done_callback(update, context)

    elif data == "workout_skip":
        await query.answer("Skipped today's workout.")
        await query.edit_message_text("\u23ed Workout skipped\\. Rest is important too\\!", parse_mode="MarkdownV2")

    elif data.startswith("supp_taken:"):
        await supplement_taken_callback(update, context)

    elif data == "prompt_done":
        await query.answer()
        await query.edit_message_text(
            "Which task\\? Reply with `/done TASK_ID`",
            parse_mode="MarkdownV2",
        )

    elif data == "prompt_add":
        await query.answer()
        await query.edit_message_text(
            "Send me: `/add Your task here`",
            parse_mode="MarkdownV2",
        )

    elif data == "show_followups":
        await query.answer()
        from openclaw import models
        from openclaw.formatting import format_delegation_list
        delegations = await models.get_delegations(status="pending")
        msg = format_delegation_list(delegations)
        await query.edit_message_text(msg, parse_mode="MarkdownV2")

    else:
        await query.answer("Unknown action.")
