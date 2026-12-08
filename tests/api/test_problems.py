from fastapi import APIRouter
from pydantic import BaseModel, Field
from starlette.testclient import TestClient

from nagiflow.api.app import create_app
from nagiflow.api.problems import PROBLEM_JSON, ProblemError

router = APIRouter()


class NewThing(BaseModel):
    name: str = Field(min_length=1)
    size: int


@router.post("/api/things")
async def create_thing(body: NewThing) -> NewThing:
    return body


@router.get("/api/things/{thing_id}")
async def get_thing(thing_id: str) -> NewThing:
    raise ProblemError(
        404, "thing_not_found", "Thing not found", f"No thing {thing_id}"
    )


@router.post("/api/things/{thing_id}/break")
async def break_thing(thing_id: str) -> None:
    raise RuntimeError("secret text of the failure")


def client(**kwargs: object) -> TestClient:
    app = create_app(interface_folder=None, more_routers=[router])
    return TestClient(app, base_url="http://127.0.0.1", **kwargs)


def test_error_raised_by_an_operation() -> None:
    answer = client().get("/api/things/7")
    assert answer.status_code == 404
    assert answer.headers["content-type"] == PROBLEM_JSON
    assert answer.json() == {
        "type": "about:blank",
        "title": "Thing not found",
        "status": 404,
        "detail": "No thing 7",
        "code": "thing_not_found",
    }


def test_unknown_path_under_api_even_for_a_page_request() -> None:
    answer = client().get("/api/nothing/here", headers={"accept": "text/html"})
    assert answer.status_code == 404
    assert answer.headers["content-type"] == PROBLEM_JSON
    assert answer.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "code": "http_error",
    }


def test_method_the_path_does_not_take() -> None:
    answer = client().delete("/api/about")
    assert answer.status_code == 405
    assert answer.headers["content-type"] == PROBLEM_JSON
    assert answer.json()["code"] == "http_error"


def test_request_that_fails_validation() -> None:
    answer = client().post("/api/things", json={"name": "", "size": "big"})
    assert answer.status_code == 422
    assert answer.headers["content-type"] == PROBLEM_JSON
    body = answer.json()
    assert body["code"] == "invalid_request"
    assert {error["pointer"] for error in body["errors"]} == {"#/name", "#/size"}
    assert all(error["detail"] for error in body["errors"])


def test_exception_nothing_handled() -> None:
    answer = client(raise_server_exceptions=False).post("/api/things/7/break")
    assert answer.status_code == 500
    assert answer.headers["content-type"] == PROBLEM_JSON
    assert answer.json() == {
        "type": "about:blank",
        "title": "The backend failed",
        "status": 500,
        "code": "internal_error",
    }


def test_request_naming_another_host_is_refused() -> None:
    app = create_app(interface_folder=None)
    assert (
        TestClient(app, base_url="http://localhost").get("/api/about").status_code
        == 200
    )
    answer = TestClient(app, base_url="http://attacker.example").get("/api/about")
    assert answer.status_code == 400


def test_about() -> None:
    answer = client().get("/api/about")
    assert answer.status_code == 200
    assert answer.json()["name"] == "NagiFlow"
    assert answer.json()["version"]
