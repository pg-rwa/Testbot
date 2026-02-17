"""Tests for task management."""

import re
from openclaw import models

# Replicate the parser logic here to test independently of telegram imports
TAG_RE = re.compile(r"#(\w+)")
PRIORITY_RE = re.compile(r"!(high|med|low)", re.IGNORECASE)

DOMAIN_KEYWORDS = {
    "family": ["family", "kids", "school", "travel", "home", "wife", "husband", "parent"],
    "health": ["workout", "gym", "supplement", "exercise", "run", "diet", "doctor", "dentist"],
    "strategy": ["strategy", "okr", "board", "investor", "fundraise", "roadmap", "vision"],
    "personal": ["personal", "hobby", "read", "book", "learn", "course"],
}


def _detect_domain(text: str, tags: list[str]) -> str:
    all_tags = set(t.lower() for t in tags)
    lower = text.lower()
    for domain, keywords in DOMAIN_KEYWORDS.items():
        if domain in all_tags:
            return domain
        for kw in keywords:
            if kw in lower:
                return domain
    if "work" in all_tags:
        return "work"
    return "work"


def _parse_task_text(raw: str) -> tuple[str, str, str, str]:
    tags = TAG_RE.findall(raw)
    priority_match = PRIORITY_RE.search(raw)
    priority = priority_match.group(1).lower() if priority_match else "med"
    clean = TAG_RE.sub("", raw)
    clean = PRIORITY_RE.sub("", clean).strip()
    domain = _detect_domain(clean, tags)
    tags = [t for t in tags if t.lower() != domain]
    tags_csv = ",".join(tags) if tags else ""
    return clean, domain, priority, tags_csv


class TestParseTaskText:
    def test_simple_task(self):
        text, domain, priority, tags = _parse_task_text("Buy milk")
        assert text == "Buy milk"
        assert domain == "work"
        assert priority == "med"
        assert tags == ""

    def test_with_tags(self):
        text, domain, priority, tags = _parse_task_text("Buy milk #family #grocery")
        assert text == "Buy milk"
        assert domain == "family"
        assert "grocery" in tags

    def test_with_priority(self):
        text, domain, priority, tags = _parse_task_text("Fix server !high #work")
        assert text == "Fix server"
        assert priority == "high"
        assert domain == "work"

    def test_health_detection(self):
        text, domain, priority, tags = _parse_task_text("Book dentist appointment")
        assert domain == "health"

    def test_family_detection(self):
        text, domain, priority, tags = _parse_task_text("Pick kids from school")
        assert domain == "family"

    def test_strategy_detection(self):
        text, domain, priority, tags = _parse_task_text("Prepare investor deck")
        assert domain == "strategy"


class TestTaskCRUD:
    async def test_add_and_get_task(self):
        task_id = await models.add_task("Test task", domain="work", priority="high")
        assert task_id is not None

        tasks = await models.get_tasks(status="pending")
        assert len(tasks) >= 1
        assert any(t["text"] == "Test task" for t in tasks)

    async def test_complete_task(self):
        task_id = await models.add_task("Complete me")
        result = await models.complete_task(task_id)
        assert result is not None
        assert result["text"] == "Complete me"

        pending = await models.get_tasks(status="pending")
        assert not any(t["id"] == task_id for t in pending)

    async def test_delete_task(self):
        task_id = await models.add_task("Delete me")
        deleted = await models.delete_task(task_id)
        assert deleted is True

        deleted_again = await models.delete_task(task_id)
        assert deleted_again is False

    async def test_complete_nonexistent(self):
        result = await models.complete_task(9999)
        assert result is None

    async def test_filter_by_domain(self):
        await models.add_task("Work task", domain="work")
        await models.add_task("Family task", domain="family")

        work_tasks = await models.get_tasks(domain="work")
        assert all(t["domain"] == "work" for t in work_tasks)

    async def test_priority_ordering(self):
        await models.add_task("Low prio", priority="low")
        await models.add_task("High prio", priority="high")
        await models.add_task("Med prio", priority="med")

        tasks = await models.get_tasks()
        priorities = [t["priority"] for t in tasks]
        assert priorities.index("high") < priorities.index("med")
        assert priorities.index("med") < priorities.index("low")
