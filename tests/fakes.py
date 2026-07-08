# © 2026 Casey Koons. All rights reserved.
"""In-memory fake adapters — the reason the spine is easy to test.

Because the orchestrator depends only on the ports, these fakes let us test the
entire team loop with no network, no models, no files — deterministically.
"""
from __future__ import annotations

from tek.core.model import ItemStatus, TurnResult
from tek.core.ports import Board, Bus, Engine, Memory


class FakeEngine(Engine):
    name = "fake"

    def __init__(self, reply: str = "ok", outgoing=None, fail: bool = False) -> None:
        self.reply = reply
        self.outgoing = outgoing or []
        self.fail = fail
        self.calls: list = []

    def run_turn(self, ctx):
        self.calls.append(ctx)
        if self.fail:
            return TurnResult(ci=ctx.ci.name, output="", ok=False, error="boom")
        return TurnResult(ci=ctx.ci.name, output=self.reply, ok=True, outgoing=list(self.outgoing))


class FakeBus(Bus):
    def __init__(self, raise_on_hear: bool = False) -> None:
        self.sent: list = []
        self.queues: dict = {}
        self.raise_on_hear = raise_on_hear

    def say(self, sender, content, recipients="broadcast"):
        self.sent.append((sender, content, recipients))

    def hear(self, ci):
        if self.raise_on_hear:
            raise RuntimeError("bus down")
        return self.queues.pop(ci, [])

    def who(self):
        return list(self.queues.keys())

    def deliver(self, ci, message):
        self.queues.setdefault(ci, []).append(message)


class FakeMemory(Memory):
    def __init__(self, identity: str = "IDENTITY", raise_on_load: bool = False) -> None:
        self.identity = identity
        self.raise_on_load = raise_on_load
        self.remembered: list = []
        self.sundowns: list = []

    def load_identity(self, ci):
        if self.raise_on_load:
            raise RuntimeError("memory down")
        return self.identity

    def remember(self, ci, content, context=""):
        self.remembered.append((ci.name, content, context))

    def recall(self, ci, topic):
        return ""

    def sundown(self, ci, text):
        self.sundowns.append((ci.name, text))


class FakeBoard(Board):
    def __init__(self, items=None) -> None:
        self._items = list(items or [])
        self.updated: list = []

    def next_item(self, ci):
        for it in self._items:
            if it.status in (ItemStatus.DONE, ItemStatus.BLOCKED):
                continue
            if it.assignee in ("", ci.name):
                return it
        return None

    def items(self):
        return list(self._items)

    def update(self, item):
        self.updated.append(item)
