"""Reading and checking a module's declaration file, without running the module."""

import hashlib
import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError, ValidationError

from nagiflow.modules.protocol import COMMON_PARAMETERS, SUPPORTED_VERSIONS

DECLARATION_FILE = "module.json"

_SCHEMA = json.loads(
    Path(__file__).with_name("declaration.schema.json").read_text(encoding="utf-8")
)
_VALIDATOR = Draft202012Validator(_SCHEMA)
_MAX_REPORTED_ERRORS = 5

_SETTINGS_FORMATS = FormatChecker()
_SETTINGS_FORMATS.checks("directory")(
    lambda value: not isinstance(value, str) or Path(value).is_dir()
)
_SETTINGS_FORMATS.checks("file")(
    lambda value: not isinstance(value, str) or Path(value).is_file()
)


class DeclarationError(ValueError):
    pass


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def _describe(errors: list[ValidationError]) -> str:
    parts = []
    for error in errors[:_MAX_REPORTED_ERRORS]:
        location = "/".join(str(step) for step in error.absolute_path) or "(top level)"
        parts.append(f"{location}: {error.message}")
    if len(errors) > _MAX_REPORTED_ERRORS:
        parts.append(f"and {len(errors) - _MAX_REPORTED_ERRORS} more")
    return "; ".join(parts)


@dataclass(frozen=True)
class Function:
    name: str
    common_parameters: frozenset[str]
    parameters: dict[str, Any]
    model_formats: tuple[str, ...]
    file_properties: dict[str, Any]

    @cached_property
    def _parameters_validator(self) -> Draft202012Validator:
        return Draft202012Validator(self.parameters)

    @cached_property
    def _properties_validator(self) -> Draft202012Validator:
        return Draft202012Validator(self.file_properties)

    def parameter_errors(self, parameters: object) -> str | None:
        errors = list(self._parameters_validator.iter_errors(parameters))
        return _describe(errors) if errors else None

    def property_errors(self, properties: object) -> str | None:
        errors = list(self._properties_validator.iter_errors(properties))
        return _describe(errors) if errors else None

    @property
    def examples(self) -> list[Any]:
        examples = self.parameters.get("examples", [])
        return list(examples) if isinstance(examples, list) else []


@dataclass(frozen=True)
class Mode:
    name: str
    graphics_memory: int
    system_memory: int


@dataclass(frozen=True)
class Declaration:
    folder: Path
    sha256: str
    protocol: str
    name: str
    version: str
    licence: dict[str, str]
    engine: dict[str, Any] | None
    models: tuple[dict[str, Any], ...]
    environment: str
    start: tuple[str, ...]
    functions: dict[str, Function]
    modes: tuple[Mode, ...]
    storage_environment: int
    storage_models: int
    longest_step: float
    settings: dict[str, Any] | None = None

    def settings_errors(self, values: object) -> str | None:
        if self.settings is None:
            return None if values in (None, {}) else "the module declares no settings"
        validator = Draft202012Validator(
            self.settings, format_checker=_SETTINGS_FORMATS
        )
        errors = list(validator.iter_errors({} if values is None else values))
        return _describe(errors) if errors else None


def read_declaration(folder: Path) -> Declaration:
    path = Path(folder) / DECLARATION_FILE
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise DeclarationError(f"cannot read {path}: {exc}") from exc
    try:
        content = json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
    except ValueError as exc:
        raise DeclarationError(f"{DECLARATION_FILE} is not UTF-8 JSON: {exc}") from exc
    return parse_declaration(content, Path(folder), hashlib.sha256(data).hexdigest())


def parse_declaration(content: object, folder: Path, sha256: str = "") -> Declaration:
    errors = sorted(
        _VALIDATOR.iter_errors(content), key=lambda e: list(map(str, e.path))
    )
    if errors:
        raise DeclarationError(_describe(errors))
    assert isinstance(content, dict)
    if content["protocol"] not in SUPPORTED_VERSIONS:
        raise DeclarationError(
            f"protocol version {content['protocol']} is not one this backend speaks "
            f"({', '.join(sorted(SUPPORTED_VERSIONS))})"
        )
    functions: dict[str, Function] = {}
    for item in content["functions"]:
        function = _parse_function(item)
        if function.name in functions:
            raise DeclarationError(f"function {function.name} is declared twice")
        functions[function.name] = function
    modes = tuple(
        Mode(m["name"], m["graphics_memory"], m["system_memory"])
        for m in content["modes"]
    )
    if len({mode.name for mode in modes}) != len(modes):
        raise DeclarationError("two modes have the same name")
    settings = content.get("settings")
    if settings is not None:
        try:
            Draft202012Validator.check_schema(settings)
        except SchemaError as exc:
            raise DeclarationError(
                f"settings is not a valid JSON Schema: {exc.message}"
            ) from exc
    return Declaration(
        folder=folder,
        sha256=sha256,
        protocol=content["protocol"],
        name=content["name"],
        version=content["version"],
        licence=content["licence"],
        engine=content.get("engine"),
        models=tuple(content.get("models", ())),
        environment=content["environment"]["kind"],
        start=tuple(content["start"]),
        functions=functions,
        modes=modes,
        storage_environment=content["storage"]["environment"],
        storage_models=content["storage"]["models"],
        longest_step=float(content["longest_step"]),
        settings=settings,
    )


def _parse_function(item: dict[str, Any]) -> Function:
    name = item["name"]
    known = COMMON_PARAMETERS.get(name)
    if known is None:
        raise DeclarationError(f"function {name} is not defined by the protocol")
    common = frozenset(item["common_parameters"])
    if unknown := common - known:
        raise DeclarationError(
            f"function {name}: {', '.join(sorted(unknown))} are not its common parameters"
        )
    for key in ("parameters", "file_properties"):
        try:
            Draft202012Validator.check_schema(item[key])
        except SchemaError as exc:
            raise DeclarationError(
                f"function {name}: {key} is not a valid JSON Schema: {exc.message}"
            ) from exc
    function = Function(
        name=name,
        common_parameters=common,
        parameters=item["parameters"],
        model_formats=tuple(item["model_formats"]),
        file_properties=item["file_properties"],
    )
    declared = item["parameters"].get("properties", {})
    if missing := common - set(declared):
        raise DeclarationError(
            f"function {name}: the parameter schema lacks {', '.join(sorted(missing))}"
        )
    for index, example in enumerate(function.examples):
        if problem := function.parameter_errors(example):
            raise DeclarationError(
                f"function {name}: example {index} does not match its schema: {problem}"
            )
    return function
