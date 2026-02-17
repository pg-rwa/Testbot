"""Tests for delegation tracking."""

import re
from openclaw import models

DELEGATE_RE = re.compile(
    r"^(.+?)\s*(?:—|-|–)\s*(.+?)(?:\s+by\s+(.+))?$", re.IGNORECASE
)


class TestDelegateParser:
    def test_simple_delegation(self):
        match = DELEGATE_RE.match("Priya — finish designs")
        assert match is not None
        assert match.group(1).strip() == "Priya"
        assert match.group(2).strip() == "finish designs"

    def test_delegation_with_due(self):
        match = DELEGATE_RE.match("Rahul — prepare board deck by Friday")
        assert match is not None
        assert match.group(1).strip() == "Rahul"
        assert match.group(2).strip() == "prepare board deck"
        assert match.group(3).strip() == "Friday"

    def test_delegation_with_dash(self):
        match = DELEGATE_RE.match("Arjun - review the PR")
        assert match is not None
        assert match.group(1).strip() == "Arjun"

    def test_delegation_with_endash(self):
        match = DELEGATE_RE.match("Priya \u2013 update mockups")
        assert match is not None
        assert match.group(1).strip() == "Priya"


class TestDelegationCRUD:
    async def test_add_and_get(self):
        d_id = await models.add_delegation("Priya", "finish designs", due_date="Friday")
        assert d_id is not None

        delegations = await models.get_delegations(status="pending")
        assert len(delegations) >= 1
        assert any(d["person"] == "Priya" for d in delegations)

    async def test_complete_delegation(self):
        d_id = await models.add_delegation("Rahul", "prepare deck")
        result = await models.complete_delegation(d_id)
        assert result is not None
        assert result["person"] == "Rahul"

        pending = await models.get_delegations(status="pending")
        assert not any(d["id"] == d_id for d in pending)

    async def test_complete_nonexistent(self):
        result = await models.complete_delegation(9999)
        assert result is None
