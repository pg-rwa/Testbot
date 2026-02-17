"""Tests for health tracking — workouts and supplements."""

from datetime import date
from openclaw import models


class TestWorkouts:
    async def test_add_workout(self):
        today_dow = date.today().weekday()
        w_id = await models.add_workout(today_dow, "Push Day", "Bench 4x8\nOHP 3x10")
        assert w_id is not None

    async def test_get_today_workout(self):
        today_dow = date.today().weekday()
        await models.add_workout(today_dow, "Leg Day", "Squats 4x8\nLunges 3x12")
        workout = await models.get_today_workout()
        assert workout is not None
        assert workout["name"] == "Leg Day"

    async def test_log_workout(self):
        today_dow = date.today().weekday()
        w_id = await models.add_workout(today_dow, "Push Day", "Bench")
        log_id = await models.log_workout(w_id, completed=True)
        assert log_id is not None


class TestSupplements:
    async def test_add_supplement(self):
        s_id = await models.add_supplement("Omega-3", "morning")
        assert s_id is not None

    async def test_get_supplements(self):
        await models.add_supplement("Vitamin D", "morning")
        await models.add_supplement("Zinc", "evening")

        morning = await models.get_supplements(time_of_day="morning")
        assert any(s["name"] == "Vitamin D" for s in morning)

        all_supps = await models.get_supplements()
        assert len(all_supps) >= 2

    async def test_log_supplement(self):
        s_id = await models.add_supplement("Magnesium", "evening")
        log_id = await models.log_supplement(s_id)
        assert log_id is not None

    async def test_supplement_status_today(self):
        s_id = await models.add_supplement("Creatine", "morning")
        status = await models.get_supplement_status_today()
        creatine = [s for s in status if s["name"] == "Creatine"]
        assert len(creatine) == 1
        assert creatine[0]["taken_today"] == 0

        await models.log_supplement(s_id)
        status = await models.get_supplement_status_today()
        creatine = [s for s in status if s["name"] == "Creatine"]
        assert creatine[0]["taken_today"] == 1
