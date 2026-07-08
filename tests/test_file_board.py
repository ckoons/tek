# © 2026 Casey Koons. All rights reserved.
from tek.adapters.board.file_board import FileBoard
from tek.core.model import CI, ItemStatus, Seat, Stage, WorkItem


def _ci(name="Scout"):
    return CI(id=name.lower(), name=name, seat=Seat.WORKER, engine="e")


def test_add_and_persist(tmp_path):
    p = tmp_path / "board.json"
    FileBoard(p).add(WorkItem(id="1", title="first", assignee="Scout", stage=Stage.WORK))
    assert p.exists()
    reloaded = FileBoard(p)
    assert len(reloaded.items()) == 1
    assert reloaded.items()[0].title == "first"


def test_next_item_skips_done_and_blocked(tmp_path):
    b = FileBoard(tmp_path / "b.json")
    b.add(WorkItem(id="1", title="done", assignee="Scout", status=ItemStatus.DONE))
    b.add(WorkItem(id="2", title="blocked", assignee="Scout", status=ItemStatus.BLOCKED))
    b.add(WorkItem(id="3", title="mine", assignee="Scout"))
    b.add(WorkItem(id="4", title="theirs", assignee="Aria"))
    assert b.next_item(_ci("Scout")).id == "3"


def test_next_item_unassigned_is_available(tmp_path):
    b = FileBoard(tmp_path / "b.json")
    b.add(WorkItem(id="1", title="open", assignee=""))
    assert b.next_item(_ci("Anyone")).id == "1"


def test_update_roundtrip(tmp_path):
    p = tmp_path / "b.json"
    b = FileBoard(p)
    it = WorkItem(id="1", title="x", assignee="Scout")
    b.add(it)
    it.status = ItemStatus.DONE
    b.update(it)
    assert FileBoard(p).items()[0].status == ItemStatus.DONE
