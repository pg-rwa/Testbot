"""Message formatting helpers for Telegram."""

from datetime import date

PRIORITY_ICONS = {"high": "\U0001f534", "med": "\U0001f7e1", "low": "\u26aa"}
DOMAIN_ICONS = {
    "work": "\U0001f4bc",
    "family": "\U0001f3e0",
    "health": "\U0001f4aa",
    "personal": "\U0001f9d1",
    "strategy": "\U0001f3af",
}


def _pri(priority: str) -> str:
    return PRIORITY_ICONS.get(priority, "")


def _dom(domain: str) -> str:
    return DOMAIN_ICONS.get(domain, "\U0001f4cb")


def format_task(task: dict, show_id: bool = True) -> str:
    check = "\u2705" if task["status"] == "done" else "\u2b1c"
    pri = _pri(task["priority"])
    tags = ""
    if task["tags"]:
        tags = " " + " ".join(f"#{t}" for t in task["tags"].split(",") if t)
    carried = ""
    if task.get("carried_over", 0) > 0:
        carried = f" \U0001f504{task['carried_over']}"
    id_str = f"`{task['id']}.` " if show_id else ""
    return f"{id_str}{check} {pri} {task['text']}{tags}{carried}"


def format_task_list(tasks: list[dict], title: str = "Tasks") -> str:
    if not tasks:
        return f"*{title}*\nNo items yet\\."
    lines = [f"*{title}*\n"]
    for task in tasks:
        lines.append(format_task(task))
    return "\n".join(lines)


def format_delegation(d: dict) -> str:
    status = "\u2705" if d["status"] == "done" else "\u23f3"
    due = ""
    if d.get("due_date"):
        due = f" \\(due: {d['due_date']}\\)"
    return f"`{d['id']}.` {status} *{escape_md(d['person'])}* \\- {escape_md(d['task'])}{due}"


def format_delegation_list(delegations: list[dict]) -> str:
    if not delegations:
        return "*Follow\\-ups*\nNo pending follow\\-ups\\."
    lines = ["\U0001f465 *Follow\\-ups*\n"]
    for d in delegations:
        lines.append(format_delegation(d))
    return "\n".join(lines)


def format_supplement_checklist(supplements: list[dict]) -> str:
    if not supplements:
        return "\U0001f48a *Supplements*\nNone configured\\. Use /supplement\\_add to set up\\."
    lines = ["\U0001f48a *Supplements*\n"]
    current_time = ""
    for s in supplements:
        if s["time_of_day"] != current_time:
            current_time = s["time_of_day"]
            lines.append(f"\n_{escape_md(current_time.title())}_")
        check = "\u2705" if s.get("taken_today") else "\u2b1c"
        lines.append(f"`{s['id']}.` {check} {escape_md(s['name'])}")
    return "\n".join(lines)


def format_workout(workout: dict | None) -> str:
    if not workout:
        return "\U0001f3cb *Workout*\nRest day\\! No workout scheduled\\."
    lines = [f"\U0001f3cb *Workout \\- {escape_md(workout['name'])}*\n"]
    if workout.get("exercises"):
        for ex in workout["exercises"].split("\n"):
            if ex.strip():
                lines.append(f"  \u2022 {escape_md(ex.strip())}")
    return "\n".join(lines)


def format_family_events(events: list[dict]) -> str:
    if not events:
        return "\U0001f3e0 *Family*\nNo upcoming events\\."
    lines = ["\U0001f3e0 *Family & Personal*\n"]
    for e in events:
        status = "\u2705" if e["status"] == "done" else "\u2b1c"
        date_str = f" \\({e['event_date']}\\)" if e.get("event_date") else ""
        cat = f"\\[{escape_md(e['category'])}\\] " if e["category"] != "general" else ""
        lines.append(f"`{e['id']}.` {status} {cat}{escape_md(e['text'])}{date_str}")
    return "\n".join(lines)


