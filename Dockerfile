# Two stages: the Vite build of web/, then the Python image that serves it (D2).
# Base images are pinned by digest (multi-arch index); the tag is kept in a comment. To update:
# docker buildx imagetools inspect <tag> | grep -m1 Digest

# Web: Vue 3 + Vite build. The shell has no data; everything comes from the API.
# node:22-slim
FROM node:22-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e AS web
WORKDIR /web
COPY web/package.json web/package-lock.json web/.npmrc ./
# No install scripts: dependencies run no code at install time.
RUN npm ci --ignore-scripts
COPY web ./
# The placement test bundles its item bank and the CEFR test tables (record 0008/T21).
COPY data/placement /data/placement
COPY data/reference/cefr_test_mappings.csv /data/reference/cefr_test_mappings.csv
RUN npm run build

# API: FastAPI on uvicorn, serving /api and the web build with SPA fallback.
# python:3.12-slim
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
# ghcr.io/astral-sh/uv:0.13
COPY --from=ghcr.io/astral-sh/uv:0.13@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/alembic.ini ./
COPY backend/north ./north
RUN uv sync --frozen --no-dev
# Reference files the loaders read (CIP -> ISCED-F map, DHS STEM list parsed from the PDF);
# the worker runs "Download and load" from the admin without any file copied by hand.
COPY data/reference ./data/reference
COPY --from=web /web/dist ./web/dist
# Commit the image was built from (CI passes github.sha); feedback reports quote it (record 0012).
ARG GIT_SHA=
ENV NORTH_GIT_SHA=$GIT_SHA
ENV PATH="/app/.venv/bin:$PATH"
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin north \
 && mkdir -p /data/raw /data/incoming && chown -R north:north /data
USER north
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"
# The worker uses this image too: python -m north.jobs.worker (docs/design/admin-and-sync.md).
CMD ["uvicorn", "north.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
