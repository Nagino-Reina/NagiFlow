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
        "list_projects": ("get", "/api/projects"),
        "create_project": ("post", "/api/projects"),
        "get_project": ("get", "/api/projects/{id}"),
        "update_project": ("patch", "/api/projects/{id}"),
        "delete_project": ("delete", "/api/projects/{id}"),
        "restore_project": ("post", "/api/projects/{id}/restore"),
        "list_characters": ("get", "/api/characters"),
        "create_character": ("post", "/api/characters"),
        "get_character": ("get", "/api/characters/{id}"),
        "update_character": ("patch", "/api/characters/{id}"),
        "delete_character": ("delete", "/api/characters/{id}"),
        "restore_character": ("post", "/api/characters/{id}/restore"),
        "list_groups": ("get", "/api/groups"),
        "create_group": ("post", "/api/groups"),
        "update_group": ("patch", "/api/groups/{id}"),
        "delete_group": ("delete", "/api/groups/{id}"),
        "get_undo_state": ("get", "/api/undo-state"),
        "list_actions": ("get", "/api/actions"),
        "undo_action": ("post", "/api/actions/{id}/undo"),
        "redo_action": ("post", "/api/actions/{id}/redo"),
        "list_removed_items": ("get", "/api/removed-items"),
        "get_settings": ("get", "/api/settings"),
        "update_settings": ("patch", "/api/settings"),
    }
