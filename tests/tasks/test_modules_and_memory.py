from datetime import timedelta
from typing import Any
from uuid import uuid7

import pytest
from sqlalchemy import select

from nagiflow.modules.process import ModuleEnded
from nagiflow.operations import tasks as ops
from nagiflow.store import tables
from nagiflow.store.base import now
from nagiflow.tasks import records
from nagiflow.tasks.memory import Budget, ModeNeed, budget_of, fits, sent_with_load
from nagiflow.tasks.modules import ModuleSpec
from nagiflow.tasks.scheduler import ModuleBusy, _Candidate, pick


def candidate(
    name: str | None, graphics: int = 0, *, forced: bool = False
) -> _Candidate:
    module = None
    needs: tuple[ModeNeed, ...] = ()
    if name is not None:
        needs = (ModeNeed("only", graphics, 0),)
        module = ModuleSpec(uuid7(), name, needs, 0.0)
    return _Candidate(
        task_id=uuid7(),
        operation="start_play",
        kind="play",
        function=None if name is None else "speech_synthesis",
        project_id=None,
        module=module,
        needs=needs,
        forced=forced,
        passed_over=False,
    )


def room(graphics: int | None) -> Any:
    return lambda: Budget(graphics, None)


def test_first_task_runs_when_the_creator_placed_it() -> None:
    placed = candidate("b", 5000, forced=True)
    loaded = candidate("a", 5000)
    assert pick([placed, loaded], frozenset({"a"}), room(0), True) is placed


def test_task_whose_module_is_loaded_runs_before_an_earlier_one() -> None:
    other = candidate("b", 1000)
    loaded = candidate("a", 5000)
    assert pick([other, loaded], frozenset({"a"}), room(4000), True) is loaded


def test_no_task_runs_before_one_the_creator_placed() -> None:
    first = candidate("b", 5000)
    placed = candidate("c", 5000, forced=True)
    loaded = candidate("a", 5000)
    chosen = pick([first, placed, loaded], frozenset({"a"}), room(0), True)
    assert chosen is first


def test_task_whose_module_fits_beside_the_loaded_runs_before_one_that_does_not() -> (
    None
):
    large = candidate("b", 6000)
    small = candidate("c", 1000)
    assert pick([large, small], frozenset({"a"}), room(2000), True) is small
    # Failing that, the first.
    assert pick([large, small], frozenset({"a"}), room(500), True) is large
    assert pick([], frozenset(), room(0), False) is None


def test_fit_and_budget() -> None:
    modes = [ModeNeed("fast", 6000, 8000), ModeNeed("slow", 3000, 12000)]
    assert fits(modes, Budget(6000, 8000), others_loaded=True)
    assert fits(modes, Budget(3000, 12000), others_loaded=True)
    assert not fits(modes, Budget(5999, 11999), others_loaded=True)
    assert not fits(modes, Budget(2999, 99999), others_loaded=True)
    # Without a readable card: one module with graphics memory at a time.
    assert fits(modes, Budget(None, 8000), others_loaded=False)
    assert not fits(modes, Budget(None, 8000), others_loaded=True)
    assert fits([ModeNeed("cpu", 0, 100)], Budget(None, None), others_loaded=True)
    assert sent_with_load(modes, Budget(None, None)) == (6000, 12000)
    assert sent_with_load(modes, Budget(4000, 9000)) == (4000, 9000)


def test_budget_is_what_is_free_less_the_margin(readings: Any) -> None:
    readings.other = 1000
    readings.system = 10000
    assert budget_of(readings) == Budget(8192 - 1000 - 600, 10000 - 2048)
    readings.other = 8000
    readings.system = 1000
    assert budget_of(readings) == Budget(0, 0)
    readings.readable = False
    readings.system = None
    assert budget_of(readings) == Budget(None, None)


async def test_tasks_with_graphics_memory_run_one_at_a_time(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "speech", ("only", 2000, 1000))
    module_adder(bench.store, modules, "paint", "image", ("only", 2000, 1000))
    await bench.start(modules, readings)
    first = bench.add({"name": "a", "do": "block"}, function="speech")
    second = bench.add({"name": "b", "do": "block"}, function="image")
    beside = bench.add("c")
    await bench.until(lambda: bench.play.running("a"))
    await bench.ended(beside, "finished")
    assert bench.state(second) == "waiting"
    assert bench.scheduler.waits_for(second) is None
    assert bench.task(first).module_id == modules.by_function["speech"].id

    bench.play.gate("a").set()
    await bench.until(lambda: bench.play.running("b"))
    # Both fit on the card, so the first module stays loaded.
    assert sorted(bench.scheduler.loaded) == ["paint", "voice"]
    assert modules.stops == []
    assert modules.loads == [
        ("voice", 8192 - 600, 32768 - 2048),
        ("paint", 8192 - 2000 - 600, 32768 - 2048),
    ]
    bench.play.gate("b").set()
    await bench.ended(second, "finished")
    assert bench.scheduler.loaded["voice"].idle_since is not None
    assert ("schedule", "modules", None) in bench.sent.changed


