# RASP educational lab — multi-stage build.
# Stage 1 builds the React SPA; stage 2 runs Django/Channels via Daphne and
# serves the built SPA with WhiteNoise.

# ---- Stage 1: build the frontend ----
FROM node:20-slim AS frontend
WORKDIR /fe
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build   # -> /fe/dist (assets referenced under /static/)

# ---- Stage 2: backend ----
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local \
    # autobahn (pulled in by daphne) has no py3.14 wheel and otherwise tries to
    # compile a C extension; build it as pure-Python so no gcc is needed.
    AUTOBAHN_USE_NVX=0

RUN pip install --no-cache-dir uv

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Application code.
COPY . .

# Bring in the built SPA and collect static files for WhiteNoise.
COPY --from=frontend /fe/dist ./frontend_dist
RUN python manage.py collectstatic --noinput

EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]