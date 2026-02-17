"""Data access functions for all domains."""

from datetime import date, datetime
from openclaw.db import get_db


# ── Tasks ──────────────────────────────────────────────────────────────

async def add_task(text: str, domain: str = "work", priority: str = "med",
                   tags: str = "", due_date: str | None = None) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO tasks (text, domain, priority, tags, due_date) VALUES (?, ?, ?, ?, ?)",
            (text, domain, priority, tags, due_date),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_tasks(status: str = "pending", domain: str | None = None,
                    tag: str | None = None) -> list[dict]:
    db = await get_db()
    try:
        query = "SELECT * FROM tasks WHERE status = ?"
        params: list = [status]
        if domain:
            query += " AND domain = ?"
            params.append(domain)
        if tag:
            query += " AND tags LIKE ?"
            params.append(f"%{tag}%")
        query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'med' THEN 2 ELSE 3 END, created_at"
        rows = await db.execute(query, params)
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def complete_task(task_id: int) -> dict | None:
    db = await get_db()
    try:
        row = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        task = await row.fetchone()
        if not task:
            return None
        await db.execute(
            "UPDATE tasks SET status = 'done', completed_at = datetime('now') WHERE id = ?",
            (task_id,),
        )
        await db.commit()
        return dict(task)
    finally:
        await db.close()


async def delete_task(task_id: int) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


async def carry_over_tasks():
    """Move incomplete tasks from previous days to today."""
    db = await get_db()
    try:
        await db.execute(
            """UPDATE tasks SET carried_over = carried_over + 1
               WHERE status = 'pending'
               AND date(created_at) < date('now')
               AND due_date IS NULL""",
        )
        await db.commit()
    finally:
        await db.close()


async def get_today_stats() -> dict:
    db = await get_db()
    try:
        row = await db.execute(
            "SELECT COUNT(*) as total FROM tasks WHERE status = 'pending'"
        )
        pending = (await row.fetchone())["total"]
        row = await db.execute(
            "SELECT COUNT(*) as total FROM tasks WHERE status = 'done' AND date(completed_at) = date('now')"
        )
        done_today = (await row.fetchone())["total"]
        return {"pending": pending, "done_today": done_today}
    finally:
        await db.close()


# ── Delegations ────────────────────────────────────────────────────────

async def add_delegation(person: str, task: str, due_date: str | None = None) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO delegations (person, task, due_date) VALUES (?, ?, ?)",
            (person, task, due_date),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_delegations(status: str = "pending") -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            "SELECT * FROM delegations WHERE status = ? ORDER BY due_date, created_at",
            (status,),
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def complete_delegation(delegation_id: int) -> dict | None:
    db = await get_db()
    try:
        row = await db.execute("SELECT * FROM delegations WHERE id = ?", (delegation_id,))
        delegation = await row.fetchone()
        if not delegation:
            return None
        await db.execute(
            "UPDATE delegations SET status = 'done', completed_at = datetime('now') WHERE id = ?",
            (delegation_id,),
        )
        await db.commit()
        return dict(delegation)
    finally:
        await db.close()


async def update_delegation_notes(delegation_id: int, notes: str) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute(
            "UPDATE delegations SET notes = ? WHERE id = ?",
            (notes, delegation_id),
        )
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


# ── Meetings ───────────────────────────────────────────────────────────

async def create_meeting(title: str) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO meetings (title) VALUES (?)", (title,),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def add_meeting_note(meeting_id: int, note: str, is_action: bool = False) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO meeting_notes (meeting_id, note, is_action_item) VALUES (?, ?, ?)",
            (meeting_id, note, int(is_action)),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_meeting_notes(meeting_id: int) -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            "SELECT * FROM meeting_notes WHERE meeting_id = ? ORDER BY created_at",
            (meeting_id,),
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def get_today_meetings() -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            "SELECT * FROM meetings WHERE date = date('now') ORDER BY created_at",
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


# ── Workouts ───────────────────────────────────────────────────────────

async def add_workout(day_of_week: int, name: str, exercises: str) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO workouts (day_of_week, name, exercises) VALUES (?, ?, ?)",
            (day_of_week, name, exercises),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_today_workout() -> dict | None:
    db = await get_db()
    try:
        today_dow = date.today().weekday()
        row = await db.execute(
            "SELECT * FROM workouts WHERE day_of_week = ?", (today_dow,),
        )
        workout = await row.fetchone()
        return dict(workout) if workout else None
    finally:
        await db.close()


async def log_workout(workout_id: int, completed: bool = True) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO workout_logs (workout_id, completed) VALUES (?, ?)",
            (workout_id, int(completed)),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_workout_streak() -> int:
    db = await get_db()
    try:
        rows = await db.execute(
            """SELECT DISTINCT date FROM workout_logs
               WHERE completed = 1
               ORDER BY date DESC LIMIT 30""",
        )
        dates = [r["date"] for r in await rows.fetchall()]
        if not dates:
            return 0
        streak = 0
        check = date.today()
        for d in dates:
            if d == str(check):
                streak += 1
                check = date.fromordinal(check.toordinal() - 1)
            else:
                break
        return streak
    finally:
        await db.close()


# ── Supplements ────────────────────────────────────────────────────────

async def add_supplement(name: str, time_of_day: str = "morning", notes: str = "") -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO supplements (name, time_of_day, notes) VALUES (?, ?, ?)",
            (name, time_of_day, notes),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_supplements(time_of_day: str | None = None) -> list[dict]:
    db = await get_db()
    try:
        if time_of_day:
            rows = await db.execute(
                "SELECT * FROM supplements WHERE time_of_day = ? ORDER BY name",
                (time_of_day,),
            )
        else:
            rows = await db.execute("SELECT * FROM supplements ORDER BY time_of_day, name")
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def log_supplement(supplement_id: int) -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO supplement_logs (supplement_id, taken) VALUES (?, 1)",
            (supplement_id,),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_supplement_status_today() -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            """SELECT s.*,
                      CASE WHEN sl.id IS NOT NULL THEN 1 ELSE 0 END as taken_today
               FROM supplements s
               LEFT JOIN supplement_logs sl
                   ON s.id = sl.supplement_id AND sl.date = date('now')
               ORDER BY s.time_of_day, s.name""",
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


# ── Family Events ──────────────────────────────────────────────────────

async def add_family_event(text: str, event_date: str | None = None,
                           category: str = "general") -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO family_events (text, event_date, category) VALUES (?, ?, ?)",
            (text, event_date, category),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_family_events(status: str = "pending") -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            "SELECT * FROM family_events WHERE status = ? ORDER BY event_date, created_at",
            (status,),
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def complete_family_event(event_id: int) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute(
            "UPDATE family_events SET status = 'done', completed_at = datetime('now') WHERE id = ?",
            (event_id,),
        )
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


# ── Reflections ────────────────────────────────────────────────────────

async def save_reflection(content: str, reflection_type: str = "daily") -> int:
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO reflections (content, type) VALUES (?, ?)",
            (content, reflection_type),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_reflections(reflection_type: str = "daily", limit: int = 7) -> list[dict]:
    db = await get_db()
    try:
        rows = await db.execute(
            "SELECT * FROM reflections WHERE type = ? ORDER BY date DESC LIMIT ?",
            (reflection_type, limit),
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()
