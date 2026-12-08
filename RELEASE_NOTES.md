# ClassQuiz redesign for Synturn

## Repository audit

The source snapshot was audited before editing. ClassQuiz uses Svelte 5 and SvelteKit 2, Vite, TypeScript, Tailwind CSS 4, and component-level styles. Svelte's local state renders game events from a shared Socket.IO client. FastAPI is the source of game and session state. The stack uses PostgreSQL for application data, Valkey for live games, and Meilisearch for search.

| Surface | Original entry points and state |
| --- | --- |
| Participant | `/play` handles PIN and QR entry, lobby, questions, results, and rejoin. `lib/play/join.svelte` checks the room and sends `join_game`. The route restores the player token and handles question, score, and host connection events. |
| Presenter | `/admin` registers the host. `lib/admin.svelte` and `lib/play/admin/` render the active question, timer, response count, slides, charts, and leaderboard. `SocketGameControls` sends existing game-control events. `/remote` and `/controller` also use the existing control flow. |
| Creator and dashboard | `/create` and `/edit` share `lib/editor.svelte`. `/dashboard` lists quizzes and Quiztivity activities and opens the launch dialog. The editor and launch flows still use `/api/v1/editor/start`, `/api/v1/editor/finish`, and `/api/v1/quiz/start/{id}`. |
| Supporting screens | Landing, account, import, search, practice, saved results, file library, moderation, and Quiztivity keep their routes and use the refreshed visual system. |

## Interface and compatibility

- The design uses slate text, white and slate canvases, 1px borders, 16px cards, 10px controls, and a blue primary action. The light and dark palettes share the same surface, ink, accent, and interaction tokens. The system font stack scales with the device, and scores, timers, counts, and codes use tabular figures.
- Participant entry checks the code first. A QR or direct link prefills it. The second step requests the existing name and any custom field or CAPTCHA. Players and hosts can set appearance independently. Existing quiz backgrounds can appear around the stage, and existing answer colors remain in use.
- Question and answer text on participant devices is the new launch default. The shape-button mode remains available. Present saves and then opens the launch dialog. Save returns to the dashboard.
- The presenter uses the lobby QR and a compact join-code control on active interactive questions. Scored answers retain the existing reveal flow. Visible polls animate an anonymous option tally. Hidden polls show the response count, and the final leaderboard uses restrained motion with reduced-motion support.
- The existing Socket.IO event names, game routes, scoring, and editor request endpoints are retained. The live poll event and editor-start quiz ID are additive. Newly introduced interface copy is in English. Existing question translations and language selection remain available.

## Slide workspace update

- The editor shows slide order, a live preview, and slide settings in three columns on wide screens. Narrow screens stack the panels. The Preview dialog offers a larger presenter or participant preview and lets the creator step through slides without joining a session.
- Slide reordering and deletion move the matching translated questions with the base slide. The existing content-slide editor and question types are available from the slide list.
- The live presenter toolbar sits below the stage. The Right Arrow key advances the current presenter action, and Fullscreen expands the stage. Quiz players see feedback on their own answer when results are shown. Poll players see a response confirmation without a points total for that poll.
- The preview uses the ClassQuiz design system and does not submit answers or start a live session.

## Verification

- The production frontend build completed. The original repository has existing TypeScript diagnostics, so the full `svelte-check` suite remains non-green.
- Chromium was exercised at 360px, 820px, and 1440px using the production frontend and a local API and Socket.IO fixture. Checks covered code validation, the custom field, theme persistence, QR display, rejoin, visible and hidden polls, all six interactive question types, leaderboard, keyboard navigation, live and enlarged slide previews, the question picker, content-slide rendering, reordering, and save followed by launch.
- Python syntax and the poll tally were checked, including the tally's hidden-results behavior and an in-progress poll with existing stored answers. The Compose service graph and environment defaults were checked statically.
- The complete Docker stack and database migrations still need a run on the target host. Verify real CAPTCHA, host and player sessions across devices, hardware controllers if used, uploaded media and content slides, and the actual projector. See [DEPLOYMENT.md](DEPLOYMENT.md).

