"""Application factory. ``uvicorn copilot_api.main:app`` serves the API and, when built, the web app."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sql_copilot.logs import configure_logging
from sql_copilot.version import app_version

from .errors import AppError, install_error_handlers
from .messages import NOT_FOUND
from .request_context import RequestContextMiddleware
from .routes import ask, catalog, health
from .services import Services, build_services
from .settings import ApiSettings

TITLE = "copilot-api"
API_PREFIXES = ("api/", "health")


class RouteNotFoundError(AppError):
    status_code = 404
    code = NOT_FOUND


def mount_web(app: FastAPI, dist: Path) -> None:
    index = dist / "index.html"
    if not index.exists():
        return
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    root = dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str) -> FileResponse:
        if path.startswith(API_PREFIXES):
            raise RouteNotFoundError()
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and root in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)


def create_app(settings: ApiSettings | None = None, services: Services | None = None) -> FastAPI:
    chosen = settings or ApiSettings.from_env()
    configure_logging(chosen.service)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if app.state.services is None:
            app.state.services = build_services(chosen)
        yield

    app = FastAPI(title=TITLE, version=app_version(), lifespan=lifespan)
    app.state.services = services
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    app.include_router(health.router)
    app.include_router(ask.router)
    app.include_router(catalog.router)
    mount_web(app, chosen.web_dist)
    return app


app = create_app()
