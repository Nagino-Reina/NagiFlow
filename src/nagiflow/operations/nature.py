"""What an operation declares about itself, for both entry points."""

from enum import StrEnum
from typing import Any

NATURE_MEMBER = "x-nagiflow-nature"


class Nature(StrEnum):
    READS = "reads"
    CHANGES = "changes"
    CANNOT_BE_UNDONE = "cannot_be_undone"
    SENDS_OFF_MACHINE = "sends_off_machine"


def declared(nature: Nature) -> dict[str, Any]:
    """The member that states an operation's nature in its description."""
    return {NATURE_MEMBER: nature.value}
