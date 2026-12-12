"""Endpoint and helper tests for the weekly review router.

Uses a stubbed AI service (no real network or provider calls) while
conftest.py's autouse FakeNetwork intercepts any outbound HTTP calls.
"""
from datetime import date, timedelta

from backend.models import Setting
from backend.routers import review as review_router


def test_review_success_renders_and_caches_weekly_review(
    client, db, add_entry, monkeypatch
):
    today = date.today()
    six_days_ago = today - timedelta(days=6)
    eight_days_ago = today - timedelta(days=8)

    add_entry(
        title="Kickoff",
        text="rough kickoff notes",
        polished="Started the sprint cleanly.",
        day=six_days_ago,
        mood=4,
    )
    add_entry(
        title="Wrap",
        text="Closed out the remaining bugs.",
        day=today,
        mood=None,
    )
    add_entry(
        title="Too old",
        text="Should not be included in the 7-day window.",
        day=eight_days_ago,
        mood=2,
    )

    captured = {}

    async def fake_complete(_db, system, prompt, max_tokens=1500):
        captured["system"] = system
        captured["prompt"] = prompt
        captured["max_tokens"] = max_tokens
        return "**Solid week.** Keep the momentum going."

    monkeypatch.setattr(review_router.ai, "complete", fake_complete)

    response = client.post("/api/review")

    assert response.status_code == 200
    assert "<strong>Solid week.</strong>" in response.text
    assert "Keep the momentum going." in response.text
    assert "No entries in the last 7 days" not in response.text

    assert captured["system"] == review_router.ai.REVIEW_SYSTEM
    assert captured["max_tokens"] == 800
    assert f"[{six_days_ago.isoformat()}] Kickoff (mood 4/5)" in captured["prompt"]
    assert "Started the sprint cleanly." in captured["prompt"]
    assert f"[{today.isoformat()}] Wrap\nClosed out the remaining bugs." in captured["prompt"]
    assert "Too old" not in captured["prompt"]

    key = review_router._week_key(today)
    db.expire_all()
    saved = db.get(Setting, key)
    assert saved is not None
    assert saved.value == "**Solid week.** Keep the momentum going."

    page = client.get("/review")
    assert page.status_code == 200
    assert "<strong>Solid week.</strong>" in page.text
    assert "Regenerate" in page.text


def test_review_no_entries_returns_error_without_calling_ai(
    client, db, add_entry, monkeypatch
):
    today = date.today()
    add_entry(
        title="Old entry",
        text="Outside the last 7 days.",
        day=today - timedelta(days=10),
        mood=3,
    )

    called = False

    async def fail_if_called(_db, system, prompt, max_tokens=1500):
        nonlocal called
        called = True
        raise AssertionError("AI provider should not be called when there are no entries")

    monkeypatch.setattr(review_router.ai, "complete", fail_if_called)

    response = client.post("/api/review")

    assert response.status_code == 200
    assert not called
    assert "No entries in the last 7 days" in response.text
    assert "write something first." in response.text

    key = review_router._week_key(today)
    db.expire_all()
    assert db.get(Setting, key) is None

    page = client.get("/review")
    assert page.status_code == 200
    assert "0 entries" in page.text
    assert "No review yet for this week." in page.text


def test_review_mood_chart_data_shape_and_rendering(client, db, add_entry):
    today = date.today()
    add_entry(title="Day 1", text="low energy", day=today - timedelta(days=6), mood=2)
    add_entry(title="Day 4a", text="morning", day=today - timedelta(days=3), mood=3)
    add_entry(title="Day 4b", text="evening", day=today - timedelta(days=3), mood=4)
    add_entry(title="Day 6", text="no mood scored", day=today - timedelta(days=1), mood=None)
    add_entry(title="Day 7", text="great day", day=today, mood=5)
    add_entry(title="Old", text="out of range", day=today - timedelta(days=8), mood=1)

    entries = review_router._week_entries(db, today)
    mood_days = review_router._mood_days(entries, today)

    assert len(mood_days) == 7
    assert [item["date"] for item in mood_days] == [
        today - timedelta(days=i) for i in range(6, -1, -1)
    ]
    for item in mood_days:
        assert set(item.keys()) == {"date", "mood"}
        assert isinstance(item["date"], date)
        assert item["mood"] is None or (isinstance(item["mood"], int) and 1 <= item["mood"] <= 5)

    assert [item["mood"] for item in mood_days] == [
        2,
        None,
        None,
        round((3 + 4) / 2),
        None,
        None,
        5,
    ]

    page = client.get("/review")
    assert page.status_code == 200
    assert page.text.count('class="mood-bar"') == 7
    assert page.text.count('class="bar none"') == 4
    assert "height: 40%" in page.text
    assert "height: 80%" in page.text
    assert "height: 100%" in page.text
