# © 2026 Casey Koons. All rights reserved.
"""KatraBus / KatraMemory unit tests — arg mapping, with a stub client."""
from tek.adapters.bus.katra_bus import KatraBus
from tek.adapters.memory.katra_memory import KatraMemory
from tek.core.model import CI, Seat


class StubClient:
    def __init__(self, reply=""):
        self.reply = reply
        self.calls = []

    def call(self, tool, arguments):
        self.calls.append((tool, arguments))
        if isinstance(self.reply, dict):
            return self.reply.get(tool, "")
        return self.reply

    def ping(self):
        return True


def _ci(name="Scout"):
    return CI(id=name.lower(), name=name, seat=Seat.WORKER, engine="e")


def test_bus_say_broadcast_omits_recipients():
    c = StubClient()
    KatraBus(c).say("Scout", "hello")
    tool, args = c.calls[0]
    assert tool == "katra_say"
    assert args == {"message": "hello", "ci_name": "Scout"}


def test_bus_say_direct_includes_recipients():
    c = StubClient()
    KatraBus(c).say("Scout", "hi", "Aria")
    assert c.calls[0][1]["recipients"] == "Aria"


def test_bus_hear_empty_returns_no_messages():
    c = StubClient(reply="No new messages from other CIs")
    assert KatraBus(c).hear("Scout") == []


def test_bus_hear_wraps_batch_text():
    c = StubClient(reply="[1] From Keeper: check this")
    msgs = KatraBus(c).hear("Scout")
    assert len(msgs) == 1 and "Keeper" in msgs[0].content


def test_memory_load_identity_uses_whoami_and_recent():
    c = StubClient(reply={"katra_whoami": "I am Scout", "katra_recent": "recent stuff"})
    text = KatraMemory(c).load_identity(_ci())
    tools = [t for t, _ in c.calls]
    assert "katra_whoami" in tools and "katra_recent" in tools
    assert "I am Scout" in text and "recent stuff" in text


def test_memory_remember_maps_args():
    c = StubClient()
    KatraMemory(c).remember(_ci(), "a fact", context="turn")
    tool, args = c.calls[0]
    assert tool == "katra_remember"
    assert args == {"content": "a fact", "ci_name": "Scout", "context": "turn"}


def test_memory_sundown_is_remember_with_context():
    c = StubClient()
    KatraMemory(c).sundown(_ci(), "eod note")
    tool, args = c.calls[0]
    assert tool == "katra_remember" and args["context"] == "sundown"
