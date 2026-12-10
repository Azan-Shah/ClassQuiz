# ClassQuiz Architecture

## 1. System Overview & Stack Rules

ClassQuiz is a web application for authoring quizzes and QuizTivities, hosting live games, participating or practising, and reviewing saved game results. This reference describes the updated ClassQuiz project packaged with the performance fixes.

- **Frontend.** Svelte 5 and SvelteKit render TypeScript and Svelte components. Vite builds the app, the Node adapter produces `frontend/build`, and Tailwind CSS 4 supplies utility classes. The declared Docker runtime uses Node 24.
- **Backend.** The Python project requires `~=3.14`. FastAPI is exposed as `classquiz:app`. Ormar models share SQLAlchemy metadata and a database connection configured by `DB_URL`. Startup connects to the database and initializes Meilisearch. Shutdown disconnects the database. Alembic applies schema changes using a separate SQLAlchemy engine.
- **Persistence.** The default database and root Compose database are PostgreSQL. The migration chain uses PostgreSQL-specific DDL, and the editor handles an `asyncpg` exception.
- **Supporting services.** Root Compose runs PostgreSQL 16, Valkey 8, Meilisearch 1.7, a migration job, the API, the SvelteKit frontend, an ARQ worker, and Caddy. The Redis client talks to Valkey in Compose. Redis keys hold expiring game, login and editor state, plus caches and job data. Meilisearch indexes public quiz documents. Upload metadata lives in PostgreSQL and bytes go to local storage in root Compose. The backend also implements an S3-compatible storage adapter.
- **Request boundaries.** Browser API calls use `/api/v1/`. Caddy handles `/api`, `/api/*`, `/socket.io`, `/socket.io/*` and `/openapi.json` via the API container. Other requests go to SvelteKit. Browser components use HTTP for persisted resources and Socket.IO for live gameplay. SvelteKit server code uses `API_URL` for direct upstream access where wired.

## 2. Directory Tree & File Responsibilities

Selected paths from the archive are shown below. The route and migration directories contain additional files.

    ClassQuiz-master/
    |-- ARCHITECTURE.md
    |-- classquiz/
    |   |-- __init__.py
    |   |-- auth.py, cache.py, config.py
    |   |-- db/                      (__init__.py, models.py, quiztivity.py)
    |   |-- routers/                 (HTTP APIs and embedded-controller WebSocket)
    |   |-- socket_server/           (game events, helpers, session, export)
    |   |-- storage/                 (local and S3 adapters)
    |   |-- worker/                  (ARQ job registration and media jobs)
    |   |-- oauth/, emails/, helpers/, kahoot_importer/
    |   `-- tests/
    |-- frontend/
    |   |-- src/
    |   |   |-- app.html, app.css, hooks.server.ts
    |   |   |-- lib/
    |   |   `-- routes/
    |   |-- static/
    |   `-- package.json, svelte.config.js, vite.config.js
    |-- migrations/                  (env.py, versions/)
    |-- deploy/                      (demo and production Compose examples)
    |-- docker-compose.yml, docker-compose.dev.yml
    |-- Caddyfile, Caddyfile-docker, Dockerfile, Dockerfile.caddy
    `-- pyproject.toml, uv.lock, alembic.ini, start.sh, prestart.sh

| Path | Responsibility |
| --- | --- |
| `classquiz/__init__.py`, `config.py` | Router mounting, lifespan and middleware wiring, environment settings and shared service clients. |
| `classquiz/auth.py`, `cache.py`, `oauth/` | JWT and role dependencies, Redis account caching, remember-me refresh, OAuth provider callbacks. |
| `classquiz/db/` | Connection and metadata, persisted Ormar models, quiz and QuizTivity Pydantic payloads. |
| `classquiz/routers/` | REST handlers. `editor.py` saves authored quizzes, `quiz.py` reads and launches them, `results.py` reads and annotates saved games, and `live.py` provides live integrations. `box_controller/` has separate web and embedded handlers. |
| `classquiz/socket_server/` | Player, host and remote Socket.IO handlers, scoring and session operations. `export_helpers.py` saves a snapshot into `game_results`. |
| `classquiz/storage/`, `worker/` | Binary storage adapters and ARQ media jobs. The worker registers `calculate_hash`, `quiz_update` and scheduled editor-image cleanup. |
| `classquiz/helpers/`, `emails/`, `kahoot_importer/` | Search integration and reindex initialization, quiz sanitation and spreadsheets, SMTP templates and sending, Kahoot retrieval and import. |
| `frontend/src/routes/` | SvelteKit page views, data loaders, layouts and the `/overview` redirect. |
| `frontend/src/lib/` | Shared editor, player and host components, QuizTivity components, localization, types, stores, media and Socket.IO client. |
| `frontend/src/app.html`, `app.css`, `static/` | HTML template, global CSS and static icons/manifest. |
| `migrations/`, `classquiz/tests/` | Alembic schema and data migrations, and Python test modules. |
| `docker-compose.yml`, `Caddyfile-docker`, `start.sh`, `prestart.sh` | Root Compose services, reverse-proxy routing and API startup. The root Compose migration service runs `alembic upgrade head`. The API startup script also sources `prestart.sh` when present, which runs that command. |

