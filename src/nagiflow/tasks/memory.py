"""Graphics memory and system memory: the readings the scheduler takes and
the rules by which a module is given a budget."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from nagiflow.tasks.constants import GRAPHICS_MEMORY_MARGIN, SYSTEM_MEMORY_MARGIN


class MemoryReadings(Protocol):
    """The figures of the computer the scheduler needs, in MiB. A figure
    that cannot be read is None."""

    def graphics_free(self) -> int | None:
        """The free graphics memory of the whole card."""
        ...

    def graphics_used(self) -> int | None:
        """The graphics memory in use on the whole card, by any program."""
        ...

    def system_available(self) -> int | None:
        """The system memory a new process can take."""
        ...


class NoReadings:
    """The readings of a computer whose figures cannot be read."""

    def graphics_free(self) -> int | None:
        return None

    def graphics_used(self) -> int | None:
        return None

    def system_available(self) -> int | None:
        return None


@dataclass(frozen=True)
class ModeNeed:
    """What one way of running a module needs: the figure measured on this
    computer where there is one, the declared figure otherwise."""

    name: str
    graphics_memory: int
    system_memory: int


@dataclass(frozen=True)
class Budget:
    """The memory a module may take. None for a figure that is not limited
    because it could not be read."""

    graphics_memory: int | None
    system_memory: int | None

    def describe(self) -> str:
        graphics = (
            "the graphics card could not be read"
            if self.graphics_memory is None
            else f"{self.graphics_memory} MiB of graphics memory"
        )
        if self.system_memory is None:
            return f"{graphics} was free beyond the margin"
        return (
            f"{graphics} and {self.system_memory} MiB of system memory"
            " were free beyond the margins"
        )


def budget_of(readings: MemoryReadings) -> Budget:
    """The room there is: what is free, less the margin."""
    graphics = readings.graphics_free()
    system = readings.system_available()
    return Budget(
        None if graphics is None else max(0, graphics - GRAPHICS_MEMORY_MARGIN),
        None if system is None else max(0, system - SYSTEM_MEMORY_MARGIN),
    )


def uses_graphics_memory(modes: Sequence[ModeNeed]) -> bool:
    return any(mode.graphics_memory > 0 for mode in modes)


def fits(modes: Sequence[ModeNeed], budget: Budget, *, others_loaded: bool) -> bool:
    """Whether one of the ways of running needs no more than the budget.

    Without a readable card, modules that use graphics memory are loaded
    one at a time: such a module fits only when no other is loaded."""
    for mode in modes:
        if budget.graphics_memory is None:
            graphics = mode.graphics_memory == 0 or not others_loaded
        else:
            graphics = mode.graphics_memory <= budget.graphics_memory
        system = (
            budget.system_memory is None or mode.system_memory <= budget.system_memory
        )
        if graphics and system:
            return True
    return False


def smallest_need(modes: Sequence[ModeNeed]) -> ModeNeed:
    return min(modes, key=lambda mode: (mode.graphics_memory, mode.system_memory))


def sent_with_load(modes: Sequence[ModeNeed], budget: Budget) -> tuple[int, int]:
    """The budget as `load` carries it. A figure that could not be read is
    replaced by the largest any way of running needs."""
    graphics = budget.graphics_memory
    if graphics is None:
        graphics = max(mode.graphics_memory for mode in modes)
    system = budget.system_memory
    if system is None:
        system = max(mode.system_memory for mode in modes)
    return graphics, system
