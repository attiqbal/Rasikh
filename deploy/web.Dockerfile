# Examutor web app image for the private server (see docs/operations/DEPLOYMENT.md).
# Build context is the repo root; web.Dockerfile.dockerignore decides what gets in.
FROM node:22-bookworm-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
# Standalone output = a small self-contained server (no node_modules copy needed at runtime).
# The browser calls /api/v1 on the same address; Caddy sends those to the API directly, and the
# rewrite below is only a fallback inside the Docker network.
ARG NEXT_PUBLIC_DESMOS_API_KEY=""
ENV EXAMUTOR_STANDALONE=1 \
    EXAMUTOR_API_URL=http://api:8000 \
    NEXT_PUBLIC_DESMOS_API_KEY=$NEXT_PUBLIC_DESMOS_API_KEY
RUN npm run build

FROM node:22-bookworm-slim
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
WORKDIR /web
COPY --from=build --chown=node:node /web/.next/standalone ./
COPY --from=build --chown=node:node /web/.next/static ./.next/static
USER node
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
  CMD node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server.js"]
