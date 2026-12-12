"""Unit and endpoint tests for the calendar router and calendar/holiday stubs.

Uses conftest.py's autouse FakeNetwork so no real outbound HTTP calls occur.
"""
import re
from datetime import date

from helpers import run

from backend.models import Reminder
from backend.services import calendar_stub, external


def _cell_html(html: str, iso_date: str) -> str:
    pattern = rf'<a class="cal-cell[^"]*" href="/\?d={re.escape(iso_date)}">.*?</a>'
    match = re.search(pattern, html, re.DOTALL)
    assert match is not None, f"calendar cell for {iso_date} not found"
    return match.group(0)


def test_month_view_renders_navigation_weekdays_entries_and_moods(client, add_entry):
    add_entry(title="Morning", text="good start", day=date(2026, 4, 3), mood=3)
    add_entry(title="Evening", text="great finish", day=date(2026, 4, 3), mood=5)
    for i in range(4):
        add_entry(title=f"Note {i}", text="busy day", day=date(2026, 4, 10))
    add_entry(title="Previous month", text="should not show", day=date(2026, 3, 31))

    response = client.get("/calendar", params={"y": 2026, "m": 4})

    assert response.status_code == 200
    assert "April" in response.text
    assert "2026" in response.text
    assert 'href="/calendar?y=2026&m=3"' in response.text
    assert 'href="/calendar?y=2026&m=5"' in response.text
    for weekday in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"):
        assert f'<span class="wd">{weekday}</span>' in response.text

    day_3 = _cell_html(response.text, "2026-04-03")
    assert day_3.count('<span class="cal-dot"></span>') == 2
    assert '<span class="mood-mark">' in day_3

    day_10 = _cell_html(response.text, "2026-04-10")
    assert day_10.count('<span class="cal-dot"></span>') == 3

    day_1 = _cell_html(response.text, "2026-04-01")
    assert day_1.count('<span class="cal-dot"></span>') == 0
    assert '<span class="mood-mark">' not in day_1


def test_month_view_wraps_year_at_january_and_december(client):
    jan = client.get("/calendar", params={"y": 2026, "m": 1})
    assert jan.status_code == 200
    assert 'href="/calendar?y=2025&m=12"' in jan.text
    assert 'href="/calendar?y=2026&m=2"' in jan.text

    dec = client.get("/calendar", params={"y": 2026, "m": 12})
    assert dec.status_code == 200
    assert 'href="/calendar?y=2026&m=11"' in dec.text
    assert 'href="/calendar?y=2027&m=1"' in dec.text


def test_month_view_marks_open_reminders_on_matching_day_only(client, db):
    db.add(Reminder(text="Call dentist", due_date=date(2026, 4, 12), done=False))
    db.add(Reminder(text="Already paid", due_date=date(2026, 4, 14), done=True))
    db.add(Reminder(text="Next month task", due_date=date(2026, 5, 1), done=False))
    db.commit()

    response = client.get("/calendar", params={"y": 2026, "m": 4})

    assert response.status_code == 200
    day_12 = _cell_html(response.text, "2026-04-12")
    day_14 = _cell_html(response.text, "2026-04-14")
    day_1 = _cell_html(response.text, "2026-04-01")

    assert '<span class="cal-dot rem"></span>' in day_12
    assert '<span class="cal-dot rem"></span>' not in day_14
    assert '<span class="cal-dot rem"></span>' not in day_1


def test_holiday_stub_returns_nothing_in_month_view_and_calendar_stub(client, net):
    assert calendar_stub.todays_events() == []
    assert net.holidays == []

    response = client.get("/calendar", params={"y": 2026, "m": 4})

    assert response.status_code == 200
    assert '<span class="hol">' not in response.text
    holiday_requests = net.to("date.nager.at")
    assert len(holiday_requests) == 1
    assert holiday_requests[0].url.path == "/api/v3/PublicHolidays/2026/ZA"


def test_holidays_returns_empty_dict_on_upstream_failure(client, net):
    net.fail = lambda request: request.url.host == "date.nager.at"

    assert run(external.holidays(2026)) == {}

    response = client.get("/calendar", params={"y": 2026, "m": 4})
    assert response.status_code == 200
    assert '<span class="hol">' not in response.text


def test_month_view_renders_holiday_when_present(client, net):
    net.holidays = [{"date": "2026-04-27", "localName": "Freedom Day"}]

    response = client.get("/calendar", params={"y": 2026, "m": 4})

    assert response.status_code == 200
    day_27 = _cell_html(response.text, "2026-04-27")
    assert '<span class="hol">Freedom Day</span>' in day_27
