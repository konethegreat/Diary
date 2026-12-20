# Report

One line per merged pull request, newest at the bottom.

- 2026-11-20: docs: add the agentos working plan (PHASES.md, TASKS.md, REPORT.md) so every agent has ordered, verifiable work.
- 2026-11-30: docs: map backend/main.py, all routers in backend/routers/, and all services in backend/services/ in docs/agentos/RESEARCH.md (verified with pytest: 141 passed).
- 2026-11-30: docs: add docs/ARCHITECTURE.md covering request flow, router/service inventory, and database schema for TASK-355 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: add docs/CONFIGURATION.md documenting all 20 environment variables in backend/config.py for TASK-357 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: link docs/ARCHITECTURE.md and docs/CONFIGURATION.md in README.md and remove em/en dashes for TASK-358 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: add a "Where to Start" paragraph to docs/ARCHITECTURE.md naming backend/main.py, backend/models.py, and backend/routers/diary.py for TASK-359 (verified with python -m pytest: 141 passed).
- 2026-12-12: experiment: ran `pytest --cov=backend` and `python -m pytest --cov=backend` for TASK-455; both exited with unrecognized argument because `pytest-cov` is not installed or listed in `requirements-dev.txt`, so exact percentages below 60 percent could not be computed without adding a dependency. Static gap note for Phase 2: `backend/routers/brief.py`, `backend/routers/coach.py`, `backend/routers/review.py`, and `backend/routers/calendar_view.py` lack dedicated test files, and `backend/services/calendar_stub.py` and `backend/services/external.py` have no direct unit tests (verified with python -m pytest: 141 passed, 2 warnings in 24.50s).
- 2026-12-12: test: added `tests/test_brief.py` covering morning brief success, empty data, and provider failure with a stubbed AI service for TASK-457 (verified with python -m pytest: 145 passed, 2 warnings in 21.24s).
- 2026-12-12: test: added `tests/test_coach.py` covering monthly coach success, empty month, provider failure, and best-effort profile update failure with a stubbed AI service for TASK-458 (verified with python -m pytest: 149 passed, 2 warnings in 20.98s).
- 2026-12-12: test: added `tests/test_calendar.py` covering month view rendering, year rollover navigation, open vs completed reminders on a day, holiday stub returning nothing, upstream holiday failure fallback, and populated holiday rendering for TASK-460 (verified with python -m pytest: 155 passed, 2 warnings in 21.74s).
- 2026-12-15: refactor: extracted shared `stub_ai_complete` helper into `tests/helpers.py` and updated `tests/test_brief.py` and `tests/test_coach.py` to reuse it for TASK-466; `tests/test_calendar.py` uses `FakeNetwork` without AI stubs and `tests/test_review.py` is pending merge in PR #16 (verified with python -m pytest: 155 passed, 2 warnings in 20.24s).
- 2026-12-12: test: added `tests/test_review.py` covering weekly review success, empty week with no AI call, and mood chart data shape and rendering with a stubbed AI service for TASK-459 (verified with python -m pytest: 148 passed, 2 warnings in 21.62s).