## 3. Dependency & Wiring Map

- **Authentication.** `hooks.server.ts` reads the access-token cookie for SvelteKit locals and calls `GET /api/v1/users/check` when the decoded token is expired. Its `handleFetch` forwards same-origin SSR API GET/HEAD requests to `API_URL` and forwards the cookie when needed. FastAPI owns authentication enforcement through its dependencies and remember-me middleware. `+layout.server.ts` exposes the email from locals.
- **Edit and present.** `lib/editor.svelte` starts an edit session, submits the quiz with the returned token, and routes to `/dashboard`. Present adds `?present=<quiz_id>`. The dashboard opens `lib/dashboard/start_game.svelte` when the target quiz appears in its loaded list. The start dialog posts launch settings and routes to the host screen.
- **Gameplay.** `quiz.py` snapshots the quiz into Redis under `game:<pin>`. `lib/socket.ts` creates the Socket.IO client and offers `onSocket` for listener cleanup. The host uses `register_as_admin`, `start_game`, `set_question_number`, `get_question_results`, `show_solutions`, `get_final_results`, `get_export_token` and `save_quiz`. Players use `join_game`, `rejoin_game`, `submit_answer` and `leave_game`. `/remote` registers with `register_as_remote` and uses host control events. The embedded-controller WebSocket is mounted separately at `/api/v1/box-controller/embedded/socket/{game_id}`.
- **Results.** `save_quiz` calls `save_quiz_to_storage`, which gathers game data, answers, scores and custom fields from Redis and persists a snapshot. The Results list reads an owner-scoped summary page and the detail page reads the saved snapshot. The summary orders by timestamp and result ID, accepts an optional quiz filter, and returns the cursor for the next page.

The HTTP paths below are relative to `/api/v1`. Fields shown under “Input” are JSON unless explicitly identified as path, query or upload fields.

