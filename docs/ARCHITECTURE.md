# Architecture

Diary is a single-user FastAPI and HTMX web application backed by a local SQLite database. The server renders full HTML pages and HTML partial fragments with Jinja2, while HTMX handles in-page updates without a separate frontend build step.

## Where to Start

New contributors should read three files first: `backend/main.py` to see how the FastAPI app, middleware pipeline, routers, and scheduled jobs are assembled; `backend/models.py` to understand the five SQLite ORM tables (`Topic`, `Entry`, `Reminder`, `Setting`, `Brief`) shared across the app; and `backend/routers/diary.py` to see the end-to-end HTMX, service, and Jinja2 partial response pattern in action.

## Request Flow

Every HTTP interaction follows the same path from browser to SQLite and back:

1. **HTMX or browser request**: The user triggers an action in a Jinja template (for example, submitting a form with `hx-post="/api/entries"` or clicking a toggle with `hx-post="/api/provider"`). HTMX sends an asynchronous HTTP request to the FastAPI backend.
2. **Middleware pipeline (`backend/main.py`, `backend/auth.py`)**:
   - `SessionMiddleware` (registered last so it runs outermost) decodes the signed session cookie using `SECRET_KEY`.
   - `GatekeeperMiddleware` runs next. Requests to `PUBLIC_PATHS` (`/login`, `/auth/google`, `/auth/callback`, `/manifest.json`, `/sw.js`) or `PUBLIC_PREFIXES` (`/static/`) pass through. For all other paths, when `AUTH_MODE=dev` and the client is loopback (or tailnet when `TRUST_TAILNET=true`), the middleware auto-populates `request.session["email"]` with `ALLOWED_EMAIL`. Unauthenticated `/api/*` requests receive a `401` JSON response; unauthenticated page requests redirect to `/login`. Any authenticated email not matching `ALLOWED_EMAIL` is cleared and rejected with `403`. Every response receives security headers (`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `Strict-Transport-Security` on HTTPS).
3. **FastAPI router (`backend/routers/*.py`)**: FastAPI matches the route, validates path, query, or form parameters, and opens a request-scoped SQLAlchemy `Session` via `Depends(get_db)` from `backend/database.py`.
4. **Service layer (`backend/services/*.py`)**: Routers delegate non-trivial work to services: AI completions go through `services/ai.py` (`complete()`), semantic indexing and search go through `services/embeddings.py`, external API lookups go through `services/external.py`, morning brief assembly goes through `services/brief.py`, and PDF rendering goes through `services/pdf.py`.
5. **SQLite persistence (`backend/database.py`, `backend/models.py`)**: Routers and services read and write ORM models (`Topic`, `Entry`, `Reminder`, `Setting`, `Brief`) against the local SQLite database (`data/diary.db`). Embedding calls are best-effort so entries still save if Ollama is unavailable. When the request finishes, `get_db()` closes the session. Background APScheduler jobs (`_scheduled_brief` and `_coach_nudge` in `backend/main.py`) create and close their own `SessionLocal()` sessions.
6. **Jinja2 template response (`backend/templating.py`, `frontend/templates/`)**: For page loads, the router returns a full template (`diary.html`, `chat.html`, `calendar.html`, `review.html`, `topics.html`, `coach.html`). For HTMX mutations, the router returns a small partial template (such as `partials/entry_card.html`, `partials/topic_options.html`, or `partials/provider_toggle.html`) rendered with the shared `markdown` filter and `MOOD_EMOJI` global. HTMX swaps the returned HTML fragment into the target DOM element (or reloads the page on `HX-Refresh: true` for theme changes).

## Application Assembly and Auth

| Module | Purpose | Endpoints / Entry Points | Tables Touched |
|---|---|---|---|
| `backend/main.py` | FastAPI app assembly, middleware ordering (`SessionMiddleware` outermost, `GatekeeperMiddleware` inner), `/static` mount, Jinja2 globals/filters, router registration, APScheduler lifespan jobs | `lifespan(app)`, `_scheduled_brief()`, `_coach_nudge()`, `POST /api/theme`, `GET /login`, `GET /manifest.json`, `GET /sw.js` | All tables at startup via `init_db()`; `briefs`, `entries`, `reminders`, `settings` via `_scheduled_brief()` |
| `backend/auth.py` | Single-user gatekeeper middleware, security headers, and Google OAuth routes (`auth_router`) | `GatekeeperMiddleware`, `GET /auth/google`, `GET /auth/callback`, `GET /logout` | None (uses signed session cookie) |

## Router Inventory (`backend/routers/`)

| Module | Purpose | Endpoints | Tables Touched |
|---|---|---|---|
| `backend/routers/__init__.py` | Package marker | None | None |
| `backend/routers/diary.py` | Daily diary page, entry CRUD, AI polish and mood scoring, custom topic creation, AI provider toggle | `GET /`, `POST /api/entries`, `POST /api/entries/{entry_id}/polish`, `DELETE /api/entries/{entry_id}`, `POST /api/topics`, `POST /api/provider` | `entries` (read, insert, update, delete), `topics` (read, insert), `settings` (read/write `ai_provider` via `services/ai.py`) |
| `backend/routers/chat.py` | Semantic RAG chat page and Q&A endpoint | `GET /chat`, `POST /api/chat` | `entries` (read via `services/embeddings.py`), `settings` (read `ai_provider` via `services/ai.py`) |
| `backend/routers/reminders.py` | Daily reminders CRUD and completion toggle | `GET /api/reminders`, `POST /api/reminders`, `POST /api/reminders/{rid}/toggle`, `DELETE /api/reminders/{rid}` | `reminders` (read, insert, update, delete) |
| `backend/routers/brief.py` | Morning brief HTMX endpoint (also callable by external cron with `?force=true`) | `GET /api/brief` | `briefs`, `entries`, `reminders`, `settings` (via `services/brief.py`) |
| `backend/routers/calendar_view.py` | Month calendar view with entry counts, reminders, holidays, and average daily mood | `GET /calendar` | `entries` (read), `reminders` (read), `settings` (read `ai_provider` via `services/ai.py`) |
| `backend/routers/review.py` | Weekly AI reflection over the last 7 days with mood chart, cached per ISO week | `GET /review`, `POST /api/review` | `entries` (read), `settings` (read/write `review:YYYY-Www`, read `ai_provider`) |
| `backend/routers/topics.py` | Topics overview and per-topic AI summaries (monthly or all-time), cached per topic and scope | `GET /topics`, `POST /api/topics/summary` | `topics` (read), `entries` (read), `settings` (read/write `topic-summary:{topic_id}:{scope}`, read `ai_provider`) |
| `backend/routers/coach.py` | Monthly mood-aware AI coaching session and persistent coach profile updates | `GET /coach`, `POST /api/coach` | `entries` (read, joined with `topics`), `settings` (read/write `coach:YYYY-MM` and `coach:profile`, read `ai_provider`) |
| `backend/routers/export.py` | PDF export downloads for a day, month, full archive, or topic | `GET /export/day/{day}.pdf`, `GET /export/month/{year}/{month}.pdf`, `GET /export/all.pdf`, `GET /export/topic/{topic_id}.pdf` | `entries` (read), `topics` (read), `settings` (read `topic-summary:{topic_id}:{scope}`) |

## Service Inventory (`backend/services/`)

| Module | Purpose | Entry Points | Tables Touched |
|---|---|---|---|
| `backend/services/__init__.py` | Package marker | None | None |
| `backend/services/ai.py` | Provider abstraction (`anthropic` vs `local` Ollama) and prompt helpers | `get_provider`, `set_provider`, `complete`, `polish`, `mood_score`, `weekly_review`, `topic_summary`, `coach_advice`, `coach_update_profile`, `chat_with_context` | `settings` (read/write `ai_provider`) |
| `backend/services/brief.py` | Morning brief generator combining yesterday's entries, open reminders, calendar events, weather, and holidays | `generate` | `briefs` (read, insert, update), `entries` (read), `reminders` (read), `settings` (via `services/ai.py`) |
| `backend/services/calendar_stub.py` | Placeholder calendar provider returning an empty list until Google Calendar or MS Graph is wired | `todays_events` | None |
| `backend/services/embeddings.py` | Ollama embedding generation, float32 BLOB packing/unpacking, and cosine similarity search | `pack`, `unpack`, `embed`, `embed_entry`, `search`, `context_block` | `entries` (read/update `embedding` and `embedding_model`) |
| `backend/services/external.py` | Best-effort keyless API clients (Open-Meteo, Nager.Date, ZenQuotes) with in-process caching | `todays_weather`, `holidays`, `daily_quote` | None |
| `backend/services/notify.py` | Best-effort phone push notifications via ntfy | `push` | None |
| `backend/services/pdf.py` | `fpdf2` A4 PDF builder using latin-1 core fonts and markdown HTML rendering | `entries_pdf` | None (reads `Entry` ORM attributes passed by caller) |

## Database Schema (`backend/database.py` and `backend/models.py`)

`backend/database.py` configures the SQLAlchemy engine against `settings.DATABASE_PATH` (`check_same_thread=False`), attempts to load the `sqlite_vec` extension on every new SQLite connection (`VEC_AVAILABLE`, falling back to in-Python cosine search if unavailable), and exposes `SessionLocal` and `get_db()`.

At application startup, `init_db()` runs:

1. `Base.metadata.create_all(engine)` to create all five tables defined in `backend/models.py`.
2. `_migrate()`, which inspects `PRAGMA table_info(entries)` and runs `ALTER TABLE entries ADD COLUMN mood INTEGER` if `mood` is missing on an older database.
3. `_seed_topics()`, which idempotently inserts the six preset topics (`Work`, `Personal`, `Discovery`, `Growth`, `Failure`, `Struggle`) with their default hex colors.

### Tables

- **`topics`**: Categories for entries.
  - `id`: `INTEGER` primary key
  - `name`: `VARCHAR(80)` unique, not null
  - `color`: `VARCHAR(7)` default `#7c6cf0`
  - `created_at`: `DATETIME`
- **`entries`**: Daily diary entries, optional AI-polished markdown, mood score, and vector embedding.
  - `id`: `INTEGER` primary key
  - `entry_date`: `DATE` indexed, default today
  - `title`: `VARCHAR(200)` default empty string
  - `raw_text`: `TEXT` default empty string
  - `polished_text`: `TEXT` default empty string
  - `topic_id`: `INTEGER` foreign key referencing `topics.id`, nullable
  - `embedding`: `BLOB` (`LargeBinary`) packed float32 vector, nullable
  - `embedding_model`: `VARCHAR(80)` default empty string
  - `mood`: `INTEGER` nullable (1 to 5, AI-scored)
  - `created_at`: `DATETIME`
  - `updated_at`: `DATETIME`
- **`reminders`**: Date-attached tasks and reminders.
  - `id`: `INTEGER` primary key
  - `text`: `VARCHAR(300)`
  - `due_date`: `DATE` indexed, default today
  - `done`: `BOOLEAN` default `False`
  - `created_at`: `DATETIME`
- **`settings`**: Key-value store for app preferences and cached AI outputs.
  - `key`: `VARCHAR(50)` primary key
  - `value`: `VARCHAR(500)` default empty string
  - Key namespaces in use: `ai_provider`, `review:{YYYY-Www}`, `topic-summary:{topic_id}:{YYYY-MM|all}`, `coach:{YYYY-MM}`, and `coach:profile`.
- **`briefs`**: Cached morning briefs, one row per date.
  - `brief_date`: `DATE` primary key
  - `content`: `TEXT` default empty string
  - `created_at`: `DATETIME`
