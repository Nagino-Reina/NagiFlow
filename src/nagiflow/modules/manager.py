"""Finding installed modules, choosing the module for a step, and running them."""

import enum
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nagiflow.modules import environment
from nagiflow.modules.declaration import (
    DECLARATION_FILE,
    Declaration,
    DeclarationError,
    read_declaration,
)
from nagiflow.modules.process import ModuleProcess


class SettingsError(ValueError):
    pass


@dataclass(frozen=True)
class UnusableModule:
    folder: Path
    reason: str


class ChoiceReason(enum.StrEnum):
    ONLY_CANDIDATE = "only_candidate"
    PROJECT_DEFAULT = "project_default"
    TOOL_DEFAULT = "tool_default"
    ASK_CREATOR = "ask_creator"
    NO_CANDIDATE = "no_candidate"
    RECORDED = "recorded"
    RECORDED_MISSING = "recorded_missing"


@dataclass(frozen=True)
class Choice:
    reason: ChoiceReason
    module: Declaration | None
    candidates: tuple[Declaration, ...]


class ModuleManager:
    def __init__(self, roots: Iterable[Path]) -> None:
        self._roots = tuple(Path(root) for root in roots)
        self.modules: dict[str, Declaration] = {}
        self.unusable: list[UnusableModule] = []
        self.running: dict[str, ModuleProcess] = {}

    def scan(self) -> None:
        """Read every module folder under the roots; a module whose declaration
        fails, or whose name another folder also declares, is listed as unusable."""
        found: dict[str, list[Declaration]] = {}
        unusable: list[UnusableModule] = []
        for root in self._roots:
            if not root.is_dir():
                continue
            for folder in sorted(path for path in root.iterdir() if path.is_dir()):
                if not (folder / DECLARATION_FILE).is_file():
                    continue
                try:
                    declaration = read_declaration(folder)
                except DeclarationError as exc:
                    unusable.append(UnusableModule(folder, str(exc)))
                    continue
                found.setdefault(declaration.name, []).append(declaration)
        modules: dict[str, Declaration] = {}
        for name, declarations in found.items():
            if len(declarations) == 1:
                modules[name] = declarations[0]
                continue
            for declaration in declarations:
                others = ", ".join(
                    str(other.folder)
                    for other in declarations
                    if other is not declaration
                )
                unusable.append(
                    UnusableModule(
                        declaration.folder,
                        f"the name {name} is also declared in {others}",
                    )
                )
        self.modules = modules
        self.unusable = unusable

    def candidates(
        self, function: str, model_format: str | None = None
    ) -> tuple[Declaration, ...]:
        """Modules that provide the function and load the format; with no format,
        every module that provides the function."""
        return tuple(
            declaration
            for name, declaration in sorted(self.modules.items())
            if function in declaration.functions
            and (
                model_format is None
                or model_format in declaration.functions[function].model_formats
            )
        )

    def choose(
        self,
        function: str,
        model_format: str | None = None,
        *,
        project_default: str | None = None,
        tool_default: str | None = None,
        recorded: str | None = None,
    ) -> Choice:
        candidates = self.candidates(function, model_format)
        if recorded is not None:
            match = next((c for c in candidates if c.name == recorded), None)
            if match is not None:
                return Choice(ChoiceReason.RECORDED, match, candidates)
            return Choice(ChoiceReason.RECORDED_MISSING, None, candidates)
        if not candidates:
            return Choice(ChoiceReason.NO_CANDIDATE, None, candidates)
        if len(candidates) == 1:
            return Choice(ChoiceReason.ONLY_CANDIDATE, candidates[0], candidates)
        for default, reason in (
            (project_default, ChoiceReason.PROJECT_DEFAULT),
            (tool_default, ChoiceReason.TOOL_DEFAULT),
        ):
            match = next((c for c in candidates if c.name == default), None)
            if match is not None:
                return Choice(reason, match, candidates)
        return Choice(ChoiceReason.ASK_CREATOR, None, candidates)

    def build_environment(self, name: str, *, offline: bool = False) -> Path:
        declaration = self.modules[name]
        if declaration.environment != "uv":
            raise ValueError(f"module {name} names an existing interpreter")
        return environment.build(declaration.folder, offline=offline)

    def interpreter(self, name: str, configured: Path | None = None) -> Path:
        """The interpreter that runs a module: its uv environment's, or the one
        the creator named when installing a module of kind interpreter."""
        declaration = self.modules[name]
        if declaration.environment == "uv":
            return environment.interpreter(declaration.folder)
        if configured is None:
            raise ValueError(f"module {name} needs the path of an existing interpreter")
        return configured

    async def start(
        self,
        name: str,
        log_folder: Path,
        *,
        interpreter: Path | None = None,
        settings: dict[str, Any] | None = None,
        **options: Any,
    ) -> ModuleProcess:
        """Start and initialize a module, or return it if it is already running.

        A module whose settings do not match its declaration is not started."""
        running = self.running.get(name)
        if running is not None and running.ended is None:
            return running
        if problem := self.modules[name].settings_errors(settings):
            raise SettingsError(f"module {name}: settings: {problem}")
        process = await ModuleProcess.start(
            self.modules[name],
            self.interpreter(name, interpreter),
            Path(log_folder) / f"{name}.log",
            **options,
        )
        self.running[name] = process
        await process.initialize(settings=settings)
        return process

    async def stop(self, name: str) -> None:
        process = self.running.pop(name, None)
        if process is not None:
            await process.shutdown()

    async def stop_all(self) -> None:
        for name in list(self.running):
            await self.stop(name)
