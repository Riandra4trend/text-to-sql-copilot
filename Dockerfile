# One image serves the API and the built web app, with the synthetic warehouse seeded at build time.
# The prototype's own tooling never starts it; `npm run compose:check` only validates the compose file.

FROM node:24-slim AS web
WORKDIR /repo
COPY package.json ./
COPY web/package.json web/package-lock.json ./web/
RUN npm --prefix web ci --no-audit --no-fund
COPY web ./web
RUN npm --prefix web run build

FROM python:3.12-slim AS app
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    APP_ENV=production \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LLM_PROVIDER=scripted
WORKDIR /repo
RUN pip install --no-cache-dir uv==0.12.23
COPY pyproject.toml uv.lock .python-version package.json ./
COPY warehouse ./warehouse
COPY copilot ./copilot
COPY api ./api
RUN uv sync --frozen --no-dev
COPY semantic ./semantic
COPY demo ./demo
COPY eval ./eval
COPY docs/results ./docs/results
COPY --from=web /repo/web/dist ./web/dist
RUN /repo/.venv/bin/copilot-seed --out /repo/data/warehouse.duckdb \
    && useradd --create-home copilot \
    && chown -R copilot /repo/data
USER copilot
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["/repo/.venv/bin/uvicorn", "copilot_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
