from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import func, select

from nagiflow.api.problems import ProblemError
from nagiflow.operations import tasks as ops
from nagiflow.operations.settings import SettingsUpdate, update_settings
from nagiflow.store import tables
from nagiflow.store.base import now
from nagiflow.tasks import records


def asset_names(bench: Any) -> list[str]:
    with bench.work() as work:
        return sorted(work.session.scalars(select(tables.Asset.name)))


def pause(bench: Any, paused: bool) -> None:
    with bench.work() as work, work.change("update_settings") as change:
        update_settings(change, bench.store, SettingsUpdate(queue_paused=paused))
    if bench.scheduler is not None:
        bench.scheduler.wake()


async def test_subtasks_run_in_order_and_each_end_is_reported(bench: Any) -> None:
    await bench.start()
    task = bench.add("a", "b", "c")
    await bench.ended(task, "finished")

    assert bench.play.ran == ["a", "b", "c"]
    subtasks = bench.subtasks(task)
    assert [row.state for row in subtasks] == ["finished"] * 3
    assert [row.attempts for row in subtasks] == [1, 1, 1]
    # The asset of each result was recorded with the end of its subtask.
    with bench.work() as work:
        names = [work.session.get(tables.Asset, row.asset_id).name for row in subtasks]
    assert names == ["a", "b", "c"]
    row = bench.task(task)
    assert row.started_at is not None and row.ended_at is not None

    events = bench.events(task, "task")
    assert [(e["state"], e["done"], e["failed"], e["total"]) for e in events] == [
        ("waiting", 0, 0, 3),
        ("running", 0, 0, 3),
        ("running", 1, 0, 3),
        ("running", 2, 0, 3),
        ("running", 3, 0, 3),
        ("finished", 3, 0, 3),
    ]
    # A result is announced as a change under the operation of its task.
    assert ("start_play", "actions", None) not in bench.sent.changed


async def test_failed_subtask_does_not_stop_the_others_and_retry_runs_it_alone(
    bench: Any,
) -> None:
    await bench.start()
    bench.play.failing.add("b")
    task = bench.add("a", "b", "c")
    await bench.ended(task, "failed")

    assert bench.states(task) == ["finished", "failed", "finished"]
    failed = bench.subtasks(task)[1]
    assert failed.error == {"code": "bad_input", "message": "b cannot be done"}
    assert failed.asset_id is None
    # The reason reaches the browser with the event of the subtask's end.
    reported = [e for e in bench.events(task, "task") if "error" in e]
    assert [e["error"] for e in reported] == [failed.error]
    assert bench.events(task, "task")[-1] == {
        "state": "failed",
        "done": 2,
        "failed": 1,
        "total": 3,
        "reason": None,
    }

    bench.play.failing.clear()
    with bench.work() as work, work.change("retry_task") as change:
        ops.retry_task(change, task)
    bench.scheduler.wake()
    await bench.ended(task, "finished")
    assert bench.play.ran == ["a", "b", "c", "b"]
    assert bench.subtasks(task)[1].attempts == 2
    assert bench.subtasks(task)[1].error is None


async def test_failures_in_a_row_stop_the_task(bench: Any) -> None:
    await bench.start()
    task = bench.add("a", *({"name": name, "do": "fail"} for name in "bcde"), "f", "g")
    await bench.ended(task, "failed")

    assert bench.states(task) == [
        "finished",
        "failed",
        "failed",
        "failed",
        "cancelled",
        "cancelled",
        "cancelled",
    ]
    assert bench.task(task).reason == records.FAILURES_IN_A_ROW
    assert bench.play.ran == ["a", "b", "c", "d"]

    # Tried again, what failed and what was not run are run.
    with bench.work() as work, work.change("retry_task") as change:
        ops.retry_task(change, task)
    assert bench.states(task) == ["finished"] + ["waiting"] * 6
    assert bench.task(task).reason is None


