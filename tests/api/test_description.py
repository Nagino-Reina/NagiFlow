from pathlib import Path

from nagiflow.api.export_openapi import describe, render

COMMITTED = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"


def test_committed_description_is_the_one_the_application_writes() -> None:
    assert COMMITTED.read_text(encoding="utf-8") == render(describe()), (
        "run `npm run api` in frontend/ and commit the result"
    )


def test_every_operation_id_is_the_name_of_its_function() -> None:
    operations = {
        operation["operationId"]: (method, path)
        for path, methods in describe()["paths"].items()
        for method, operation in methods.items()
    }
    assert operations == {
        "get_about": ("get", "/api/about"),
        "follow_events": ("get", "/api/events"),
    }