| Frontend caller | Method and path | Input |
| --- | --- | --- |
| Dashboard | GET `/quiz/list`, GET `/quiztivity/` | The dashboard fetches both lists in parallel. Quiz query `page_size=100`. Search filters the loaded items. |
| Dashboard | DELETE `/quiz/delete/{quiz_id}`, DELETE `/quiztivity/{uuid}` | Path ID. |
| Editor | GET `/quiz/get/{quiz_id}`, POST `/editor/start`, POST `/editor/finish` | Read uses path ID. Start uses query `edit` and optional `quiz_id`. Finish uses query `edit_id` and `QuizInput` with title, description, questions, visibility, appearance and optional translations. |
| Start dialog, player join | POST `/quiz/start/{quiz_id}`, GET `/quiz/play/check_captcha/{game_pin}` | Start query accepts `game_mode`, `captcha_enabled`, `custom_field`, `cqcs_enabled`, `randomize_answers`. Captcha check uses path PIN. |
| Quiz view and practice | GET `/quiz/get/public/{quiz_id}` | Path ID. The route also serves the owner of a private quiz. |
| Host and remote | GET `/utils/qr/{quiz_pin}`, GET `/live/players`, GET `/quiz/export_data/{export_token}` | QR path PIN. Remote sends query `game_pin` and `game_id`. Export sends path token and query `game_pin`. |
| Results list | GET `/results/summary` | Optional query `quiz_id` filters by quiz. `cursor` uses the last result timestamp and ID. `limit` defaults to 25 and accepts 1–100. The response contains `items` and `next_cursor`. |
| Results detail | GET `/results/{game_id}` | Path game ID. The frontend sends `include_quiz=true`. The detail handler always loads the related quiz. |
| Search and Explore | POST `/search/` | `q`, plus search `attributesToHighlight` or Explore `sort`. Backend accepts `offset`, `limit`, `filter` and crop/retrieval options. |
| Public profile and ratings | GET `/community/user/{user_id}`, GET `/community/quizzes/{user_id}`, POST `/community/rate/{quiz_id}` | Path IDs. Profile sends `imported=false` for quizzes. Rating sends `{type}` with `LIKE` or `DISLIKE`. |
| Moderation | GET `/moderation/quizzes`, POST `/moderation/rating/set/{quiz_id}` | List query `page`, `all`. Rating body `{rating}`. |
| Import and download | POST `/quiz/import/{quiz_id}`, POST `/quiz/excel-import`, POST `/eximport/`, GET `/eximport/{quiz_id}`, GET `/eximport/excel/{quiz_id}` | Kahoot ID, multipart `file` for Excel or CQA, and path IDs for downloads. |
| Storage library and editor media | GET `/storage/list`, `/storage/list/last`, `/storage/limit`, `/storage/info/{file_name}`, `/storage/download/{file_name}` | Optional query `since` or `count` on the two lists. Media ID is in the path. |
| Storage mutations and Pixabay | POST `/storage/`, POST `/storage/raw`, PUT/DELETE `/storage/meta/{file_id}`, GET `/pixabay/images`, POST `/pixabay/save` | Multipart `file` or raw bytes with `Content-Type`. PUT body `{filename, alt_text}`. Pixabay query `query, page` or `id`. |
| QuizTivity create, edit, play | POST `/quiztivity/create`, GET/PUT `/quiztivity/{uuid}`, GET `/quiztivity/shares/{uuid}` | Create and update `{title, pages}`. Read uses path ID of activity or share. |
| QuizTivity shares | GET `/quiztivity/{uuid}/shares`, POST `/quiztivity/shares/`, DELETE `/quiztivity/shares/{uuid}` | Path IDs and create body `{quiztivity, name, expire_in}` with optional name and duration in minutes. |
| Login and OAuth | POST `/login/start`, POST `/login/step/{step_id}`, GET `/users/oauth/{provider}/login` | `{email}`, then query `session_id` and `{auth_type, data}`. Provider is `google`, `github` or `custom`, with callbacks at the same prefix plus `/auth`. |
| Registration and password reset | POST `/users/create`, `/users/forgot-password`, `/users/reset-password` | `{username, email, password}`, `{email}`, and `{password, token}` respectively. |
| Account, avatar, sessions and API keys | GET `/users/me`, `/users/logout`, `/users/avatar`, `/users/avatar/{user_id}`, `/users/session`, `/users/sessions/list`; PUT `/users/password/update`; DELETE `/users/me`, `/users/sessions/{session_id}`; GET/POST/DELETE `/users/api_keys` | Change password uses `{old_password, new_password}`. Account deletion uses `{password}`. API-key deletion uses query `api_key`. |
| Account avatar editor | GET `/avatar/custom`, POST `/avatar/save` | Numeric appearance options as query parameters. |
| Account security | GET `/users/webauthn/list`; POST `/users/webauthn/add_key_init`, `/users/webauthn/add_key`; DELETE `/users/webauthn/key/{key_id}` | Initialization and deletion send `{password}`. Add sends a WebAuthn registration credential. |
| Account security | POST `/users/2fa/backup_code`, `/users/2fa/require_password`; GET/POST/DELETE `/users/2fa/totp` | Writes send `{password}`. Require-password also sends `require_password`. |
| Controller account pages | GET `/box-controller/web/list`, `/box-controller/web/controller`; POST `/box-controller/web/setup`, `/box-controller/web/modify`, `/box-controller/web/set_update` | Detail query `id`. Bodies `{name, player_name}`, `{id, name, player_name}`, `{id, version}` respectively. |

The HTML template links `apple-touch-icon.png`, `favicon-32x32.png`, `favicon-16x16.png` and `site.webmanifest` from `frontend/static/` via `%sveltekit.assets%`. SvelteKit fills `%sveltekit.head%` and `%sveltekit.body%` with route output and generated assets. The root `+layout.svelte` imports `app.css`, initializes theme and localization, and renders the navbar and command palette. Route components import additional assets from `src/lib/`.

### Participant live gameplay presentation

`frontend/src/routes/play/+page.svelte` consumes the existing `set_question_number`, `question_results`, `score_sync` and `final_results` Socket.IO events. It counts each server-provided score once per player and question, including scores replayed on rejoin. The final screen rebuilds totals from the full result snapshot. The ranking helper in `frontend/src/lib/play/participant-ranking.ts` includes players with positive totals and orders them by score. Equal final totals follow the existing host leaderboard order from the result history.