async def test_a_success_between_failures_starts_the_count_again(bench: Any) -> None:
    await bench.start()
    fail = {"do": "fail"}
    task = bench.add(
        {"name": "a"} | fail,
        {"name": "b"} | fail,
        "c",
        {"name": "d"} | fail,
        {"name": "e"} | fail,
        "f",
    )
    await bench.ended(task, "failed")
    assert bench.states(task).count("failed") == 4
    assert bench.task(task).reason is None


async def test_waiting_task_is_cancelled_at_once(bench: Any) -> None:
    task = bench.add("a", "b")
    with bench.work() as work, work.change("cancel_task") as change:
        assert ops.cancel_task(change, task) is False
    assert bench.state(task) == "cancelled"
    assert bench.states(task) == ["cancelled", "cancelled"]
    assert bench.task(task).ended_at is not None

    await bench.start()
    other = bench.add("c")
    await bench.ended(other, "finished")
    assert bench.play.ran == ["c"]
    with (
        pytest.raises(ProblemError, match="task_ended"),
        bench.work() as work,
        work.change("cancel_task") as change,
    ):
        ops.cancel_task(change, task)


async def test_running_task_is_cancelled_and_keeps_what_it_finished(
    bench: Any,
) -> None:
    await bench.start()
    task = bench.add("a", {"name": "b", "do": "block"}, "c")
    await bench.until(lambda: bench.play.running("b"))

    with bench.work() as work, work.change("cancel_task") as change:
        assert ops.cancel_task(change, task) is True
    bench.scheduler.cancel(task)
    await bench.ended(task, "cancelled")
    assert bench.states(task) == ["finished", "cancelled", "cancelled"]
    assert bench.task(task).reason is None
    assert asset_names(bench) == ["a"]
    assert bench.play.ran == ["a", "b"]

    # Tried again, it continues with what was not finished.
    bench.play.gate("b").set()
    with bench.work() as work, work.change("retry_task") as change:
        ops.retry_task(change, task)
    await bench.ended(task, "finished")
    assert bench.play.ran == ["a", "b", "b", "c"]


async def test_result_that_arrives_after_a_cancellation_is_kept(bench: Any) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "finish_late"}, "b")
    await bench.until(lambda: bench.play.running("a"))
    bench.scheduler.cancel(task)
    await bench.until(lambda: bench.scheduler._running[task].cancel.is_set())
    bench.play.gate("a").set()

    await bench.ended(task, "cancelled")
    assert bench.states(task) == ["finished", "cancelled"]
    assert asset_names(bench) == ["a"]


async def test_routine_that_does_not_stop_is_abandoned(bench: Any) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "deaf"})
    await bench.until(lambda: bench.play.ran == ["a"])
    bench.scheduler.cancel(task)
    await bench.ended(task, "cancelled")
    assert bench.states(task) == ["cancelled"]


async def test_task_cancelled_during_its_last_subtask_that_finishes_is_finished(
    bench: Any,
) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "finish_late"})
    await bench.until(lambda: bench.play.running("a"))
    bench.scheduler.cancel(task)
    await bench.until(lambda: bench.scheduler._running[task].cancel.is_set())
    bench.play.gate("a").set()
    await bench.ended(task, "finished")


async def test_restart_continues_without_doing_a_subtask_twice(bench: Any) -> None:
    await bench.start()
    task = bench.add("a", {"name": "b", "do": "block"}, "c")
    waiting = bench.add("d")
    await bench.until(lambda: bench.play.running("b"))
    # Both run beside each other, since neither needs graphics memory.
    await bench.ended(waiting, "finished")

    # The backend ends while the second subtask runs.
    await bench.stop()
    assert bench.state(task) == "running"
    assert bench.states(task) == ["finished", "running", "waiting"]

    bench.play.gate("b").set()
    await bench.start()
    await bench.ended(task, "finished")
    assert sorted(bench.play.ran) == ["a", "b", "b", "c", "d"]
    assert bench.play.ran[-2:] == ["b", "c"]
    assert [row.attempts for row in bench.subtasks(task)] == [1, 2, 1]
    assert asset_names(bench) == ["a", "b", "c", "d"]


