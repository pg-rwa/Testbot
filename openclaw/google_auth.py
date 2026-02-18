"""Google OAuth2 helper — handles credentials for Calendar & Gmail."""

import json
import logging
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger(__name__)

# If modifying scopes, delete token.json to re-authorize.
SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
]

_TOKEN_PATH = os.environ.get(
    "GOOGLE_TOKEN_PATH",
    str(Path(__file__).resolve().parent.parent / "token.json"),
)
_CREDS_PATH = os.environ.get(
    "GOOGLE_CREDENTIALS_PATH",
    str(Path(__file__).resolve().parent.parent / "credentials.json"),
)


def _save_token(creds: Credentials) -> None:
    with open(_TOKEN_PATH, "w") as f:
        f.write(creds.to_json())


def get_credentials() -> Credentials | None:
    """Return valid Google credentials, or None if not yet authorized."""
    creds = None

    if os.path.exists(_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(_TOKEN_PATH, SCOPES)

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
        except Exception:
            logger.warning("Token refresh failed — re-authorization needed.")
            creds = None

    if creds and creds.valid:
        return creds

    return None


def get_auth_url() -> str | None:
    """Generate an OAuth consent URL for the user to visit.

    Returns the URL string, or None if credentials.json is missing.
    """
    if not os.path.exists(_CREDS_PATH):
        return None

    flow = InstalledAppFlow.from_client_secrets_file(_CREDS_PATH, SCOPES)
    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"

    auth_url, _ = flow.authorization_url(
        access_type="offline",
        prompt="consent",
    )
    return auth_url


def exchange_code(code: str) -> Credentials | None:
    """Exchange an authorization code for credentials.

    Returns Credentials on success, None on failure.
    """
    if not os.path.exists(_CREDS_PATH):
        return None

    try:
        flow = InstalledAppFlow.from_client_secrets_file(_CREDS_PATH, SCOPES)
        flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
        flow.fetch_token(code=code)
        creds = flow.credentials
        _save_token(creds)
        return creds
    except Exception as e:
        logger.error("OAuth code exchange failed: %s", e)
        return None


def is_authorized() -> bool:
    """Check if we have valid Google credentials."""
    return get_credentials() is not None
