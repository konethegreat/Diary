# Report

One line per merged pull request, newest at the bottom.

- 2026-11-20: docs: add the agentos working plan (PHASES.md, TASKS.md, REPORT.md) so every agent has ordered, verifiable work.
- 2026-11-30: docs: map backend/main.py, all routers in backend/routers/, and all services in backend/services/ in docs/agentos/RESEARCH.md (verified with pytest: 141 passed).
- 2026-11-30: docs: add docs/ARCHITECTURE.md covering request flow, router/service inventory, and database schema for TASK-355 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: add docs/CONFIGURATION.md documenting all 20 environment variables in backend/config.py for TASK-357 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: link docs/ARCHITECTURE.md and docs/CONFIGURATION.md in README.md and remove em/en dashes for TASK-358 (verified with python -m pytest: 141 passed).
- 2026-11-30: docs: add a "Where to Start" paragraph to docs/ARCHITECTURE.md naming backend/main.py, backend/models.py, and backend/routers/diary.py for TASK-359 (verified with python -m pytest: 141 passed).
- 2026-12-12: test: TASK-456 ran pytest --cov=backend (1018 stmts, 43 miss, 96% total) with pytest-cov 7.1.0 installed temporarily in user site-packages; 0 modules in backend/routers/ or backend/services/ are below 60% (lowest router/service coverage: backend/services/external.py 88% [miss 60-61, 78-79, 95-96], backend/routers/topics.py 89% [miss 72, 82-83, 93-94, 99], backend/routers/review.py 98% [miss 89]; all other routers and services are 100%; lowest overall is backend/auth.py 76%); ticked Phase 2 experiment task in docs/agentos/TASKS.md (verified with python -m pytest --cov=backend --cov-report=term-missing: 141 passed, 3 warnings).
