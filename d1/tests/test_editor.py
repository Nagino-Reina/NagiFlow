from copy import deepcopy

from PySide6.QtCore import QCoreApplication

from nagiflow_d1.core import Store
from nagiflow_d1.editor import Editor
from media_fixtures import SolidBackend
from test_modules import call, configured, prepare


def test_studio_conflict_preserves_external_content_and_local_history(tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    source = tmp_path / "source.ppm"
    source.write_bytes(b"fixed")
    store = Store(tmp_path / "workspace", [tmp_path], configured(SolidBackend()))
    try:
        context, _ = prepare(store, source)

        def invoke(operation, arguments=None, **extra):
            return call(
                store, operation, arguments, project_id=context["project_id"], **extra
            )

        editor = Editor(store.workspace, invoke, lambda summary: None)
        changed = deepcopy(editor.composition)
        changed["layers"][0]["opacity"] = 0.75
        assert (
            call(
                store,
                "composition.set",
                {"composition": changed},
                idempotency_key="external",
                **context,
            )["status"]
            == "ok"
        )
        editor.apply("", 25)
        assert editor.error and "revision_conflict" in editor.message
        assert not editor.history
        assert editor.composition["layers"][0]["opacity"] == 1
        current = call(store, "project.summary", project_id=context["project_id"])[
            "result"
        ]
        assert current["composition"]["layers"][0]["opacity"] == 0.75
        assert app is not None
    finally:
        store.close()
