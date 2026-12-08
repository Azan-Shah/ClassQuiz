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
| `SECRET_KEY` | app secret — `openssl rand -hex 32` |
| `ROOT_ADDRESS` | public base URL without trailing slash, e.g. `https://quiz-demo.example.com` |

No SMTP is configured; `SKIP_EMAIL_VERIFICATION=True` is baked into both
composes. Registration is open — network-level geo-blocking is the only
access control (by design).

## Ports

- prod proxy: `127.0.0.1:8093 -> 8080`
- demo proxy: `127.0.0.1:8097 -> 8080`

Note: host port 8093 is also the ePTW deploy pipeline's temporary cutover
port. While quiz-prod is running, an ePTW prod deploy must use a different
temp port (or quiz-prod must be stopped first).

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
- Email settings stay at the upstream placeholder defaults because email
  verification is skipped.
