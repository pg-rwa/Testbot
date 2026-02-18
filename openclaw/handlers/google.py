"""Google Calendar & Gmail command handlers."""

from telegram import Update
from telegram.ext import ContextTypes

from openclaw.google_auth import is_authorized, get_auth_url, exchange_code
from openclaw.google_calendar import get_today_events, get_upcoming_events
from openclaw.google_gmail import get_unread_emails, get_important_emails, get_email_summary
from openclaw.formatting import escape_md


_NOT_CONNECTED = (
    "\u26a0\ufe0f Google account not connected\\.\n"
    "Use /gauth to connect your Google Calendar & Gmail\\."
)


async def gauth_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start Google OAuth flow or exchange an auth code."""
    # If user sent a code, exchange it
    if context.args:
        code = " ".join(context.args).strip()
        creds = exchange_code(code)
        if creds:
            await update.message.reply_text(
                "\u2705 *Google account connected\\!*\n\n"
                "You now have access to:\n"
                "  \U0001f4c5 /calendar \\- Today's events\n"
                "  \U0001f4e7 /email \\- Unread emails\n\n"
                "These will also appear in your /today briefing\\.",
                parse_mode="MarkdownV2",
            )
        else:
            await update.message.reply_text(
                "\u274c *Authorization failed\\.*\n"
                "Please try again with /gauth and use a fresh code\\.",
                parse_mode="MarkdownV2",
            )
        return

    # Check if already authorized
    if is_authorized():
        await update.message.reply_text(
            "\u2705 Google account already connected\\!\n"
            "Use /calendar and /email to access your data\\.",
            parse_mode="MarkdownV2",
        )
        return

    # Generate auth URL
    auth_url = get_auth_url()
    if not auth_url:
        await update.message.reply_text(
            "\u274c *credentials\\.json not found\\.*\n\n"
            "To connect Google:\n"
            "1\\. Go to Google Cloud Console\n"
            "2\\. Create OAuth 2\\.0 credentials \\(Desktop app\\)\n"
            "3\\. Download `credentials.json`\n"
            "4\\. Place it in your Testbot folder\n"
            "5\\. Run /gauth again",
            parse_mode="MarkdownV2",
        )
        return

    await update.message.reply_text(
        "\U0001f510 *Connect Google Account*\n\n"
        "1\\. Open this link:\n"
        f"{escape_md(auth_url)}\n\n"
        "2\\. Sign in and grant access\n"
        "3\\. Copy the authorization code\n"
        "4\\. Send it back: `/gauth YOUR_CODE`",
        parse_mode="MarkdownV2",
    )


async def calendar_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show today's calendar events."""
    if not is_authorized():
        await update.message.reply_text(_NOT_CONNECTED, parse_mode="MarkdownV2")
        return

    events = await get_today_events()

    if events is None:
        await update.message.reply_text(
            "\u274c Failed to fetch calendar\\. Try /gauth to reconnect\\.",
            parse_mode="MarkdownV2",
        )
        return

    if not events:
        await update.message.reply_text(
            "\U0001f4c5 *Today's Calendar*\n\nNo events scheduled\\. Clear day\\!",
            parse_mode="MarkdownV2",
        )
        return

    msg = format_calendar_events(events)
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def email_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show unread emails summary."""
    if not is_authorized():
        await update.message.reply_text(_NOT_CONNECTED, parse_mode="MarkdownV2")
        return

    summary = await get_email_summary()
    important = await get_important_emails(max_results=5)
    unread = await get_unread_emails(max_results=5)

    if summary is None:
        await update.message.reply_text(
            "\u274c Failed to fetch emails\\. Try /gauth to reconnect\\.",
            parse_mode="MarkdownV2",
        )
        return

    msg = format_email_summary(summary, important, unread)
    await update.message.reply_text(msg, parse_mode="MarkdownV2")


# ── Formatting helpers ────────────────────────────────────────────────


def format_calendar_events(events: list[dict]) -> str:
    """Format calendar events for Telegram."""
    lines = [f"\U0001f4c5 *Today's Calendar* \\({len(events)} event{'s' if len(events) != 1 else ''}\\)\n"]

    for ev in events:
        if ev["all_day"]:
            time_str = "\U0001f30d All day"
        else:
            time_str = f"\U0001f552 {escape_md(ev['start'])} \\- {escape_md(ev['end'])}"

        lines.append(f"  {time_str}")
        lines.append(f"  *{escape_md(ev['summary'])}*")

        if ev.get("location"):
            lines.append(f"  \U0001f4cd {escape_md(ev['location'])}")
        lines.append("")

    return "\n".join(lines)


def format_email_summary(summary: dict, important: list[dict] | None,
                         unread: list[dict] | None) -> str:
    """Format email summary for Telegram."""
    lines = ["\U0001f4e7 *Email Summary*\n"]

    lines.append(f"  \U0001f4ec Unread: *{summary['unread']}*")
    lines.append(f"  \u2757 Important: *{summary['important']}*")
    lines.append("")

    if important:
        lines.append("\u2757 *Important*")
        for em in important[:5]:
            lines.append(f"  \u2022 *{escape_md(em['sender'])}*")
            lines.append(f"    {escape_md(em['subject'][:60])}")
        lines.append("")

    if unread:
        # Show unread that aren't already in important
        important_ids = {e["id"] for e in (important or [])}
        other = [e for e in unread if e["id"] not in important_ids]
        if other:
            lines.append("\U0001f4ec *Recent Unread*")
            for em in other[:5]:
                lines.append(f"  \u2022 *{escape_md(em['sender'])}*")
                lines.append(f"    {escape_md(em['subject'][:60])}")
            lines.append("")

    return "\n".join(lines)
