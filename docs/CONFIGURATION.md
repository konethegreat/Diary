# Configuration

Diary loads environment variables from a `.env` file in the repository root via `backend/config.py` (`python-dotenv`). All secrets live in environment variables only and are never committed to the repository.

At startup, `backend/config.py` validates the gatekeeper settings and raises a `RuntimeError` if `ALLOWED_EMAIL` is empty or if `SECRET_KEY` is missing or set to an insecure placeholder (`change-me` or `dev-insecure-change-me`).

## Environment Variables

### Authentication and Gatekeeper

| Variable | Required | Purpose |
|---|---|---|
| `ALLOWED_EMAIL` | Yes (validated at startup) | Single-user gatekeeper email address. Normalized to lowercase with whitespace stripped. Only sessions authenticated with this email are permitted; all others receive HTTP 403. |
| `SECRET_KEY` | Yes (validated at startup) | Cryptographic key used by `SessionMiddleware` to sign session cookies. Must be a strong random value (cannot be empty or a placeholder). |
| `AUTH_MODE` | No (optional, defaults to `oauth`) | Authentication mode (`oauth` or `dev`). `oauth` enforces Google OAuth login; `dev` auto-logs in loopback requests (and tailnet requests when `TRUST_TAILNET` is enabled) as `ALLOWED_EMAIL`. |
| `TRUST_TAILNET` | No (optional, defaults to false) | Boolean flag (`1`, `true`, or `yes`, case-insensitive). When enabled alongside `AUTH_MODE=dev`, treats Tailscale network devices like loopback and auto-logs them in as `ALLOWED_EMAIL`. |
| `GOOGLE_CLIENT_ID` | No (required at runtime when `AUTH_MODE` is `oauth`) | Google OAuth 2.0 client ID for `/auth/google` and `/auth/callback`. |
| `GOOGLE_CLIENT_SECRET` | No (required at runtime when `AUTH_MODE` is `oauth`) | Google OAuth 2.0 client secret paired with `GOOGLE_CLIENT_ID`. |

### AI Providers and Embeddings

| Variable | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | No (required at runtime when using Claude) | API key for Anthropic Claude completions, polishing, mood scoring, morning briefs, reviews, topic summaries, coaching, and chat. |
| `ANTHROPIC_MODEL` | No (optional, defaults to `claude-sonnet-4-6`) | Anthropic model identifier used when the active AI provider is Claude. |
| `OLLAMA_BASE_URL` | No (optional, defaults to `http://localhost:11434`) | Base URL of the local Ollama server used for local completions and entry embeddings. |
| `OLLAMA_MODEL` | No (optional, defaults to `llama3.1`) | Ollama model name used for text generation when the active AI provider is local Ollama. |
| `OLLAMA_EMBED_MODEL` | No (optional, defaults to `nomic-embed-text`) | Ollama embedding model name used for semantic indexing and RAG search over diary entries. |

### Storage and Scheduling

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_PATH` | No (optional, defaults to `data/diary.db`) | Path to the SQLite database file, resolved relative to the repository root. Parent directories are created automatically at startup. |
| `BRIEF_HOUR` | No (optional, defaults to `6`) | Integer hour of the day (0-23) when the scheduled daily morning brief job runs. |

### Push Notifications (ntfy)

| Variable | Required | Purpose |
|---|---|---|
| `NTFY_TOPIC` | No (optional; notifications disabled if empty) | Secret topic name for phone push notifications via ntfy. Anyone who knows the topic name can read its notifications, so use a long random name. |
| `NTFY_SERVER` | No (optional, defaults to `https://ntfy.sh`) | Base URL of the ntfy server used to deliver push notifications. |
| `NTFY_SEND_CONTENT` | No (optional, defaults to false) | Boolean flag (`1`, `true`, or `yes`, case-insensitive). Controls whether notifications include diary or brief text; by default only a generic ready ping is sent. |
| `APP_URL` | No (optional) | Base URL of the running application (such as a private Tailscale HTTPS URL), used as the click-through target in ntfy notifications. |

### External Keyless APIs

| Variable | Required | Purpose |
|---|---|---|
| `LATITUDE` | No (optional) | Geographic latitude used to fetch local weather from Open-Meteo for the morning brief. |
| `LONGITUDE` | No (optional) | Geographic longitude used to fetch local weather from Open-Meteo for the morning brief. |
| `COUNTRY_CODE` | No (optional, defaults to `ZA`) | ISO 3166-1 alpha-2 country code used to fetch public holidays from Nager.Date for the calendar and morning brief. |
