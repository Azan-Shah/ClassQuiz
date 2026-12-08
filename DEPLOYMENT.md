# Run ClassQuiz with Docker

This Compose stack builds ClassQuiz from the included source. It runs the frontend, API, background worker, database migrations, PostgreSQL, Valkey, Meilisearch, and a Caddy proxy. Caddy serves the UI, API, and Socket.IO through a single host port. The database, cache, search engine, and uploads use named Docker volumes.

## Start the application

1. Install Docker with the Compose plugin. Open a terminal in the extracted project directory.
2. Copy `.env.example` to `.env`. Set `POSTGRES_PASSWORD` and `CLASSQUIZ_SECRET_KEY` to different random hexadecimal values. Run `openssl rand -hex 32` twice to generate them. Keep the same values when restarting an existing instance.
3. Update `PUBLIC_ORIGIN` if users will access the application at a different address. Use the address from the browser, including the scheme and port where applicable, with no trailing slash. The app uses this value for join QR links, origin checks, and generated URLs.
4. If the host port already exists, update `CLASSQUIZ_PORT` and adjust `PUBLIC_ORIGIN` as needed. `CLASSQUIZ_BIND_ADDRESS` defaults to `127.0.0.1`. Set it to the network interface where the application must listen if other machines need direct access.
5. Build and start the stack.

   ```sh
   docker compose config --quiet
   docker compose up -d --build
   docker compose ps -a
   docker compose logs migrate api
   ```

6. Open the URL set in `PUBLIC_ORIGIN`. The default is `http://localhost:8080`. Create a host account, then create a quiz and choose **Present**. Join from a second browser or device.

The migration container should exit successfully after applying migrations. Docker manages the database and uploads volumes. Retain them when upgrading or stopping the app.

## Account and room settings

Host accounts can self-register initially. If an administrator will provision accounts during setup, create those accounts first and then set `REGISTRATION_DISABLED=true` in `.env`. Rebuild and restart the stack after changing the setting.

Set the SMTP options to enable password reset messages or email verification. The example skips email confirmation for initial setup. To offer CAPTCHA in the room settings, enable `CAPTCHA_ENABLED` and set a matching browser site key and backend secret for hCaptcha or reCAPTCHA. Rebuild the frontend after changing these settings.

## Verify the installation

- On a phone, open the QR code and join with the code and name. Confirm the QR URL uses the same address as `PUBLIC_ORIGIN`.
- Open a scored question and a poll. Check response counts, poll-bar updates, hidden results, scoring, and the final leaderboard.
- Refresh a participant browser during a running question and confirm the timer and session recover. Repeat with the presenter browser.
- Check a long question, an uploaded slide or image, and the final leaderboard on the intended projector. Check both light and dark mode.
- If enabled, verify CAPTCHA, email delivery, and the ClassQuizController on the installed stack. Check result export and persistence after restarting the services.
