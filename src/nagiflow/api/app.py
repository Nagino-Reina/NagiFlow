"""The application of the HTTP API."""

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from nagiflow.api import (
    about,
    actions,
    assets,
    characters,
    events,
    groups,
    projects,
    tasks,
    uploads,
)
from nagiflow.api.events import EventSender
from nagiflow.api.problems import DEFAULT_RESPONSE, install_problems
from nagiflow.operations.housekeeping import CHECK_EVERY, clear_leftovers, run_checks
from nagiflow.store.startup import open_store
from nagiflow.tasks.scheduler import Scheduler

logger = logging.getLogger(__name__)

INTERFACE_FOLDER = Path(__file__).resolve().parent.parent / "interface"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


def operation_name(route: APIRoute) -> str:
    return route.name


async def unknown_api_path(path: str) -> None:
    raise StarletteHTTPException(status_code=404)


def create_app(
    interface_folder: Path | None = INTERFACE_FOLDER,
    more_routers: Sequence[APIRouter] = (),
    data_folder: Path | None = None,
) -> FastAPI:
    """Without a data folder the application opens no database, which is
    enough to describe the operations."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        sender = app.state.event_sender
        sender.bind(asyncio.get_running_loop())
        checks = None
        if data_folder is not None:
            try:
                store = open_store(data_folder)
                clear_leftovers(store)
                run_checks(store)
            except Exception:
                logger.exception("The backend could not start")
                raise
            app.state.store = store

            async def check_at_intervals() -> None:
                while True:
                    await asyncio.sleep(CHECK_EVERY.total_seconds())
                    try:
                        await run_in_threadpool(run_checks, store, sender)
                    except Exception:
                        logger.exception("The check of removed content failed")

            checks = asyncio.create_task(check_at_intervals())
            await app.state.scheduler.start(store, sender)
        try:
            yield
        finally:
            if checks is not None:
                checks.cancel()
            if app.state.store is not None:
                await app.state.scheduler.stop()
                app.state.store.close()
                app.state.store = None

    app = FastAPI(
        title="NagiFlow",
        lifespan=lifespan,
        openapi_url="/api/openapi.json",
        docs_url=None,
        redoc_url=None,
        generate_unique_id_function=operation_name,
        responses=DEFAULT_RESPONSE,
        telemetry={"auto_configure": False},
    )
    app.state.event_sender = EventSender()
    app.state.store = None
    # Its modules, its readings and the routines of the kinds of work are
    # set on it before the application starts.
    app.state.scheduler = Scheduler()
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS, www_redirect=False
    )
    install_problems(app)

    for router in (
        about.router,
        events.router,
        projects.router,
        characters.router,
        groups.router,
        uploads.router,
        assets.router,
        actions.router,
        tasks.router,
        *more_routers,
    ):
        app.include_router(router)

    # Registered after every operation, so that it answers only what none
    # matched. Without it a browser opening such a path gets the interface.
    app.add_api_route(
        "/api/{path:path}",
        unknown_api_path,
        methods=["GET"],
        include_in_schema=False,
    )
    if interface_folder is not None and interface_folder.is_dir():
        app.frontend("/", directory=interface_folder, fallback="index.html")
    return app
