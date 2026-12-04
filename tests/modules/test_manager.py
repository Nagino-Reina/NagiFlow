import pytest

from nagiflow.modules.manager import ChoiceReason, ModuleManager


def speech_module(write_declaration, name, formats):
    return write_declaration(
        f"modules/{name}",
        name=name,
        functions=[
            {
                "name": "speech_synthesis",
                "common_parameters": ["text", "model"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "model": {"type": "string"},
                    },
                },
                "model_formats": formats,
                "file_properties": {"type": "object"},
            }
        ],
    )


@pytest.fixture
def manager(write_declaration, tmp_path):
    speech_module(write_declaration, "alpha", ["gpt-sovits-v2"])
    speech_module(write_declaration, "beta", ["gpt-sovits-v2", "voxcpm2"])
    speech_module(write_declaration, "gamma", ["cosyvoice-2"])
    manager = ModuleManager([tmp_path / "modules"])
    manager.scan()
    return manager


def test_scan_lists_faulty_and_duplicate_modules_as_unusable(
    write_declaration, tmp_path
):
    write_declaration("root/good", name="good")
    write_declaration("root/faulty", name="Faulty")
    write_declaration("root/first", name="twice")
    write_declaration("root/second", name="twice")
    (tmp_path / "root" / "not-a-module").mkdir()
    manager = ModuleManager([tmp_path / "root", tmp_path / "missing"])
    manager.scan()
    assert list(manager.modules) == ["good"]
    reasons = {unusable.folder.name: unusable.reason for unusable in manager.unusable}
    assert set(reasons) == {"faulty", "first", "second"}
    assert "also declared in" in reasons["first"]


@pytest.mark.parametrize(
    ("model_format", "defaults", "reason", "chosen"),
    [
        ("cosyvoice-2", {}, ChoiceReason.ONLY_CANDIDATE, "gamma"),
        ("gpt-sovits-v2", {}, ChoiceReason.ASK_CREATOR, None),
        (
            "gpt-sovits-v2",
            {"project_default": "beta"},
            ChoiceReason.PROJECT_DEFAULT,
            "beta",
        ),
        (
            "gpt-sovits-v2",
            {"project_default": "beta", "tool_default": "alpha"},
            ChoiceReason.PROJECT_DEFAULT,
            "beta",
        ),
        (
            "gpt-sovits-v2",
            {"project_default": "gamma", "tool_default": "alpha"},
            ChoiceReason.TOOL_DEFAULT,
            "alpha",
        ),
        (None, {"tool_default": "gamma"}, ChoiceReason.TOOL_DEFAULT, "gamma"),
        ("fish-speech-1", {"tool_default": "alpha"}, ChoiceReason.NO_CANDIDATE, None),
        ("gpt-sovits-v2", {"recorded": "alpha"}, ChoiceReason.RECORDED, "alpha"),
        ("gpt-sovits-v2", {"recorded": "delta"}, ChoiceReason.RECORDED_MISSING, None),
    ],
)
def test_the_model_format_and_the_defaults_choose_the_module(
    manager, model_format, defaults, reason, chosen
):
    choice = manager.choose("speech_synthesis", model_format, **defaults)
    assert choice.reason == reason
    assert (choice.module.name if choice.module else None) == chosen


def test_a_missing_recorded_module_offers_the_modules_of_the_same_format(manager):
    choice = manager.choose("speech_synthesis", "gpt-sovits-v2", recorded="delta")
    assert [candidate.name for candidate in choice.candidates] == ["alpha", "beta"]


async def test_start_reuses_a_running_module_and_stop_ends_it(tone_folder, tmp_path):
    manager = ModuleManager([tone_folder.parent])
    manager.scan()
    first = await manager.start("tone", tmp_path / "logs")
    assert await manager.start("tone", tmp_path / "logs") is first
    await manager.stop_all()
    assert first.ended is not None
    assert manager.running == {}
