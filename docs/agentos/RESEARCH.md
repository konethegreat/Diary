# Phase 1 Research: Backend Entry Points, Routers, and Services

Mapped from `backend/main.py`, `backend/routers/`, and `backend/services/` for Phase 1 (`docs/ARCHITECTURE.md` input).

## Entry Point (`backend/main.py`)

- **Purpose**: FastAPI application assembly. Configures middleware order (`SessionMiddleware` outermost, then `GatekeeperMiddleware`), mounts `/static`, registers Jinja2 `markdown` filter and `MOOD_EMOJI` global, includes all routers (`auth`, `diary`, `chat`, `reminders`, `brief`, `calendar_view`, `review`, `topics`, `coach`, `export`), and runs APScheduler jobs in `lifespan` (`_scheduled_brief` at `BRIEF_HOUR:00`, `_coach_nudge` at `18:00` on the last day of each month).
- **Endpoints / Entry Points**:
  - `lifespan(app)` (calls `database.init_db()`, starts `AsyncIOScheduler`)
  - `_scheduled_brief()` (background cron job)
  - `_coach_nudge()` (background cron job)
  - `POST /api/theme` (`toggle_theme`)
  - `GET /login` (`login_page`)
  - `GET /manifest.json` (`manifest`)
  - `GET /sw.js` (`service_worker`)
- **Tables Touched**: Indirectly touches all tables (`topics`, `entries`, `reminders`, `settings`, `briefs`) via `init_db()` at startup, and `briefs`, `entries`, `reminders`, `settings` via `_scheduled_brief()` -> `services.brief.generate()`.

## Routers (`backend/routers/`)

| Module | Purpose | Endpoints | Tables Touched |
|---|---|---|---|
| `backend/routers/__init__.py` | Package marker | None | None |
| `backend/routers/diary.py` | Daily diary view, entry CRUD, AI polish + mood scoring, topic creation, provider toggle | `GET /`, `POST /api/entries`, `POST /api/entries/{entry_id}/polish`, `DELETE /api/entries/{entry_id}`, `POST /api/topics`, `POST /api/provider` | `entries` (read, insert, update, delete), `topics` (read, insert), `settings` (read/write `ai_provider` via `services/ai.py`) |
| `backend/routers/chat.py` | RAG chat page and semantic Q&A endpoint | `GET /chat`, `POST /api/chat` | `entries` (read via `services/embeddings.py`), `settings` (read `ai_provider` via `services/ai.py`) |
| `backend/routers/reminders.py` | Daily reminders/tasks CRUD | `GET /api/reminders`, `POST /api/reminders`, `POST /api/reminders/{rid}/toggle`, `DELETE /api/reminders/{rid}` | `reminders` (read, insert, update, delete) |
| `backend/routers/brief.py` | Morning brief HTMX endpoint (also callable by external cron) | `GET /api/brief` | `briefs`, `entries`, `reminders`, `settings` (via `services/brief.py`) |
| `backend/routers/calendar_view.py` | Month calendar view with entry counts, reminders, holidays, and average daily mood | `GET /calendar` | `entries` (read), `reminders` (read), `settings` (read `ai_provider` via `services/ai.py`) |
| `backend/routers/review.py` | AI weekly reflection over the last 7 days with mood chart, cached per ISO week | `GET /review`, `POST /api/review` | `entries` (read), `settings` (read/write `review:YYYY-Www`, read `ai_provider`) |
| `backend/routers/topics.py` | Topics overview and per-topic AI summaries (all-time or monthly), cached per topic and scope | `GET /topics`, `POST /api/topics/summary` | `topics` (read), `entries` (read), `settings` (read/write `topic-summary:{topic_id}:{scope}`, read `ai_provider`) |
| `backend/routers/coach.py` | Monthly mood-aware AI coaching session and persistent coach profile updates | `GET /coach`, `POST /api/coach` | `entries` (read, joined with `topics`), `settings` (read/write `coach:YYYY-MM` and `coach:profile`, read `ai_provider`) |
| `backend/routers/export.py` | PDF export downloads for a day, month, full archive, or topic | `GET /export/day/{day}.pdf`, `GET /export/month/{year}/{month}.pdf`, `GET /export/all.pdf`, `GET /export/topic/{topic_id}.pdf` | `entries` (read), `topics` (read), `settings` (read `topic-summary:{topic_id}:{scope}`) |

## Services (`backend/services/`)

| Module | Purpose | Entry Points | Tables Touched |
|---|---|---|---|
| `backend/services/__init__.py` | Package marker | None | None |
| `backend/services/ai.py` | AI provider routing (Anthropic Claude API or local Ollama) and prompt functions | `get_provider`, `set_provider`, `complete`, `polish`, `mood_score`, `weekly_review`, `topic_summary`, `coach_advice`, `coach_update_profile`, `chat_with_context` | `settings` (read/write `ai_provider`) |
| `backend/services/brief.py` | Morning brief generator combining yesterday's entries, open reminders, calendar events, weather, and holidays | `generate` | `briefs` (read, insert, update), `entries` (read), `reminders` (read), `settings` (via `services/ai.py`) |
| `backend/services/calendar_stub.py` | Placeholder calendar provider returning an empty list until Google Calendar or MS Graph is wired | `todays_events` | None |
| `backend/services/embeddings.py` | Ollama embeddings generation, float32 BLOB packing, and in-Python cosine similarity search | `pack`, `unpack`, `embed`, `embed_entry`, `search`, `context_block` | `entries` (read/update `embedding` and `embedding_model`) |
| `backend/services/external.py` | Best-effort keyless API clients (Open-Meteo, Nager.Date, ZenQuotes) with in-process cache | `todays_weather`, `holidays`, `daily_quote` | None |
| `backend/services/notify.py` | Best-effort phone push notifications via ntfy | `push` | None |
| `backend/services/pdf.py` | `fpdf2` A4 PDF builder using latin-1 core fonts and markdown HTML rendering | `entries_pdf` | None (reads `Entry` ORM attributes passed by caller) |