async def test_task_whose_module_is_loaded_runs_first_until_the_other_waited_long(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "speech", ("only", 5000, 1000))
    module_adder(bench.store, modules, "paint", "image", ("only", 5000, 1000))
    await bench.start(modules, readings)
    bench.add({"name": "first", "do": "block"}, function="speech")
    await bench.until(lambda: bench.play.running("first"))
    other = bench.add("other", function="image")
    bench.add("same 1", function="speech")
    last = bench.add("same 2", function="speech")
    bench.play.gate("first").set()
    await bench.ended(last, "finished")
    await bench.ended(other, "finished")

    # With no task moved, the loaded module's work goes first.
    assert bench.play.ran == ["first", "same 1", "same 2", "other"]
    assert modules.stops == ["voice"]


async def test_task_passed_over_for_longer_than_the_limit_runs_next(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "speech", ("only", 5000, 1000))
    module_adder(bench.store, modules, "paint", "image", ("only", 5000, 1000))
    await bench.start(modules, readings, passed_over_limit=timedelta(0))
    bench.add({"name": "first", "do": "block"}, function="speech")
    await bench.until(lambda: bench.play.running("first"))
    other = bench.add("other", function="image")
    bench.add({"name": "same 1", "do": "block"}, function="speech")
    last = bench.add("same 2", function="speech")
    bench.play.gate("first").set()
    await bench.until(lambda: bench.play.running("same 1"))
    assert bench.task(other).passed_over_since is not None
    assert bench.task(other).position < bench.task(last).position
    bench.play.gate("same 1").set()
    await bench.ended(last, "finished")

    assert bench.play.ran == ["first", "same 1", "other", "same 2"]
    assert bench.task(other).passed_over_since is None


async def test_moved_task_runs_first_also_when_another_module_is_loaded(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "speech", ("only", 5000, 1000))
    module_adder(bench.store, modules, "paint", "image", ("only", 5000, 1000))
    await bench.start(modules, readings)
    bench.add({"name": "first", "do": "block"}, function="speech")
    await bench.until(lambda: bench.play.running("first"))
    same = bench.add("same", function="speech")
    other = bench.add("other", function="image")
    with bench.work() as work, work.change("move_task") as change:
        ops.move_task(change, other, "first")
    assert bench.task(other).placed_by_creator
    bench.play.gate("first").set()
    await bench.ended(same, "finished")
    await bench.ended(other, "finished")

    assert bench.play.ran == ["first", "other", "same"]


async def test_idle_modules_are_ended_longest_unused_first_until_the_next_fits(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "one", "f1", ("only", 2500, 1000))
    module_adder(bench.store, modules, "two", "f2", ("only", 2500, 1000))
    module_adder(bench.store, modules, "three", "f3", ("only", 4000, 1000))
    await bench.start(modules, readings)
    for function in ("f1", "f2"):
        await bench.ended(bench.add(function, function=function), "finished")
    assert sorted(bench.scheduler.loaded) == ["one", "two"]

    await bench.ended(bench.add("c", function="f3"), "finished")
    # 8192 - 5000 - 600 is too little for 4000; without `one` it fits.
    assert modules.stops == ["one"]
    assert sorted(bench.scheduler.loaded) == ["three", "two"]
    assert modules.loads[-1] == ("three", 8192 - 2500 - 600, 32768 - 2048)


async def test_task_fails_when_its_module_does_not_fit_with_every_other_ended(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "small", "f1", ("only", 1000, 1000))
    module_adder(bench.store, modules, "large", "f2", ("only", 5000, 1000))
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")
    # Another program takes most of the card.
    readings.other = 4000
    task = bench.add("b", "c", function="f2")
    await bench.ended(task, "failed")

    assert modules.stops == ["small"]
    assert bench.task(task).reason == records.INSUFFICIENT_MEMORY
    assert bench.states(task) == ["failed", "cancelled"]
    error = bench.subtasks(task)[0].error
    assert error["code"] == "insufficient_memory"
    assert "needs 5000 MiB of graphics memory" in error["message"]
    assert f"{8192 - 4000 - 600} MiB of graphics memory" in error["message"]
    assert bench.play.ran == ["a"]
    assert bench.scheduler.loaded == {}