async def test_start_finds_a_running_task_waiting_and_drops_old_events(
    bench: Any,
) -> None:
    await bench.start()
    task = bench.add("a", {"name": "b", "do": "block"})
    done = bench.add("z")
    await bench.until(lambda: bench.play.running("b"))
    await bench.ended(done, "finished")
    await bench.stop()

    pause(bench, True)
    await bench.start()
    assert bench.state(task) == "waiting"
    assert bench.states(task) == ["finished", "waiting"]
    with bench.work() as work:
        kept = set(work.session.scalars(select(tables.ProgressEvent.task_id)))
    # The events of the task that ended before the start are deleted.
    assert kept == {task}


async def test_result_that_cannot_be_recorded_fails_its_subtask(bench: Any) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "bad_record"}, "b")
    await bench.ended(task, "failed")
    assert bench.states(task) == ["failed", "finished"]
    assert bench.subtasks(task)[0].error["code"] == "internal_error"
    # Nothing of the failed result was kept.
    assert asset_names(bench) == ["b"]


async def test_full_disk_is_reported_as_insufficient_storage(bench: Any) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "disk_full"})
    await bench.ended(task, "failed")
    assert bench.subtasks(task)[0].error["code"] == "insufficient_storage"


async def test_task_of_a_kind_without_a_routine_fails(bench: Any) -> None:
    await bench.start()
    task = bench.add("a", "b", kind="unheard_of")
    await bench.ended(task, "failed")
    assert bench.task(task).reason == records.UNKNOWN_KIND
    assert bench.states(task) == ["failed", "cancelled"]
    assert bench.subtasks(task)[0].error["code"] == records.UNKNOWN_KIND


async def test_two_tasks_without_graphics_memory_run_at_once_and_no_third(
    bench: Any,
) -> None:
    await bench.start()
    tasks = [bench.add({"name": name, "do": "block"}) for name in "abc"]
    await bench.until(lambda: bench.play.running("b"))
    assert [bench.state(task) for task in tasks] == ["running", "running", "waiting"]

    bench.play.gate("a").set()
    await bench.until(lambda: bench.play.running("c"))
    for name in "bc":
        bench.play.gate(name).set()
    for task in tasks:
        await bench.ended(task, "finished")


async def test_paused_queue_starts_nothing_and_lets_a_running_subtask_finish(
    bench: Any,
) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "block"}, "b")
    await bench.until(lambda: bench.play.running("a"))
    pause(bench, True)
    other = bench.add("c")
    bench.play.gate("a").set()

    await bench.until(lambda: bench.states(task) == ["finished", "waiting"])
    await bench.until(lambda: bench.scheduler.waits_for(other) == "queue_paused")
    assert bench.events(other, "task")[-1]["reason"] == "queue_paused"
    assert bench.play.ran == ["a"]

    # The pause is a setting, so it holds after the backend starts again.
    await bench.stop()
    await bench.start()
    await bench.until(lambda: bench.scheduler.waits_for(other) == "queue_paused")
    assert bench.scheduler.waits_for(task) == "queue_paused"
    assert bench.play.ran == ["a"]
    assert bench.state(task) == "waiting"

    pause(bench, False)
    await bench.ended(task, "finished")
    await bench.ended(other, "finished")
    assert sorted(bench.play.ran) == ["a", "b", "c"]
    assert bench.scheduler.waits_for(other) is None


