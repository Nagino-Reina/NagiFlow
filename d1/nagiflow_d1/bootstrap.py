"""Explicit curated technology selection; no runtime plugin discovery/imports."""

from pathlib import Path

from .adapters.mlt.backend import MltBackend
from .contracts.errors import CommandError
from .modules import ModuleRegistry


def configure_media(modules: ModuleRegistry, native: Path):
    binding = modules.register(MltBackend(native))
    modules.probe(binding)
    try:
        modules.enable(binding)
    except CommandError:
        pass  # Optional unavailable media remains discoverable; basic data is usable.
