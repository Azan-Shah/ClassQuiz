# HSE Hub and ClassQuiz classroom setup

Run both applications independently. Install the matching HSE Hub and ClassQuiz builds on the demo instances first. Use synthetic employee names and trainer email addresses during the demo.

| Setting | HSE Hub demo | ClassQuiz demo |
| --- | --- | --- |
| Public origin | `BASE_URL=https://hsehub-demo.synturn.com.my` | `PUBLIC_ORIGIN=https://quiz-demo.machan.live` in root Compose. Use `ROOT_ADDRESS` if your existing stack injects the API variable directly. |
| Partner origin | `CLASSQUIZ_ORIGIN=https://quiz-demo.machan.live` | `HSE_CLASSROOM_ORIGIN=https://hsehub-demo.synturn.com.my` |
| Shared secret | `CLASSQUIZ_SHARED_SECRET` | `HSE_CLASSROOM_SHARED_SECRET` |
| HSE Hub course codes | `CLASSQUIZ_PILOT_COURSES=YOUR_DEMO_COURSE_CODE` | Set pilot course codes in HSE Hub. |

Generate a fresh random shared secret with `openssl rand -hex 32` and set that same value on both demo instances. Keep each app's normal signing secret as configured. Use a different shared secret for each paired environment. The HSE Hub setting accepts comma-separated course codes. Keep the pilot list empty to leave live release disabled.

## Deploy the demo builds

1. Back up each app's existing database and keep its current data volumes, ports, and proxy rules. Use the source from the matching ZIP.
2. On ClassQuiz, build the updated backend and frontend. Use the updated backend image for the migration, API and ARQ worker services. The root Compose file passes the integration settings to these services. For a Compose file with pinned upstream images, point those services at the updated image and pass the two ClassQuiz integration variables through the shared backend environment. Apply `alembic upgrade head` before restarting the API and worker.
3. On HSE Hub, update the web and worker containers using your existing Compose deployment. HSE Hub uses its existing SQLite schema. Set the three `CLASSQUIZ_*` options shown above.
4. Confirm both API routes are reachable from the paired application containers. HSE Hub sends to `/api/v1/hse-classroom/rooms` and `/api/v1/hse-classroom/revocations` on ClassQuiz. ClassQuiz sends results to `/api/classroom-classquiz/v1/result` on HSE Hub. The browser posts a short-lived ticket to `/api/v1/hse-classroom/entry` before opening the live screen. Keep the application's signed request checks in place and configure the existing proxy or access rules to pass these requests to the applications.

## Run the classroom pilot

1. Set up a demo physical classroom session with a course version containing assessment questions. Confirm attendance and collect signatures using the existing workflow. Prepare two test participants, including one with an empty email.
2. As the session creator or an HSE administrator, select **Release via ClassQuiz**, choose the question timer, and select **Open ClassQuiz Host Screen**. The default is 30 seconds per question, adjustable between 10 and 120 seconds at first release. To include newly confirmed attendees, release again.
3. Participants open their HSE Hub training records and select **Start / Rejoin Assessment in ClassQuiz**. Use the host screen to start the round, close each question, and select **Finish and send answers** after the last question.
4. Confirm that one live attempt per participant appears in HSE Hub. Check that a pass follows the existing signature and certificate rules and that a failure exposes the HSE Hub retry button. Check that a matching trainer email reuses the existing ClassQuiz account and that a trainer without an email can use the internal release. A newly provisioned trainer can host from HSE Hub using the classroom handoff.
5. To exercise fallback, use **Switch to the HSE Hub assessment** and enter a reason. A participant already released can start the internal attempt. If the live reservation failed before release to the attendees, select the normal HSE Hub release button for them.

ClassQuiz queues results after the trainer finishes the round. The worker checks its queue every 15 seconds and retries delivery after temporary failures. Participants may return to HSE Hub while results are pending. HSE Hub records the submitted answer indices and calculates the grade using the course's saved pass mark.

## Production and domain move

Keep production disabled until the demo is accepted and the quiz host is approved for employee data. Pair `https://hsehub.synturn.com.my` with the approved quiz origin. For the intended move to `https://quiz.synturn.com.my`, drain the pending results before switching origins, preserve the ClassQuiz PostgreSQL database and accounts, and update both applications' origin settings together. Have any affected trainer and participants reopen the round from HSE Hub to obtain new browser credentials.
