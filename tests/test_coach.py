"""Unit and endpoint tests for the monthly coach router.

Uses a stubbed AI service (no real network or provider calls) while
conftest.py's autouse FakeNetwork intercepts any outbound HTTP calls.
"""
from datetime import date

from backend.models import Setting
from backend.routers import coach as coach_router
from backend.services import ai


def test_coach_success_renders_advice_and_persists_session_and_profile(
    client, db, add_entry, monkeypatch
):
    add_entry(
        title="Kickoff",
        text="Started the new project.",
        polished="Started the new project cleanly.",
        day=date(2026, 4, 2),
        topic="Work",
        mood=4,
    )
    add_entry(
        title="Tough deploy",
        text="Debugged a migration.",
        day=date(2026, 4, 15),
        mood=2,
    )
    db.add(Setting(key="coach:profile", value="Existing profile notes."))
    db.add(Setting(key="coach:2026-03", value="March challenge: rest on Sundays."))
    db.commit()

    calls = []

    async def fake_complete(_db, system, prompt, max_tokens=1500):
        calls.append({"system": system, "prompt": prompt, "max_tokens": max_tokens})
        if system == ai.COACH_SYSTEM:
            return "**Strong month.** You handled the tough deploy."
        if system == ai.COACH_PROFILE_SYSTEM:
            return "Updated notes: shipped project kickoff."
        raise AssertionError(f"unexpected system prompt: {system}")

    monkeypatch.setattr(coach_router.ai, "complete", fake_complete)

    response = client.post("/api/coach", data={"ym": "2026-04"})

    assert response.status_code == 200
    assert "<strong>Strong month.</strong>" in response.text
    assert "You handled the tough deploy." in response.text
    assert 'id="coach-profile" hx-swap-oob="true"' in response.text
    assert "Updated notes: shipped project kickoff." in response.text

    assert len(calls) == 2
    advice_call = calls[0]
    assert advice_call["system"] == ai.COACH_SYSTEM
    assert advice_call["max_tokens"] == 1200
    assert "Existing profile notes." in advice_call["prompt"]
    assert "March challenge: rest on Sundays." in advice_call["prompt"]
    assert "Month: April 2026" in advice_call["prompt"]
    assert "2 of the month's days have mood scores." in advice_call["prompt"]
    assert "Kickoff" in advice_call["prompt"]
    assert "Tough deploy" in advice_call["prompt"]

    profile_call = calls[1]
    assert profile_call["system"] == ai.COACH_PROFILE_SYSTEM
    assert profile_call["max_tokens"] == 500
    assert "Existing profile notes." in profile_call["prompt"]
    assert "Kickoff" in profile_call["prompt"]

    db.expire_all()
    saved_session = db.get(Setting, "coach:2026-04")
    saved_profile = db.get(Setting, coach_router.PROFILE_KEY)
    assert saved_session is not None
    assert saved_session.value == "**Strong month.** You handled the tough deploy."
    assert saved_profile is not None
    assert saved_profile.value == "Updated notes: shipped project kickoff."


def test_coach_empty_month_returns_error_without_calling_ai(
    client, db, add_entry, monkeypatch
):
    add_entry(title="Wrong month", text="Not in February.", day=date(2026, 3, 1))

    async def fail_if_called(_db, system, prompt, max_tokens=1500):
        raise AssertionError("AI should not be called for a month with no entries")

    monkeypatch.setattr(coach_router.ai, "complete", fail_if_called)

    response = client.post("/api/coach", data={"ym": "2026-02"})

    assert response.status_code == 200
    assert "No entries in February 2026" in response.text
    assert 'class="error"' in response.text

    db.expire_all()
    assert db.get(Setting, "coach:2026-02") is None


def test_coach_provider_failure_renders_error_and_does_not_cache(
    client, db, add_entry, monkeypatch
):
    add_entry(title="Entry", text="Some notes.", day=date(2026, 5, 10), mood=3)

    async def failing_complete(_db, system, prompt, max_tokens=1500):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(coach_router.ai, "complete", failing_complete)

    response = client.post("/api/coach", data={"ym": "2026-05"})

    assert response.status_code == 200
    assert 'class="error"' in response.text
    assert "provider unavailable" in response.text

    db.expire_all()
    assert db.get(Setting, "coach:2026-05") is None
    assert db.get(Setting, coach_router.PROFILE_KEY) is None


def test_coach_profile_update_failure_still_saves_and_returns_advice(
    client, db, add_entry, monkeypatch
):
    add_entry(title="Steady work", text="Made progress.", day=date(2026, 6, 8), mood=4)
    db.add(Setting(key=coach_router.PROFILE_KEY, value="Keep this profile."))
    db.commit()

    async def partial_failure(_db, system, prompt, max_tokens=1500):
        if system == ai.COACH_SYSTEM:
            return "Solid progress this month."
        raise RuntimeError("profile update failed")

    monkeypatch.setattr(coach_router.ai, "complete", partial_failure)

    response = client.post("/api/coach", data={"ym": "2026-06"})

    assert response.status_code == 200
    assert "Solid progress this month." in response.text
    assert 'hx-swap-oob="true"' not in response.text

    db.expire_all()
    saved_session = db.get(Setting, "coach:2026-06")
    saved_profile = db.get(Setting, coach_router.PROFILE_KEY)
    assert saved_session is not None
    assert saved_session.value == "Solid progress this month."
    assert saved_profile is not None
    assert saved_profile.value == "Keep this profile."
