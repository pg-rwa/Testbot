"""Google Calendar integration — fetch today's events."""

import logging
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build

from openclaw.google_auth import get_credentials

logger = logging.getLogger(__name__)


def _get_tz() -> ZoneInfo:
    return ZoneInfo(os.environ.get("TIMEZONE", "Asia/Dubai"))


async def get_today_events() -> list[dict] | None:
    """Fetch today's calendar events.

    Returns a list of event dicts, or None if not authorized.
    Each dict has: summary, start, end, location, all_day.
    """
    creds = get_credentials()
    if not creds:
        return None

    try:
        tz = _get_tz()
        now = datetime.now(tz)
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        service = build("calendar", "v3", credentials=creds)
        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=start_of_day.isoformat(),
                timeMax=end_of_day.isoformat(),
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        events = []
        for item in events_result.get("items", []):
            start = item.get("start", {})
            end = item.get("end", {})

            all_day = "date" in start
            if all_day:
                start_str = start["date"]
                end_str = end.get("date", "")
            else:
                start_dt = datetime.fromisoformat(start["dateTime"])
                end_dt = datetime.fromisoformat(end.get("dateTime", start["dateTime"]))
                start_str = start_dt.astimezone(tz).strftime("%H:%M")
                end_str = end_dt.astimezone(tz).strftime("%H:%M")

            events.append({
                "summary": item.get("summary", "(No title)"),
                "start": start_str,
                "end": end_str,
                "location": item.get("location", ""),
                "all_day": all_day,
            })

        return events

    except Exception as e:
        logger.error("Calendar fetch failed: %s", e)
        return None


async def get_upcoming_events(days: int = 7) -> list[dict] | None:
    """Fetch upcoming events for the next N days."""
    creds = get_credentials()
    if not creds:
        return None

    try:
        tz = _get_tz()
        now = datetime.now(tz)
        end = now + timedelta(days=days)

        service = build("calendar", "v3", credentials=creds)
        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=now.isoformat(),
                timeMax=end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                maxResults=20,
            )
            .execute()
        )

        events = []
        for item in events_result.get("items", []):
            start = item.get("start", {})
            end_info = item.get("end", {})

            all_day = "date" in start
            if all_day:
                start_str = start["date"]
                end_str = end_info.get("date", "")
            else:
                start_dt = datetime.fromisoformat(start["dateTime"])
                end_dt = datetime.fromisoformat(end_info.get("dateTime", start["dateTime"]))
                start_str = start_dt.astimezone(tz).strftime("%a %H:%M")
                end_str = end_dt.astimezone(tz).strftime("%H:%M")

            events.append({
                "summary": item.get("summary", "(No title)"),
                "start": start_str,
                "end": end_str,
                "location": item.get("location", ""),
                "all_day": all_day,
            })

        return events

    except Exception as e:
        logger.error("Calendar fetch failed: %s", e)
        return None
