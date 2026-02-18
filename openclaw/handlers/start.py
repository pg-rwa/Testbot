"""Start and help command handlers."""

from telegram import Update
from telegram.ext import ContextTypes

WELCOME = (
    "\U0001f40a *Welcome to OpenClaw\\!*\n\n"
    "Your personal productivity assistant\\. "
    "I'll help you manage your day across work, health, and family\\.\n\n"
    "Here's what I can do:\n\n"
    "\U0001f4cb *Tasks*\n"
    "  /add \\- Quick capture anything\n"
    "  /today \\- Today's full briefing\n"
    "  /done \\- Mark task complete\n"
    "  /list \\- Browse your tasks\n\n"
    "\U0001f465 *Delegation*\n"
    "  /delegate \\- Assign to someone\n"
    "  /followups \\- Pending follow\\-ups\n\n"
    "\U0001f4dd *Meetings*\n"
    "  /meeting \\- Start meeting notes\n\n"
    "\U0001f4aa *Health*\n"
    "  /workout \\- Today's workout\n"
    "  /supplements \\- Supplement checklist\n\n"
    "\U0001f3e0 *Family*\n"
    "  /family \\- Family events & tasks\n\n"
    "\U0001f510 *Google Integration*\n"
    "  /gauth \\- Connect Google Calendar & Gmail\n"
    "  /calendar \\- Today's calendar events\n"
    "  /email \\- Unread email summary\n\n"
    "\U0001f504 *Daily Rhythm*\n"
    "  /today \\- Morning briefing\n"
    "  /review \\- Evening review\n"
    "  /week \\- Weekly summary\n\n"
    "_I'll also send you a morning briefing and evening review automatically\\._"
)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, parse_mode="MarkdownV2")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, parse_mode="MarkdownV2")
