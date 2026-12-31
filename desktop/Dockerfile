# Vayu Desktop Web Command Center — Production Container
# Builds strict TypeScript + Vite bundle and serves via unprivileged nginx.

FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN --mount=type=secret,id=ca,target=/run/secrets/ca.pem \
    if [ -f /run/secrets/ca.pem ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca.pem; fi && npm ci

COPY index.html orb.html tsconfig.json vite.config.ts ./
COPY src ./src
COPY public ./public

ARG VITE_VAYU_ENGINE_URL=http://127.0.0.1:8420
ENV VITE_VAYU_ENGINE_URL=${VITE_VAYU_ENGINE_URL}

RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime

COPY --chmod=0644 nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder --chown=101:101 /app/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -Y off -qO- http://127.0.0.1:8080/healthz >/dev/null || exit 1
