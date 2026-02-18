"""OpenClaw Telegram bot — entry point."""

import asyncio
import logging
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from openclaw.db import init_db
from openclaw.handlers.start import start_command, help_command
from openclaw.handlers.tasks import (
    add_command,
    today_command,
    done_command,
    list_command,
    delete_command,
)
from openclaw.handlers.delegate import delegate_command, followups_command, followup_done_command
from openclaw.handlers.meetings import meeting_command, meeting_note_handler
from openclaw.handlers.health import (
    workout_command,
    workout_setup_command,
    workout_done_callback,
    supplement_command,
    supplement_add_command,
    supplement_taken_callback,
)
from openclaw.handlers.family import family_command, family_add_command, family_done_command
from openclaw.handlers.daily import (
    briefing_command,
    review_command,
    week_command,
    schedule_daily_jobs,
)
from openclaw.handlers.google import gauth_command, calendar_command, email_command
from openclaw.handlers.callbacks import button_callback

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


BOT_COMMANDS = [
    BotCommand("start", "Get started with OpenClaw"),
    BotCommand("help", "Show all commands"),
    BotCommand("add", "Quick capture — /add Buy milk #family"),
    BotCommand("today", "Morning briefing & today's tasks"),
    BotCommand("done", "Complete a task — /done 3"),
    BotCommand("list", "List tasks — /list or /list #work"),
    BotCommand("delegate", "Delegate — /delegate Priya — finish designs by Friday"),
    BotCommand("followups", "View all pending follow-ups"),
    BotCommand("meeting", "Start meeting notes — /meeting Product sync"),
    BotCommand("workout", "Today's workout plan"),
    BotCommand("supplements", "Supplement checklist"),
    BotCommand("family", "Family events & tasks"),
    BotCommand("review", "Evening review"),
    BotCommand("week", "Weekly summary"),
    BotCommand("gauth", "Connect Google Calendar & Gmail"),
    BotCommand("calendar", "Today's calendar events"),
    BotCommand("email", "Unread emails summary"),
]


def get_owner_filter():
    owner_id = os.environ.get("OWNER_ID")
    if owner_id:
        return filters.User(user_id=int(owner_id))
    return filters.ALL


def build_app() -> Application:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        print("ERROR: Set BOT_TOKEN environment variable.")
        print("Get one from @BotFather on Telegram.")
        sys.exit(1)

    owner = get_owner_filter()

    app = Application.builder().token(token).build()

    # Core commands
    app.add_handler(CommandHandler("start", start_command, filters=owner))
    app.add_handler(CommandHandler("help", help_command, filters=owner))

    # Task management
    app.add_handler(CommandHandler("add", add_command, filters=owner))
    app.add_handler(CommandHandler("today", today_command, filters=owner))
    app.add_handler(CommandHandler("done", done_command, filters=owner))
    app.add_handler(CommandHandler("list", list_command, filters=owner))
    app.add_handler(CommandHandler("delete", delete_command, filters=owner))

    # Delegation
    app.add_handler(CommandHandler("delegate", delegate_command, filters=owner))
    app.add_handler(CommandHandler("followups", followups_command, filters=owner))
    app.add_handler(CommandHandler("followup_done", followup_done_command, filters=owner))

    # Meetings
    app.add_handler(CommandHandler("meeting", meeting_command, filters=owner))

    # Health
    app.add_handler(CommandHandler("workout", workout_command, filters=owner))
    app.add_handler(CommandHandler("workout_setup", workout_setup_command, filters=owner))
    app.add_handler(CommandHandler("supplement_add", supplement_add_command, filters=owner))
    app.add_handler(CommandHandler("supplements", supplement_command, filters=owner))

    # Family
    app.add_handler(CommandHandler("family", family_command, filters=owner))
    app.add_handler(CommandHandler("family_add", family_add_command, filters=owner))
    app.add_handler(CommandHandler("family_done", family_done_command, filters=owner))

    # Daily rhythm
    app.add_handler(CommandHandler("briefing", briefing_command, filters=owner))
    app.add_handler(CommandHandler("review", review_command, filters=owner))
    app.add_handler(CommandHandler("week", week_command, filters=owner))

    # Google integrations
    app.add_handler(CommandHandler("gauth", gauth_command, filters=owner))
    app.add_handler(CommandHandler("calendar", calendar_command, filters=owner))
    app.add_handler(CommandHandler("email", email_command, filters=owner))

    # Callback queries (inline buttons)
    app.add_handler(CallbackQueryHandler(button_callback))

    # Free-text handler for meeting notes and reflections
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & owner, meeting_note_handler))

    return app


async def post_init(app: Application):
    await init_db()
    await app.bot.set_my_commands(BOT_COMMANDS)
    schedule_daily_jobs(app)
    logger.info("OpenClaw bot initialized and ready.")


def main():
    app = build_app()
    app.post_init = post_init
    print("Starting OpenClaw bot...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