async def test_task_waits_for_another_and_is_cancelled_when_that_one_fails(
    bench: Any,
) -> None:
    await bench.start()
    first = bench.add({"name": "a", "do": "block"})
    second = bench.add("b", depends_on=[first])
    third = bench.add("c", depends_on=[second])
    await bench.until(lambda: bench.scheduler.waits_for(second) == "other_task")
    assert bench.events(second, "task")[-1]["reason"] == "other_task"
    await bench.until(lambda: bench.play.running("a"))
    assert bench.play.ran == ["a"]

    bench.play.failing.add("a")
    bench.play.gate("a").set()
    await bench.ended(first, "failed")
    await bench.ended(second, "cancelled")
    await bench.ended(third, "cancelled")
    assert bench.task(second).reason == records.OTHER_TASK_FAILED
    assert bench.task(third).reason == records.OTHER_TASK_CANCELLED
    assert bench.states(second) == ["cancelled"]
    assert bench.play.ran == ["a"]


async def test_task_runs_once_the_task_it_waits_for_has_finished(bench: Any) -> None:
    await bench.start()
    first = bench.add({"name": "a", "do": "block"})
    second = bench.add("b", depends_on=[first])
    await bench.until(lambda: bench.scheduler.waits_for(second) == "other_task")
    bench.play.gate("a").set()
    await bench.ended(second, "finished")
    assert bench.play.ran == ["a", "b"]


async def test_tasks_of_a_removed_project_are_cancelled(bench: Any) -> None:
    with bench.work() as work, work.change("create_project") as change:
        project = tables.Project(name="A book")
        change.session.add(project)
        change.session.flush()
        project_id = project.id
    await bench.start()
    running = bench.add({"name": "a", "do": "block"}, "b", project_id=project_id)
    blocker = bench.add({"name": "x", "do": "block"})
    waiting = bench.add("c", project_id=project_id)
    await bench.until(lambda: bench.play.running("a") and bench.play.running("x"))

    with bench.work() as work, work.change("delete_project") as change:
        change.session.get(tables.Project, project_id).removed_at = now()
    await bench.ended(running, "cancelled")
    await bench.ended(waiting, "cancelled")
    assert bench.task(running).reason == records.PROJECT_REMOVED
    assert bench.task(waiting).reason == records.PROJECT_REMOVED
    assert bench.states(running) == ["cancelled", "cancelled"]
    bench.play.gate("x").set()
    await bench.ended(blocker, "finished")


async def test_step_and_log_events_of_a_subtask_come_before_its_end(
    bench: Any,
) -> None:
    await bench.start()
    task = bench.add({"name": "a", "do": "steps"})
    await bench.ended(task, "finished")

    with bench.sent.lock:
        sent = [data for _, data in bench.sent.progress]
    kinds = [(data["kind"], data["payload"]) for data in sent]
    subtask = str(bench.subtasks(task)[0].id)
    assert all(data["subtask_id"] == subtask for data in sent[2:-1])
    step = {"ordinal": 1, "total": 3, "section": None, "sections": None}
    assert kinds[2:-2] == [
        ("log", {"text": "step 1"}),
        ("step", step | {"progress": 1}),
        ("log", {"text": "step 2"}),
        ("step", step | {"progress": 2}),
        ("log", {"text": "step 3"}),
        ("step", step | {"progress": 3}),
        ("log", {"text": "done"}),
    ]
    assert kinds[-2][0] == "task" and kinds[-2][1]["done"] == 1


async def test_steps_inside_the_interval_are_not_sent(bench: Any) -> None:
    await bench.start(step_event_every=60.0)
    task = bench.add({"name": "a", "do": "steps"})
    await bench.ended(task, "finished")
    assert [e["progress"] for e in bench.events(task, "step")] == [1]
    assert len(bench.events(task, "log")) == 4


async def test_events_of_a_task_go_once_it_has_ended_long_enough(bench: Any) -> None:
    await bench.start(progress_events_kept=timedelta(0))
    task = bench.add("a")
    await bench.ended(task, "finished")

    def left() -> int:
        with bench.work() as work:
            return work.session.scalar(
                select(func.count()).select_from(tables.ProgressEvent)
            )

    await bench.until(lambda: left() == 0)
    # An identifier is not given a second time.
    before = max(number for number, _ in bench.sent.progress)
    bench.add("b")
    await bench.until(lambda: bench.sent.progress[-1][0] > before)
