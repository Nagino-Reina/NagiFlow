"""Errors of the HTTP API as problem details (RFC 9457)."""

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_JSON = "application/problem+json"


class FieldError(BaseModel):
    pointer: str
    detail: str


class ModuleFailure(BaseModel):
    code: str
    message: str


class Problem(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    code: str
    errors: list[FieldError] | None = None
    module_error: ModuleFailure | None = None


class ProblemError(Exception):
    """Raised by an operation to answer with an error."""

    def __init__(
        self,
        status: int,
        code: str,
        title: str,
        detail: str | None = None,
        module_error: ModuleFailure | None = None,
    ) -> None:
        super().__init__(f"{code}: {detail or title}")
        self.problem = Problem(
            title=title,
            status=status,
            detail=detail,
            code=code,
            module_error=module_error,
        )


DEFAULT_RESPONSE: dict[int | str, dict[str, Any]] = {
    "default": {"model": Problem, "description": "An error"}
}


def problem_response(
    problem: Problem, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        problem.model_dump(exclude_none=True),
        status_code=problem.status,
        media_type=PROBLEM_JSON,
        headers=headers,
    )


def json_pointer(location: tuple[Any, ...]) -> str:
    parts = [str(part).replace("~", "~0").replace("/", "~1") for part in location]
    return "#/" + "/".join(parts)


async def on_problem(request: Request, exc: ProblemError) -> JSONResponse:
    return problem_response(exc.problem)


async def on_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    title = HTTPStatus(exc.status_code).phrase
    detail = exc.detail if exc.detail != title else None
    return problem_response(
        Problem(title=title, status=exc.status_code, detail=detail, code="http_error"),
        headers=dict(exc.headers) if exc.headers else None,
    )


async def on_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
    # The first part of a location names where the value was sent (body, query,
    # path, header); the pointer addresses the member inside it.
    errors = [
        FieldError(pointer=json_pointer(error["loc"][1:]), detail=error["msg"])
        for error in exc.errors()
    ]
    return problem_response(
        Problem(
            title="The request is not valid",
            status=422,
            code="invalid_request",
            errors=errors,
        )
    )


async def on_unhandled(request: Request, exc: Exception) -> JSONResponse:
    return problem_response(
        Problem(title="The backend failed", status=500, code="internal_error")
    )


def install_problems(app: FastAPI) -> None:
    app.add_exception_handler(ProblemError, on_problem)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, on_http)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, on_validation)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, on_unhandled)

    generate = app.openapi

    def openapi() -> dict[str, Any]:
        # FastAPI files a declared response model under application/json, but
        # errors are sent as application/problem+json.
        if app.openapi_schema is None:
            schema = generate()
            for path in schema.get("paths", {}).values():
                for operation in path.values():
                    default = operation.get("responses", {}).get("default")
                    if default is not None:
                        default["content"] = {
                            PROBLEM_JSON: {
                                "schema": {"$ref": "#/components/schemas/Problem"}
                            }
                        }
        assert app.openapi_schema is not None
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]
