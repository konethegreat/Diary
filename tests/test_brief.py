"""Unit and endpoint tests for the morning brief router and service.

Uses a stubbed AI service (no real network or provider calls) while
conftest.py's autouse FakeNetwork intercepts any outbound HTTP calls.
"""
from datetime import date, timedelta

import pytest
from helpers import run, stub_ai_complete

from backend.models import Brief, Reminder
from backend.services import brief as brief_service


def test_brief_success_returns_rendered_brief_and_caches_it(
    client, db, add_entry, monkeypatch
):
    today = date.today()
    yesterday = today - timedelta(days=1)
    add_entry(title="Sprint", text="drafted notes", polished="Wrapped sprint", day=yesterday)
    db.add(Reminder(text="Send invoice", due_date=today))
    db.commit()

    calls = stub_ai_complete(
        monkeypatch, "**Good morning.** Focus on sending the invoice."
    )

    response = client.get("/api/brief")

    assert response.status_code == 200
    assert "<strong>Good morning.</strong>" in response.text
    assert "Focus on sending the invoice." in response.text
    assert "Couldn't generate the brief" not in response.text
    assert len(calls) == 1
    assert calls[0]["system"] == brief_service.BRIEF_SYSTEM
    assert calls[0]["max_tokens"] == 600
    assert "Sprint\nWrapped sprint" in calls[0]["prompt"]
    assert f"- Send invoice (due {today})" in calls[0]["prompt"]

    db.expire_all()
    saved = db.get(Brief, today)
    assert saved is not None
    assert saved.content == "**Good morning.** Focus on sending the invoice."


def test_brief_empty_data_builds_empty_markers_and_returns_brief(
    client, db, monkeypatch
):
    today = date.today()
    calls = stub_ai_complete(monkeypatch, "Quiet morning with no open items.")

    response = client.get("/api/brief")

    assert response.status_code == 200
    assert "Quiet morning with no open items." in response.text
    assert len(calls) == 1
    prompt = calls[0]["prompt"]
    assert f"Today is {today.strftime('%A, %B %d, %Y')}." in prompt
    assert "Calendar events today:\n- (none)" in prompt
    assert "Open reminders:\n- (none)" in prompt
    assert "Yesterday's diary:\n(no entries)" in prompt

    db.expire_all()
    saved = db.get(Brief, today)
    assert saved is not None
    assert saved.content == "Quiet morning with no open items."


def test_brief_provider_failure_renders_error_and_does_not_cache(
    client, db, monkeypatch
):
    stub_ai_complete(monkeypatch, error=RuntimeError("provider unavailable"))

    response = client.get("/api/brief")

    assert response.status_code == 200
    assert "Couldn&#39;t generate the brief" in response.text or "generate the brief" in response.text
    assert "provider unavailable" in response.text

    db.expire_all()
    assert db.get(Brief, date.today()) is None


def test_brief_service_propagates_http_failure_without_caching(
    db, net, anthropic_key
):
    net.fail = lambda request: request.url.host == "api.anthropic.com"

    with pytest.raises(Exception):
        run(brief_service.generate(db, force=True))

    db.expire_all()
    assert db.get(Brief, date.today()) is None
