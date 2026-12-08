"""The application of the HTTP API."""

from collections.abc import Sequence
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from nagiflow.api import about, events
from nagiflow.api.events import EventSender
from nagiflow.api.problems import DEFAULT_RESPONSE, install_problems

INTERFACE_FOLDER = Path(__file__).resolve().parent.parent / "interface"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


def operation_name(route: APIRoute) -> str:
    return route.name


async def unknown_api_path(path: str) -> None:
    raise StarletteHTTPException(status_code=404)


def create_app(
    interface_folder: Path | None = INTERFACE_FOLDER,
    more_routers: Sequence[APIRouter] = (),
) -> FastAPI:
    app = FastAPI(
        title="NagiFlow",
        openapi_url="/api/openapi.json",
        docs_url=None,
        redoc_url=None,
        generate_unique_id_function=operation_name,
        responses=DEFAULT_RESPONSE,
        telemetry={"auto_configure": False},
    )
    app.state.event_sender = EventSender()
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS, www_redirect=False
    )
    install_problems(app)

    for router in (about.router, events.router, *more_routers):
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
