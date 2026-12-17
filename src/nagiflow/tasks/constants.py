"""The fixed values of the scheduler."""

from dataclasses import dataclass
from datetime import timedelta

GRAPHICS_MEMORY_MARGIN = 600  # MiB
SYSTEM_MEMORY_MARGIN = 2048  # MiB
FREED_MEMORY_WAIT = 5.0  # seconds
FREED_MEMORY_READ_EVERY = 0.25  # seconds
PASSED_OVER_LIMIT = timedelta(minutes=10)
TASKS_WITHOUT_GRAPHICS_MEMORY = 2
FAILURES_IN_A_ROW = 3
CANCEL_MARGIN = 10.0  # seconds
STEP_EVENT_EVERY = 0.5  # seconds
PROGRESS_EVENTS_KEPT = timedelta(hours=1)

# How often the scheduler looks at the queue when nothing woke it.
LOOK_EVERY = 1.0  # seconds
# The share of an ended module's memory the card has to show as free before
# the wait for it ends.
FREED_SHARE = 0.75
# How long a routine that needs no module is given to stop after a
# cancellation, beyond the time allowed to a module.
ROUTINE_STOP_MARGIN = 1.0  # seconds


@dataclass(frozen=True)
class Timings:
    """The times the scheduler works by, which a test shortens."""

    look_every: float = LOOK_EVERY
    freed_memory_wait: float = FREED_MEMORY_WAIT
    freed_memory_read_every: float = FREED_MEMORY_READ_EVERY
    passed_over_limit: timedelta = PASSED_OVER_LIMIT
    cancel_margin: float = CANCEL_MARGIN
    step_event_every: float = STEP_EVENT_EVERY
    progress_events_kept: timedelta = PROGRESS_EVENTS_KEPT