async def test_system_memory_counts_like_graphics_memory(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "large", "f1", ("only", 1000, 9000))
    readings.system = 10000
    await bench.start(modules, readings)
    task = bench.add("a", function="f1")
    await bench.ended(task, "failed")
    assert bench.task(task).reason == records.INSUFFICIENT_MEMORY


async def test_module_is_loaded_in_the_way_of_running_that_fits(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(
        bench.store,
        modules,
        "voice",
        "speech",
        ("fast", 6000, 1000),
        ("slow", 3000, 1000),
    )
    readings.other = 3000
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="speech"), "finished")
    entry = bench.scheduler.loaded["voice"]
    assert (entry.mode, entry.graphics_memory, entry.budget) == ("slow", 3000, 4592)


async def test_subtask_out_of_memory_runs_once_more_with_the_others_ended(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "small", "f1", ("only", 1000, 1000))
    voice = module_adder(bench.store, modules, "voice", "f2", ("only", 3000, 1000))
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")
    task = bench.add({"name": "b", "do": "out_of_memory"}, "c", function="f2")
    await bench.ended(task, "finished")

    assert bench.play.ran == ["a", "b", "b", "c"]
    assert [row.attempts for row in bench.subtasks(task)] == [2, 1]
    assert modules.stops == ["small"]
    # The module's figure is raised to what it was given.
    given = 8192 - 1000 - 600
    assert bench.scheduler.loaded["voice"].graphics_memory == given

    def kept() -> int | None:
        with bench.work() as work:
            row = work.session.get(tables.ModuleMemory, (voice.id, "only"))
            return None if row is None else row.graphics_memory

    await bench.until(lambda: kept() == given)

    # The figure kept is the one a later fit goes by.
    readings.other = 2000
    await bench.stop()
    await bench.start(modules, readings)
    late = bench.add("d", function="f2")
    await bench.ended(late, "failed")
    assert bench.task(late).reason == records.INSUFFICIENT_MEMORY


async def test_second_out_of_memory_fails_the_subtask(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "f2", ("only", 3000, 1000))
    await bench.start(modules, readings)
    task = bench.add(
        {"name": "a", "do": "out_of_memory", "always": True}, "b", function="f2"
    )
    await bench.ended(task, "failed")
    assert bench.states(task) == ["failed", "finished"]
    assert bench.subtasks(task)[0].error == {
        "code": "out_of_memory",
        "message": "out of memory",
    }
    assert bench.subtasks(task)[0].attempts == 2


async def test_engine_failure_is_recorded_with_the_module_s_message(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "f2", ("only", 3000, 1000))
    await bench.start(modules, readings)
    task = bench.add({"name": "a", "do": "engine_fails"}, function="f2")
    await bench.ended(task, "failed")
    assert bench.subtasks(task)[0].error == {
        "code": "engine_failed",
        "message": "the engine failed: no voice",
    }


