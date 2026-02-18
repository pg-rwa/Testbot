"""Gmail integration — fetch unread and important emails."""

import base64
import logging
from email.utils import parseaddr

from googleapiclient.discovery import build

from openclaw.google_auth import get_credentials

logger = logging.getLogger(__name__)


async def get_unread_emails(max_results: int = 10) -> list[dict] | None:
    """Fetch recent unread emails from inbox.

    Returns a list of email dicts, or None if not authorized.
    Each dict has: subject, sender, snippet, date, id.
    """
    creds = get_credentials()
    if not creds:
        return None

    try:
        service = build("gmail", "v1", credentials=creds)
        results = (
            service.users()
            .messages()
            .list(
                userId="me",
                q="is:unread in:inbox",
                maxResults=max_results,
            )
            .execute()
        )

        messages = results.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg_ref in messages:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=msg_ref["id"], format="metadata",
                     metadataHeaders=["Subject", "From", "Date"])
                .execute()
            )

            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            sender_raw = headers.get("From", "Unknown")
            _, sender_email = parseaddr(sender_raw)
            # Extract display name, fall back to email
            sender_name = sender_raw.split("<")[0].strip().strip('"') or sender_email

            emails.append({
                "id": msg["id"],
                "subject": headers.get("Subject", "(No subject)"),
                "sender": sender_name,
                "snippet": msg.get("snippet", ""),
                "date": headers.get("Date", ""),
            })

        return emails

    except Exception as e:
        logger.error("Gmail fetch failed: %s", e)
        return None


async def get_important_emails(max_results: int = 5) -> list[dict] | None:
    """Fetch recent important/starred emails."""
    creds = get_credentials()
    if not creds:
        return None

    try:
        service = build("gmail", "v1", credentials=creds)
        results = (
            service.users()
            .messages()
            .list(
                userId="me",
                q="is:important is:unread",
                maxResults=max_results,
            )
            .execute()
        )

        messages = results.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg_ref in messages:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=msg_ref["id"], format="metadata",
                     metadataHeaders=["Subject", "From", "Date"])
                .execute()
            )

            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            sender_raw = headers.get("From", "Unknown")
            _, sender_email = parseaddr(sender_raw)
            sender_name = sender_raw.split("<")[0].strip().strip('"') or sender_email

            emails.append({
                "id": msg["id"],
                "subject": headers.get("Subject", "(No subject)"),
                "sender": sender_name,
                "snippet": msg.get("snippet", ""),
                "date": headers.get("Date", ""),
            })

        return emails

    except Exception as e:
        logger.error("Gmail fetch failed: %s", e)
        return None


async def get_email_summary() -> dict | None:
    """Get a summary of inbox status: total unread count + important."""
    creds = get_credentials()
    if not creds:
        return None

    try:
        service = build("gmail", "v1", credentials=creds)

        # Get unread count
        profile = service.users().getProfile(userId="me").execute()

        # Get unread in inbox
        results = (
            service.users()
            .messages()
            .list(userId="me", q="is:unread in:inbox", maxResults=1)
            .execute()
        )
        unread_total = results.get("resultSizeEstimate", 0)

        # Get important unread
        results = (
            service.users()
            .messages()
            .list(userId="me", q="is:important is:unread", maxResults=1)
            .execute()
        )
        important_count = results.get("resultSizeEstimate", 0)

        return {
            "email": profile.get("emailAddress", ""),
            "unread": unread_total,
            "important": important_count,
        }

    except Exception as e:
        logger.error("Gmail summary failed: %s", e)
        return None
