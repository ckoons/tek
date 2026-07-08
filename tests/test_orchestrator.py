# © 2026 Casey Koons. All rights reserved.
"""The crown jewel: the whole team loop, tested with in-memory fakes."""
import pytest
from fakes import FakeBoard, FakeBus, FakeEngine, FakeMemory

from tek.core.model import CI, ItemStatus, Message, Seat, Stage, Status, WorkItem


def _item(assignee="Scout", iid="1"):
    return WorkItem(id=iid, title="do a thing", detail="details", assignee=assignee, stage=Stage.WORK)


def test_step_no_work_returns_none(build, worker):
    orch, team, logs = build([worker])
    assert orch.step(worker) is None
    assert team.engines["fake"].calls == []


def test_step_runs_engine_and_files(build, worker):
    board = FakeBoard([_item()])
    eng = FakeEngine(reply="did it")
    orch, team, logs = build([worker], engine=eng, board=board)
    result = orch.step(worker)
    assert result is not None and result.ok
    assert eng.calls[0].item.id == "1"                 # engine saw the item
    assert team.memory.remembered[0][1] == "did it"    # output remembered
    assert board.updated and board.updated[0].status == ItemStatus.DONE


def test_step_delivers_inbox_to_engine(build, worker):
    bus = FakeBus()
    bus.deliver("Scout", Message(sender="Keeper", content="check this"))
    eng = FakeEngine()
    orch, team, logs = build([worker], engine=eng, bus=bus)
    orch.step(worker)
    ctx = eng.calls[0]
    assert ctx.inbox and ctx.inbox[0].sender == "Keeper"
    assert "check this" in ctx.task


def test_step_sends_outgoing_messages(build, worker):
    out = [Message(sender="Scout", content="done", recipients="Aria")]
    eng = FakeEngine(outgoing=out)
    bus = FakeBus()
    orch, team, logs = build([worker], engine=eng, bus=bus, board=FakeBoard([_item()]))
    orch.step(worker)
    assert ("Scout", "done", "Aria") in bus.sent


def test_step_survives_memory_failure(build, worker):
    mem = FakeMemory(raise_on_load=True)
    eng = FakeEngine()
    orch, team, logs = build([worker], engine=eng, memory=mem, board=FakeBoard([_item()]))
    result = orch.step(worker)
    assert result is not None and result.ok          # ran despite memory down
    assert eng.calls[0].instructions == ""           # reduced context
    assert any("memory.load_identity failed" in m for m in logs)  # loud, not silent


def test_step_survives_bus_failure(build, worker):
    bus = FakeBus(raise_on_hear=True)
    orch, team, logs = build([worker], bus=bus, board=FakeBoard([_item()]))
    result = orch.step(worker)
    assert result is not None
    assert any("bus.hear failed" in m for m in logs)


def test_failed_turn_blocks_item(build, worker):
    board = FakeBoard([_item()])
    orch, team, logs = build([worker], engine=FakeEngine(fail=True), board=board)
    orch.step(worker)
    assert board.updated[0].status == ItemStatus.BLOCKED


def test_run_drains_board(build, worker):
    items = [WorkItem(id=str(i), title=f"t{i}", assignee="Scout", stage=Stage.WORK) for i in range(3)]
    board = FakeBoard(items)
    orch, team, logs = build([worker], board=board)
    orch.wake(worker)
    steps = orch.run()
    assert steps == 3
    assert all(it.status == ItemStatus.DONE for it in board.items())


def test_run_respects_max_steps(build, worker):
    items = [WorkItem(id=str(i), title=f"t{i}", assignee="Scout", stage=Stage.WORK) for i in range(5)]
    orch, team, logs = build([worker], board=FakeBoard(items))
    orch.wake(worker)
    assert orch.run(max_steps=2) == 2


def test_run_skips_asleep_cis(build, worker):
    orch, team, logs = build([worker], board=FakeBoard([_item()]))
    # worker never woken -> ASLEEP -> skipped
    assert orch.run() == 0


def test_engine_for_unwired_raises(build):
    ghost = CI(id="g", name="Ghost", seat=Seat.WORKER, engine="missing")
    orch, team, logs = build([ghost])
    with pytest.raises(KeyError):
        team.engine_for(ghost)


def test_wake_and_sundown_lifecycle(build, worker):
    orch, team, logs = build([worker])
    orch.wake(worker)
    assert worker.status == Status.AVAILABLE
    orch.sundown_all()
    assert worker.status == Status.ASLEEP
    assert team.memory.sundowns[0][0] == "Scout"