async def test_memory_a_module_takes_alone_is_kept_when_above_its_figure(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    voice = module_adder(bench.store, modules, "voice", "f1", ("only", 2000, 1000))
    modules.takes["voice"] = 3500
    readings.other = 500
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")

    def kept() -> int | None:
        with bench.work() as work:
            row = work.session.get(tables.ModuleMemory, (voice.id, "only"))
            return None if row is None else row.graphics_memory

    await bench.until(lambda: kept() == 3500)
    assert bench.scheduler.loaded["voice"].graphics_memory == 3500


async def test_memory_is_not_measured_beside_another_module(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "small", "f1", ("only", 1000, 1000))
    module_adder(bench.store, modules, "voice", "f2", ("only", 2000, 1000))
    modules.takes["voice"] = 3500
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")
    await bench.ended(bench.add("b", function="f2"), "finished")
    assert bench.scheduler.loaded["voice"].graphics_memory == 2000
    with bench.work() as work:
        assert work.session.scalars(select(tables.ModuleMemory)).all() == []


async def test_without_a_readable_card_modules_are_loaded_one_at_a_time(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(
        bench.store, modules, "voice", "f1", ("fast", 6000, 1000), ("slow", 3000, 1000)
    )
    module_adder(bench.store, modules, "paint", "f2", ("only", 2000, 1000))
    module_adder(bench.store, modules, "words", "f3", ("cpu", 0, 500))
    readings.readable = False
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")
    await bench.ended(bench.add("b", function="f3"), "finished")
    assert sorted(bench.scheduler.loaded) == ["voice", "words"]
    await bench.ended(bench.add("c", function="f2"), "finished")

    # The budget is the declared figure of the largest way of running.
    assert modules.loads == [
        ("voice", 6000, 32768 - 2048),
        ("words", 0, 32768 - 2048),
        ("paint", 2000, 32768 - 2048),
    ]
    assert modules.stops[0] == "voice"
    assert "voice" not in bench.scheduler.loaded


async def test_idle_module_is_ended_after_the_period(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "f1", ("only", 2000, 1000))
    module_adder(bench.store, modules, "paint", "f2", ("only", 2000, 1000))
    await bench.start(modules, readings)
    await bench.ended(bench.add("a", function="f1"), "finished")
    bench.add({"name": "b", "do": "block"}, function="f2")
    await bench.until(lambda: bench.play.running("b"))
    period = timedelta(minutes=10)

    await bench.scheduler._end_idle_modules(period, now() + timedelta(minutes=9))
    assert modules.stops == []
    # A module that works is kept however long ago it was loaded.
    await bench.scheduler._end_idle_modules(period, now() + timedelta(minutes=11))
    assert modules.stops == ["voice"]
    assert sorted(bench.scheduler.loaded) == ["paint"]
    assert readings.held == {"paint": 2000}

    with pytest.raises(ModuleBusy):
        await bench.scheduler.stop_module("paint")
    bench.play.gate("b").set()
    await bench.until(lambda: bench.scheduler.loaded["paint"].task_id is None)
    await bench.scheduler.stop_module("paint")
    assert bench.scheduler.loaded == {}


async def test_module_that_ends_by_itself_is_started_again_once(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "f1", ("only", 2000, 1000))
    modules.logs["voice"] = "Traceback: the engine crashed"
    await bench.start(modules, readings)
    task = bench.add({"name": "a", "do": "module_ends"}, "b", function="f1")
    await bench.ended(task, "failed")

    assert bench.states(task) == ["failed", "finished"]
    assert bench.subtasks(task)[0].error == {
        "code": "module_ended",
        "message": "the module closed its standard output\n"
        "Traceback: the engine crashed",
    }
    assert [name for name, _, _ in modules.loads] == ["voice", "voice"]

    # A module that ends again is not started a third time.
    die = {"do": "module_ends", "always": True}
    again = bench.add({"name": "c"} | die, {"name": "d"} | die, "e", function="f1")
    await bench.ended(again, "failed")
    assert bench.states(again) == ["failed", "failed", "cancelled"]
    assert bench.task(again).reason == records.MODULE_FAILED
    assert bench.scheduler.loaded == {}


async def test_task_whose_module_cannot_be_loaded_fails_with_the_reason(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    module_adder(bench.store, modules, "voice", "f1", ("only", 2000, 1000))
    modules.load_errors["voice"] = [ModuleEnded("initialize answered nothing")]
    await bench.start(modules, readings)
    task = bench.add("a", "b", function="f1")
    await bench.ended(task, "failed")
    assert bench.task(task).reason == records.MODULE_FAILED
    assert bench.subtasks(task)[0].error == {
        "code": "module_failed",
        "message": "initialize answered nothing",
    }
    assert bench.states(task) == ["failed", "cancelled"]


async def test_task_without_a_usable_module_waits_and_holds_nothing_up(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    modules.by_function["speech"] = "module_needs_setting"
    await bench.start(modules, readings)
    waiting = bench.add("a", function="speech")
    unknown = bench.add("b", function="image")
    behind = bench.add("c")
    await bench.ended(behind, "finished")
    assert bench.scheduler.waits_for(waiting) == "module_needs_setting"
    assert bench.scheduler.waits_for(unknown) == "module_missing"
    assert bench.events(waiting, "task")[-1]["reason"] == "module_needs_setting"
    assert bench.state(waiting) == "waiting"

    # Once the module can be started the task runs.
    module_adder(bench.store, modules, "voice", "speech", ("only", 2000, 1000))
    await bench.ended(waiting, "finished")
    assert bench.scheduler.waits_for(waiting) is None


async def test_task_keeps_the_module_it_first_ran_with(
    bench: Any, modules: Any, readings: Any, module_adder: Any
) -> None:
    first = module_adder(bench.store, modules, "voice", "speech", ("only", 2000, 1000))
    await bench.start(modules, readings)
    bench.play.failing.add("a")
    task = bench.add("a", function="speech")
    await bench.ended(task, "failed")
    # The default changes; the task tried again stays with its module.
    module_adder(bench.store, modules, "other", "speech", ("only", 2000, 1000))
    bench.play.failing.clear()
    with bench.work() as work, work.change("retry_task") as change:
        ops.retry_task(change, task)
    await bench.ended(task, "finished")
    assert bench.task(task).module_id == first.id
    assert [name for name, _, _ in modules.loads] == ["voice"]