## Files changed

- `.env.example` (new)
- `Caddyfile-docker`
- `DEPLOYMENT.md` (new)
- `Dockerfile`
- `RELEASE_NOTES.md` (new)
- `classquiz/routers/box_controller/embedded/socket.py`
- `classquiz/routers/editor.py`
- `classquiz/socket_server/__init__.py`
- `classquiz/socket_server/helpers.py`
- `docker-compose.yml`
- `frontend/.dockerignore` (new)
- `frontend/Dockerfile`
- `frontend/src/app.css`
- `frontend/src/app.d.ts`
- `frontend/src/hooks.server.ts`
- `frontend/src/lib/admin.svelte`
- `frontend/src/lib/components/Appearance.svelte` (new)
- `frontend/src/lib/components/buttons/brown.svelte`
- `frontend/src/lib/components/buttons/gray.svelte`
- `frontend/src/lib/config.ts`
- `frontend/src/lib/dashboard/start_game.svelte`
- `frontend/src/lib/editor.svelte`
- `frontend/src/lib/editor/ABCDEditorPart.svelte`
- `frontend/src/lib/editor/AddNewQuestionPopup.svelte`
- `frontend/src/lib/editor/SlidePreview.svelte` (new)
- `frontend/src/lib/editor/VotingEditorPart.svelte`
- `frontend/src/lib/editor/card.svelte`
- `frontend/src/lib/editor/settings-card.svelte`
- `frontend/src/lib/editor/sidebar.svelte`
- `frontend/src/lib/editor/slide.svelte`
- `frontend/src/lib/editor/uploader.svelte`
- `frontend/src/lib/footer.svelte`
- `frontend/src/lib/hashcash.ts`
- `frontend/src/lib/navbar.svelte`
- `frontend/src/lib/play/admin/controls.svelte`
- `frontend/src/lib/play/admin/final_results.svelte`
- `frontend/src/lib/play/admin/game_not_started.svelte`
- `frontend/src/lib/play/admin/game_state.ts`
- `frontend/src/lib/play/admin/question.svelte`
- `frontend/src/lib/play/admin/results.svelte`
- `frontend/src/lib/play/admin/slide.svelte`
- `frontend/src/lib/play/admin/voting_results.svelte`
- `frontend/src/lib/play/answer-palette.ts` (new)
- `frontend/src/lib/play/join.svelte`
- `frontend/src/lib/play/question.svelte`
- `frontend/src/lib/play/questions/check.svelte`
- `frontend/src/lib/play/results_kahoot.svelte`
- `frontend/src/lib/play/title.svelte`
- `frontend/src/lib/socket.ts`
- `frontend/src/routes/+layout.svelte`
- `frontend/src/routes/+page.svelte`
- `frontend/src/routes/account/login/+page.svelte`
- `frontend/src/routes/account/register/+page.svelte`
- `frontend/src/routes/account/settings/+page.svelte`
- `frontend/src/routes/admin/+page.svelte`
- `frontend/src/routes/controller/+page.svelte`
- `frontend/src/routes/dashboard/+page.svelte`
- `frontend/src/routes/edit/+page.svelte`
- `frontend/src/routes/edit/files/+page.svelte`
- `frontend/src/routes/explore/+page.svelte`
- `frontend/src/routes/import/+page.svelte`
- `frontend/src/routes/moderation/+page.svelte`
- `frontend/src/routes/play/+page.svelte`
- `frontend/src/routes/practice/+page.svelte`
- `frontend/src/routes/quiztivity/create/+page.svelte`
- `frontend/src/routes/quiztivity/edit/+page.svelte`
- `frontend/src/routes/quiztivity/play/+page.svelte`
- `frontend/src/routes/remote/+page.svelte`
- `frontend/src/routes/results/+page.svelte`
- `frontend/src/routes/results/[result_id]/+page.svelte`
- `frontend/src/routes/search/+page.svelte`
- `frontend/src/routes/view/[quiz_id]/ModComponent.svelte`
