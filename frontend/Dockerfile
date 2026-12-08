# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
# SPDX-License-Identifier: MPL-2.0

FROM node:24-trixie AS builder
WORKDIR /usr/src/app
ENV CI=true
ARG VITE_CAPTCHA_ENABLED=false
ARG VITE_HCAPTCHA=
ARG VITE_RECAPTCHA=
ARG VITE_REGISTRATION_DISABLED=false
ENV VITE_CAPTCHA_ENABLED=${VITE_CAPTCHA_ENABLED} \
    VITE_HCAPTCHA=${VITE_HCAPTCHA} \
    VITE_RECAPTCHA=${VITE_RECAPTCHA} \
    VITE_REGISTRATION_DISABLED=${VITE_REGISTRATION_DISABLED}

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN corepack enable && corepack prepare pnpm@11.6 --activate && pnpm install --frozen-lockfile --ignore-scripts
COPY . .
RUN pnpm run build

FROM node:24-trixie-slim
WORKDIR /app
ENV HOST=0.0.0.0 PORT=3000 NODE_ENV=production
COPY --from=builder --chown=node:node /usr/src/app/package.json ./
COPY --from=builder --chown=node:node /usr/src/app/build ./
COPY --from=builder --chown=node:node /usr/src/app/node_modules ./node_modules
USER node
EXPOSE 3000
CMD ["node", "index.js"]
