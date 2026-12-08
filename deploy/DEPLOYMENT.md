# Deployment (Azan-Shah fork)

ClassQuiz self-host deployment for the Synturn HSE training environment.
Upstream: mawoka-myblock/ClassQuiz (MPL-2.0). This fork adds the `deploy/`
directory only — no application code changes.

## Files

- `deploy/docker-compose.prod.yml` — prod instance compose
- `deploy/docker-compose.demo.yml` — demo instance compose
- `deploy/DEPLOYMENT.md` — this file

## Instance layout on the deploy host

- `/home/hse/src/classquiz` — clone of this fork; provides the frontend
  build context
- `/home/hse/docker-compose/projects/quiz-prod/` — prod instance folder:
  `docker-compose.yml` = copy of `deploy/docker-compose.prod.yml`, plus `.env`
- `/home/hse/docker-compose/projects/quiz-demo/` — demo instance folder:
  same, using the demo compose

## `.env` keys (instance folder only — never committed)

| Key | Meaning |
|---|---|
| `POSTGRES_PASSWORD` | DB password (strong random, URL-safe hex) |
| `SECRET_KEY` | app secret — `openssl rand -hex 32` (unique per instance) |
| `ROOT_ADDRESS` | public base URL without trailing slash, e.g. `https://quiz-demo.example.com` |
| `MAIL_SERVER` | SMTP host — Brevo relay `smtp-relay.brevo.com` |
| `MAIL_PORT` | SMTP port — `587` (code uses `smtplib.SMTP` + `starttls`, so no 465) |
| `MAIL_ADDRESS` | From address — must be a sender verified in the Brevo account |
| `MAIL_USERNAME` | Brevo SMTP login |
| `MAIL_PASSWORD` | Brevo SMTP key |
| `SKIP_EMAIL_VERIFICATION` | `True` (current setting) — signup creates the account already verified |

SMTP credentials live in Seafile `deploy-zips/cypht/credentials/brevo.txt`
(`BREVO_SMTP_*` keys). Brevo Authorized-IP is scoped to the deploy host's
egress — test sends from that host, not from elsewhere.

## Email behavior

Outgoing mail goes through the Brevo relay (STARTTLS on 587). With
`SKIP_EMAIL_VERIFICATION=True` (current), signup never sends email and
accounts are created verified; the forgot-password flow still sends mail,
which is what the real `MAIL_*` values are for today. To turn verification
on, set `SKIP_EMAIL_VERIFICATION=False` in the instance `.env` and
`docker compose up -d` — existing accounts keep `verified=True` and keep
working; only new signups get the confirm-email mail.

## Ports

- prod proxy: `127.0.0.1:19443 -> 8080` (outside the 8000–8999 range, as
  requested; verified free on the host before binding — 8093 is the ePTW
  deploy pipeline's temporary cutover port)
- demo proxy: `127.0.0.1:8097 -> 8080`

## Images

- `frontend` — built from this repo's `frontend/` on the deploy host
- `api` / `worker` — `ghcr.io/mawoka-myblock/classquiz-backend:master`,
  pinned by digest in the compose files (re-pin on upgrade)
- `proxy` — `ghcr.io/mawoka-myblock/classquiz-caddy:master`, pinned by digest
- `redis` — valkey/alpine; `db` — postgres:14-alpine; `meilisearch` — v0.28.0

## Upgrade

1. `git -C /home/hse/src/classquiz pull`
2. re-pin the ghcr digests in both compose files if the backend changed
3. `cd <instance dir> && docker compose build frontend && docker compose up -d`

## Rollback

`git checkout <previous deploy commit>` in `/home/hse/src/classquiz`,
rebuild + `up -d` as above. Volumes are untouched (data survives; volume
names are compose-project-prefixed, e.g. `quiz-prod_data`).

## Notes

- The bundled Caddy proxy (`proxy` service) keeps the upstream path-routing
  shape: everything -> frontend:3000, `/api/*` + `/openapi.json` +
  `/socket.io/*` -> api:8000.
- `SKIP_EMAIL_VERIFICATION` and all `MAIL_*` come from the instance `.env`
  (Brevo relay — see "Email behavior"); the compose carries defaults and
  fail-fast `${VAR:?}` guards, so a missing `.env` key fails the compose
  loudly instead of baking placeholders into the container.