def format_morning_briefing(tasks: list[dict], delegations: list[dict],
                            workout: dict | None, supplements: list[dict],
                            family_events: list[dict],
                            calendar_events: list[dict] | None = None,
                            email_summary: dict | None = None,
                            important_emails: list[dict] | None = None) -> str:
    today = date.today()
    day_name = today.strftime("%A")
    date_str = today.strftime("%b %d")

    sections = [f"\u2600\ufe0f *Good morning\\! Here's your {escape_md(day_name)}, {escape_md(date_str)}*\n"]

    # Calendar events (if connected)
    if calendar_events is not None:
        if calendar_events:
            sections.append(f"\U0001f4c5 *Calendar* \\({len(calendar_events)} event{'s' if len(calendar_events) != 1 else ''}\\)")
            for ev in calendar_events:
                if ev["all_day"]:
                    sections.append(f"  \U0001f30d {escape_md(ev['summary'])} \\(all day\\)")
                else:
                    sections.append(f"  \U0001f552 {escape_md(ev['start'])} \\- {escape_md(ev['summary'])}")
            sections.append("")
        else:
            sections.append("\U0001f4c5 *Calendar* \\- No events today")
            sections.append("")

    # Email summary (if connected)
    if email_summary is not None:
        sections.append(f"\U0001f4e7 *Email* \\- {email_summary['unread']} unread, {email_summary['important']} important")
        if important_emails:
            for em in important_emails[:3]:
                sections.append(f"  \u2757 *{escape_md(em['sender'])}* \\- {escape_md(em['subject'][:50])}")
        sections.append("")

    # Top priorities (high priority tasks)
    high = [t for t in tasks if t["priority"] == "high"]
    if high:
        sections.append("\U0001f525 *TOP PRIORITIES*")
        for i, t in enumerate(high[:3], 1):
            sections.append(f"  {i}\\. {escape_md(t['text'])}")
        sections.append("")

    # All tasks
    if tasks:
        sections.append(format_task_list(tasks, title=f"\U0001f4cb Today's Tasks \\({len(tasks)}\\)"))
        sections.append("")

    # Follow-ups
    if delegations:
        sections.append(format_delegation_list(delegations))
        sections.append("")

    # Workout
    sections.append(format_workout(workout))
    sections.append("")

    # Supplements
    if supplements:
        morning_supps = [s for s in supplements if s["time_of_day"] == "morning"]
        if morning_supps:
            sections.append("\U0001f48a *Morning Supplements*")
            for s in morning_supps:
                check = "\u2705" if s.get("taken_today") else "\u2b1c"
                sections.append(f"  {check} {escape_md(s['name'])}")
            sections.append("")

    # Family
    if family_events:
        sections.append(format_family_events(family_events))

    return "\n".join(sections)


def format_evening_review(done_tasks: list[dict], pending_tasks: list[dict],
                          workout: dict | None, supplements: list[dict]) -> str:
    total = len(done_tasks) + len(pending_tasks)
    done_count = len(done_tasks)

    sections = ["\U0001f319 *Evening Review*\n"]

    if total > 0:
        sections.append(f"\u2705 *Done: {done_count}/{total} tasks*")
        for t in done_tasks[:5]:
            sections.append(f"  \u2705 {escape_md(t['text'])}")
        if pending_tasks:
            sections.append(f"\n\u27a1\ufe0f *Carrying over: {len(pending_tasks)} tasks*")
            for t in pending_tasks[:5]:
                sections.append(f"  \u2b1c {escape_md(t['text'])}")
        sections.append("")

    if workout:
        sections.append(f"\U0001f4aa *Workout: {escape_md(workout['name'])}* \\- completed?")
        sections.append("")

    evening_supps = [s for s in supplements if s["time_of_day"] == "evening"]
    if evening_supps:
        sections.append("\U0001f48a *Evening supplements:*")
        for s in evening_supps:
            check = "\u2705" if s.get("taken_today") else "\u2b1c"
            sections.append(f"  {check} {escape_md(s['name'])}")
        sections.append("")

    sections.append("_Any wins or reflections to capture? Just type them\\._")

    return "\n".join(sections)


def escape_md(text: str) -> str:
    """Escape MarkdownV2 special characters."""
    special = r"_*[]()~`>#+-=|{}.!"
    result = ""
    for ch in str(text):
        if ch in special:
            result += f"\\{ch}"
        else:
            result += ch
    return result