`frontend/src/lib/play/results_kahoot.svelte` displays the player's score and placement and delegates the top five to `participant_leaderboard.svelte`. Nickname-keyed rows animate from the previous score order into the current order while the presenter holds the result screen. Hidden results and voting rounds show acknowledgement only. The presenter can open the next question immediately. `participant_podium.svelte` presents up to three placements, followed by places four and five when available, plus the player's own score and placement. The participant question entrance, leaderboard and podium use Svelte motion with reduced-motion support. The components use the documented `cq-*` classes and theme tokens, and new labels use the English i18next fallback.

This presentation applies to standard live games on `/play`. HSE Hub classroom scoring and result delivery follow the integration flow documented below.

## 4. Database Schema

The source of truth for deployed DDL is the Alembic migration chain, ending at `819fd2080d76` in this archive. Application field definitions are in `classquiz/db/models.py`. Identifiers shown as UUIDs are represented by Ormar's UUID field and `CHAR(32)`-based migration types. Unmarked foreign-key delete actions use the default action in the migrations.

| Table | Columns | Foreign keys and uniqueness |
| --- | --- | --- |
| `users` | `id` PK, `email`, `username`, `password`, `verified`, `verify_key`, `created_at`, `auth_type`, `google_uid`, `avatar`, `github_user_id`, `require_password`, `backup_code`, `totp_secret`, `storage_used` | Unique `email`, `username`, `verify_key`, `google_uid`. `auth_type` uses `userauthtypes` with `LOCAL`, `GOOGLE`, `GITHUB`, `CUSTOM`. |
| `user_sessions` | `id` PK, `user`, `session_key`, `created_at`, `ip_address`, `user_agent`, `last_seen` | `user` → `users.id` CASCADE. Unique `session_key`. |
| `api_keys` | `key` string PK, `user` | `user` → `users.id` CASCADE. |
| `fido_credentials` | `pk` integer PK, `id` binary credential ID, `public_key`, `sign_count`, `user` | `user` → `users.id` CASCADE. |
| `quiz` | `id` PK, `public`, `title`, `description`, `created_at`, `updated_at`, `user_id`, `questions` JSON, `imported_from_kahoot`, `cover_image`, `background_color`, `background_image`, `kahoot_id`, `likes`, `dislikes`, `plays`, `views`, `mod_rating`, `translations` JSON, `meta_translations` JSON, `default_language` | `user_id` → `users.id` CASCADE. Migration definitions also declare uniqueness on `id`. |
| `game_results` | `id` PK, `quiz`, `user`, `timestamp`, `player_count`, `note`, `answers` JSON, `player_scores` JSON, `custom_field_data` JSON, `title`, `description`, `questions` JSON | `quiz` → `quiz.id` CASCADE. `user` → `users.id` CASCADE. |
| `rating` | `id` PK, `user`, `positive`, `created_at`, `quiz` | `user` → `users.id`, `quiz` → `quiz.id`. |
| `quiztivitys` | `id` PK, `title`, `created_at`, `user`, `pages` JSON | `user` → `users.id` CASCADE. |
| `quiztivityshares` | `id` PK, `name`, `expire_at`, `quiztivity`, `user` | `quiztivity` → `quiztivitys.id` CASCADE. `user` → `users.id` CASCADE. |
| `storage_items` | `id` PK, `uploaded_at`, `mime_type`, `hash`, `user`, `size`, `storage_path`, `deleted_at`, `alt_text`, `filename`, `thumbhash`, `server`, `imported` | `user` → `users.id` SET NULL. |
| `storageitems_quizs` | `id` integer PK, `quiz`, `storageitem` | `quiz` → `quiz.id`, `storageitem` → `storage_items.id`. Both update and delete CASCADE. |
| `storageitems_quiztivitys` | `id` integer PK, `quiztivity`, `storageitem` | `quiztivity` → `quiztivitys.id`, `storageitem` → `storage_items.id`. Both update and delete CASCADE. |
| `controller` | `id` PK, `user`, `secret_key`, `player_name`, `last_seen`, `first_seen`, `name`, `os_version`, `wanted_os_version` | `user` → `users.id`. |
| `instance_data` | `instance_id` PK | Migration definitions also declare uniqueness on `instance_id`. |
| `hse_classroom_rooms` | `id` PK, `host_id`, `source_digest`, `title`, `questions` JSONB, `seconds`, `phase`, `question_index`, `deadline`, `expires_at` | `host_id` → `users.id` SET NULL. |
| `hse_classroom_players` | `room_id` and `id` combined PK, `nickname`, `answers` JSONB, `delivery`, `delivery_tries`, `delivery_after` | `room_id` → `hse_classroom_rooms.id` CASCADE. Pending deliveries have a partial due-time index. |

