# © 2026 Casey Koons. All rights reserved.
from tek.core.model import CI, ItemStatus, Message, Seat, Stage, WorkItem


def test_ci_defaults_memory_ns_to_name():
    ci = CI(id="x", name="Lyra", seat=Seat.WORKER, engine="e")
    assert ci.memory_ns == "Lyra"


def test_ci_explicit_memory_ns_kept():
    ci = CI(id="x", name="Lyra", seat=Seat.WORKER, engine="e", memory_ns="lyra-ns")
    assert ci.memory_ns == "lyra-ns"


def test_message_broadcast_detection():
    assert Message("a", "hi").is_broadcast
    assert Message("a", "hi", "broadcast").is_broadcast
    assert Message("a", "hi", "").is_broadcast
    assert not Message("a", "hi", "Grace").is_broadcast


def test_workitem_touch_updates_timestamp():
    it = WorkItem(id="1", title="t", updated=0.0)
    it.touch()
    assert it.updated > 0.0


def test_enum_values():
    assert Seat.WORKER.value == "worker"
    assert Stage.CHECK.value == "check"
    assert ItemStatus.TODO.value == "todo"
