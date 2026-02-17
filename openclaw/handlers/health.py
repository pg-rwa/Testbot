"""Health tracking — workouts, supplements."""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from openclaw import models
from openclaw.formatting import (
    format_workout,
    format_supplement_checklist,
    escape_md,
)

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


async def workout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    workout = await models.get_today_workout()
    msg = format_workout(workout)

    if workout:
        streak = await models.get_workout_streak()
        msg += f"\n\n\U0001f525 Streak: {streak} day{'s' if streak != 1 else ''}"

        keyboard = [[
            InlineKeyboardButton("\u2705 Done", callback_data=f"workout_done:{workout['id']}"),
            InlineKeyboardButton("\u23ed Skip", callback_data="workout_skip"),
        ]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(msg, parse_mode="MarkdownV2", reply_markup=reply_markup)
    else:
        await update.message.reply_text(msg, parse_mode="MarkdownV2")


async def workout_setup_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set up a workout: /workout_setup 0 Push Day — Bench 4x8\nOHP 3x10\nDips 3x12"""
    raw = " ".join(context.args) if context.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: `/workout_setup DAY_NUM Name — exercises`\n\n"
            "Days: 0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat, 6=Sun\n\n"
            "Example:\n"
            "`/workout_setup 0 Push Day — Bench 4x8, OHP 3x10, Dips 3x12`",
            parse_mode="MarkdownV2",
        )
        return

    parts = raw.split(" ", 1)
    try:
        day = int(parts[0])
    except ValueError:
        await update.message.reply_text("First argument must be a day number \\(0\\-6\\)\\.", parse_mode="MarkdownV2")
        return

    if day < 0 or day > 6:
        await update.message.reply_text("Day must be 0\\-6 \\(Mon\\-Sun\\)\\.", parse_mode="MarkdownV2")
        return

    rest = parts[1] if len(parts) > 1 else ""
    if "—" in rest or "–" in rest or "-" in rest:
        sep = "—" if "—" in rest else ("–" if "–" in rest else "-")
        name_part, exercises_part = rest.split(sep, 1)
        name = name_part.strip()
        exercises = exercises_part.strip().replace(", ", "\n")
    else:
        name = rest.strip() or "Workout"
        exercises = ""

    await models.add_workout(day, name, exercises)
    await update.message.reply_text(
        f"\u2705 *{escape_md(DAY_NAMES[day])}*: {escape_md(name)} saved\\!",
        parse_mode="MarkdownV2",
    )


async def workout_done_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    workout_id = int(data.split(":")[1])
    await models.log_workout(workout_id, completed=True)
    streak = await models.get_workout_streak()
    await query.edit_message_text(
        f"\U0001f4aa Workout logged\\! \U0001f525 Streak: {streak} days",
        parse_mode="MarkdownV2",
    )


async def supplement_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    supplements = await models.get_supplement_status_today()
    msg = format_supplement_checklist(supplements)

    # Build inline buttons for untaken supplements
    keyboard = []
    row = []
    for s in supplements:
        if not s.get("taken_today"):
            row.append(InlineKeyboardButton(
                f"\u2705 {s['name']}", callback_data=f"supp_taken:{s['id']}"
            ))
            if len(row) == 2:
                keyboard.append(row)
                row = []
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await update.message.reply_text(msg, parse_mode="MarkdownV2", reply_markup=reply_markup)


async def supplement_add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add supplement: /supplement_add Omega-3 morning"""
    raw = " ".join(context.args) if context.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: `/supplement_add Name time_of_day`\n\n"
            "Times: `morning`, `afternoon`, `evening`\n\n"
            "Example: `/supplement_add Omega\\-3 morning`",
            parse_mode="MarkdownV2",
        )
        return

    parts = raw.rsplit(" ", 1)
    if len(parts) == 2 and parts[1].lower() in ("morning", "afternoon", "evening"):
        name = parts[0].strip()
        time_of_day = parts[1].lower()
    else:
        name = raw.strip()
        time_of_day = "morning"

    await models.add_supplement(name, time_of_day)
    await update.message.reply_text(
        f"\u2705 Added *{escape_md(name)}* to {escape_md(time_of_day)} supplements\\.",
        parse_mode="MarkdownV2",
    )


async def supplement_taken_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("\u2705 Taken!")
    supp_id = int(query.data.split(":")[1])
    await models.log_supplement(supp_id)

    # Refresh the supplement list
    supplements = await models.get_supplement_status_today()
    msg = format_supplement_checklist(supplements)

    keyboard = []
    row = []
    for s in supplements:
        if not s.get("taken_today"):
            row.append(InlineKeyboardButton(
                f"\u2705 {s['name']}", callback_data=f"supp_taken:{s['id']}"
            ))
            if len(row) == 2:
                keyboard.append(row)
                row = []
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await query.edit_message_text(msg, parse_mode="MarkdownV2", reply_markup=reply_markup)