PostgreSQL supplies indexes for primary-key and unique constraints. Migration `0c03f5bf9bb4` adds `ix_game_results_owner_history` on `game_results (user, timestamp, id)` and `ix_game_results_owner_quiz_history` on `game_results (user, quiz, timestamp, id)`. The summary uses these orderings for owner-wide and per-quiz history. Alembic maintains its own `alembic_version` table. Question and result details live in JSON columns, and active game/player state lives in Redis.

## 5. UI & Coding Conventions

- `app.css` defines light and `:root.dark` tokens under `--cq-*` for canvas, surface, secondary, ink, muted text, borders, accent, link, tint, success, danger, radii and shadow. The layout toggles `.dark` on the root from local storage.
- Global shared classes use `cq-*`, including `.cq-shell`, `.cq-workspace`, `.cq-card`, `.cq-input`, `.cq-button`, `.cq-primary`, `.cq-secondary`, `.cq-slide`, `.cq-answer` and the opt-in `.cq-workspace-title` heading class. The same file includes Tailwind utilities `normal-background`, `admin-button`, `action-button` and `btn-nav`. Routes also use Tailwind classes and Svelte-scoped styles. `--option-color` and `--option-ink` are consumed by answer-key styling.
- Page data is loaded by SvelteKit and passed to Svelte components. Interactive state uses runes including `$state`, `$derived` and `$effect`, and shared stores live in `stores.ts` and `stores.svelte.ts`. Some components use legacy Svelte reactivity. The displayed editor and gameplay screen can use `{#key ...}` to reset a subtree when its question changes.
- Quiz title, description and question markup are rendered using `{@html}` in several views. Editor and import code apply quiz-text sanitation in Python. Quiz color validators restrict CSS values. QuizTivity Markdown components use Marked and DOMPurify.
- UI translations run through the root localization context and i18next. Quiz translations travel separately in quiz payloads. The layout sets document language and direction from the selected locale.


### HSE Hub classroom live rounds

The optional integration keeps private assessment state separate from standard ClassQuiz games and from the public editor, Explore and practice routes. `classquiz/hse_classroom/` owns the signed inter-service create and revoke endpoints, single-use Redis browser tickets, room-scoped trainer and player cookies, current-round state, and result delivery. `frontend/src/routes/hse-classroom/[room]/[role]/+page.svelte` applies the existing ClassQuiz styles to a shared host-controlled lobby, question timer, answers, aggregate choice counts and delivery status. The fixed current-question view polls at most once every 1.8 seconds while the browser tab is visible. The host sees at most 100 participant rows, and the question projection loads only the current question.

The trainer account is matched by one canonical email or provisioned with no ordinary login credentials. The handoff grants access only to that room. Participant nicknames do not create ClassQuiz users. A live round uses up to 100 saved questions, at most 10 choices per question and 100 participants. PostgreSQL row locks protect phase changes and answer writes. Retries of the same accepted answer are idempotent. The round is available for eight hours after creation.

Finishing queues one answer set per joined participant in the same PostgreSQL transaction. The existing ARQ worker claims at most 25 due result rows, delivers in groups of five, and retries temporary failures after a bounded backoff. The signed callback carries no correctness keys or scoring rules. HSE Hub retains the decision and certificate authority. Explicit fallback can revoke a learner or close the room, and the callback also rechecks eligibility in HSE Hub. ClassQuiz results stay outside the public quiz results pages.

Root Compose mounts the optional HSE Hub origin and shared secret on the backend services. Caddy uses its existing API and frontend path rules. The additive migration leaves ordinary ClassQuiz records intact. See `CLASSQUIZ_CLASSROOM_SETUP.md` for paired settings and rollout steps. Validation includes the frontend production build, the migration from an empty PostgreSQL database to the new head, and a local two-app end-to-end run with synthetic attendees. The existing 123 Svelte type-check errors and 56 warnings matched the supplied baseline. Demo acceptance remains an operator step.
