import pytest

from nagiflow.modules.declaration import DeclarationError, read_declaration


def speech_function(**changes):
    function = {
        "name": "speech_synthesis",
        "common_parameters": ["text"],
        "parameters": {"type": "object", "properties": {"text": {"type": "string"}}},
        "model_formats": [],
        "file_properties": {"type": "object"},
    }
    function.update(changes)
    return [function]


def test_the_test_module_declaration_is_read(tone_folder):
    declaration = read_declaration(tone_folder)
    assert declaration.name == "tone"
    assert [mode.name for mode in declaration.modes] == ["fast", "small"]
    function = declaration.functions["speech_synthesis"]
    assert function.common_parameters == {"text", "language", "speed", "seed"}
    assert function.parameter_errors(function.examples[0]) is None
    assert function.parameter_errors({"text": ""}) is not None
    assert len(declaration.sha256) == 64


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"remove": ("modes",)}, "'modes' is a required property"),
        ({"protocol": "2025-01-01"}, "not one this backend speaks"),
        ({"name": "Tone"}, "name"),
        ({"functions": speech_function(name="unknown_function")}, "not defined"),
        (
            {"functions": speech_function(common_parameters=["text", "colour"])},
            "colour are not its common parameters",
        ),
        (
            {"functions": speech_function(parameters={"type": "nope"})},
            "not a valid JSON Schema",
        ),
        (
            {"functions": speech_function(common_parameters=["text", "model"])},
            "lacks model",
        ),
        (
            {
                "functions": speech_function(
                    parameters={
                        "type": "object",
                        "properties": {"text": {"type": "string"}},
                        "examples": [{"text": 1}],
                    }
                )
            },
            "example 0",
        ),
        (
            {
                "modes": [
                    {"name": "a", "graphics_memory": 0, "system_memory": 0},
                    {"name": "a", "graphics_memory": 1, "system_memory": 1},
                ]
            },
            "same name",
        ),
        (
            {
                "settings": {
                    "type": "object",
                    "properties": {"engine_folder": {"type": "nope"}},
                }
            },
            "settings is not a valid JSON Schema",
        ),
    ],
)
def test_a_faulty_declaration_is_refused_with_its_reason(
    write_declaration, changes, expected
):
    folder = write_declaration(**changes)
    with pytest.raises(DeclarationError, match=expected):
        read_declaration(folder)


def test_a_declaration_with_a_byte_order_mark_is_refused(write_declaration):
    folder = write_declaration()
    path = folder / "module.json"
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    with pytest.raises(DeclarationError, match="not UTF-8 JSON"):
        read_declaration(folder)
