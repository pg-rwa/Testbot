"""Shared test fixtures."""

import pytest
import tempfile
import os

import openclaw.db


@pytest.fixture(autouse=True)
async def test_db(tmp_path):
    """Create a fresh temp DB for each test."""
    db_path = str(tmp_path / "test.db")
    openclaw.db.DB_PATH = db_path
    await openclaw.db.init_db()
    yield db_path
    # Cleanup happens automatically with tmp_path
