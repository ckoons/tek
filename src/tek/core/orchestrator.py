# © 2026 Casey Koons. All rights reserved.
"""tek.core.orchestrator — the team loop.

Hosts CIs, wakes them, routes work and messages, runs turns through the Engine
port, and keeps continuity. Casey-interruptible by construction: every loop
checks a stop condition and paces one step at a time, so a human can always
take the wheel.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable

from .model import CI, ItemStatus, Stage, Status, TurnContext, TurnResult
from .ports import Board, Bus, Engine, Memory


@dataclass
class Team:
    """The roster plus the wired-in adapters. The orchestrator's whole world."""

    roster: list[CI]
    engines: dict[str, Engine]
    bus: Bus
    memory: Memory
    board: Board

    def ci(self, name: str) -> "CI | None":
        return next((c for c in self.roster if c.name == name), None)

    def engine_for(self, ci: CI) -> Engine:
        if ci.engine not in self.engines:
            raise KeyError(f"CI {ci.name!r} needs engine {ci.engine!r}, which is not wired")
        return self.engines[ci.engine]


class Orchestrator:
    def __init__(self, team: Team, log: Callable[[str], None] = print) -> None:
        self.team = team
        self.log = log
        self._stop = threading.Event()

    # -- lifecycle ---------------------------------------------------------
    def wake(self, ci: CI) -> None:
        """Bring a CI online: touch its memory, mark it available."""
        try:
            self.team.memory.load_identity(ci)
        except Exception as e:  # noqa: BLE001 - loud, not fatal
            self.log(f"[warn] {ci.name}: memory unavailable at wake ({e})")
        ci.status = Status.AVAILABLE
        self.log(f"woke {ci.name} ({ci.seat.value}) on engine={ci.engine} model={ci.model or '-'}")

    def wake_all(self) -> None:
        for ci in self.team.roster:
            self.wake(ci)

    def sundown_all(self) -> None:
        for ci in self.team.roster:
            try:
                self.team.memory.sundown(ci, f"{ci.name} sundown (auto)")
            except Exception as e:  # noqa: BLE001
                self.log(f"[warn] {ci.name}: sundown failed ({e})")
            ci.status = Status.ASLEEP

    # -- one unit of work --------------------------------------------------
    def step(self, ci: CI) -> "TurnResult | None":
        """Run a single turn for one CI: pick work, gather inbox + identity,
        run the engine, file the result. Returns None if there's nothing to do."""
        try:
            item = self.team.board.next_item(ci)
        except Exception as e:  # noqa: BLE001
            self.log(f"[warn] board.next_item failed for {ci.name}: {e}")
            item = None
        try:
            inbox = self.team.bus.hear(ci.name)
        except Exception as e:  # noqa: BLE001
            self.log(f"[warn] bus.hear failed for {ci.name}: {e}")
            inbox = []

        if item is None and not inbox:
            return None

        ci.status = Status.WORKING
        try:
            identity = self.team.memory.load_identity(ci)
        except Exception as e:  # noqa: BLE001 - loud about memory, but keep working
            self.log(f"[warn] {ci.name}: memory.load_identity failed ({e}); reduced context")
            identity = ""

        task = self._compose_task(ci, item, inbox)
        ctx = TurnContext(ci=ci, instructions=identity, task=task, inbox=inbox, item=item)
        result = self.team.engine_for(ci).run_turn(ctx)

        self._file(ci, item, result)
        ci.status = Status.AVAILABLE
        return result

    def run(self, max_steps: "int | None" = None, stop: "threading.Event | None" = None) -> int:
        """Round-robin the roster, one step each, until stopped or drained.
        Deliberately simple and interruptible; parallelism is a later refinement."""
        stop = stop or self._stop
        steps = 0
        idle_rounds = 0
        while not stop.is_set():
            did_work = False
            for ci in self.team.roster:
                if stop.is_set():
                    break
                if ci.status in (Status.ASLEEP, Status.AWAY):
                    continue
                result = self.step(ci)
                if result is not None:
                    did_work = True
                    steps += 1
                    if max_steps and steps >= max_steps:
                        return steps
            idle_rounds = 0 if did_work else idle_rounds + 1
            if idle_rounds >= 2:  # nothing to do across two full passes
                self.log("board drained; nothing left to do")
                return steps
        return steps

    def stop(self) -> None:
        self._stop.set()

    # -- helpers -----------------------------------------------------------
    def _compose_task(self, ci, item, inbox) -> str:
        parts = []
        if inbox:
            parts.append("Messages for you:\n" + "\n".join(f"- {m.sender}: {m.content}" for m in inbox))
        if item is not None:
            parts.append(f"Work item [{item.id}] ({item.stage.value}): {item.title}\n{item.detail}".rstrip())
        if not parts:
            parts.append("No queued work; check in with the team.")
        return "\n\n".join(parts)

    def _file(self, ci, item, result: TurnResult) -> None:
        for m in result.outgoing:
            try:
                self.team.bus.say(m.sender or ci.name, m.content, m.recipients)
            except Exception as e:  # noqa: BLE001
                self.log(f"[warn] bus.say failed for {ci.name}: {e}")
        if result.output:
            try:
                self.team.memory.remember(ci, result.output, context="turn")
            except Exception as e:  # noqa: BLE001
                self.log(f"[warn] memory.remember failed for {ci.name}: {e}")
        if item is not None:
            # Skeleton: one successful turn completes an item. Phase 2 replaces
            # this with the plan -> work -> check pipeline (checker != worker).
            if result.ok:
                item.stage = Stage.DONE
                item.status = ItemStatus.DONE
            else:
                item.status = ItemStatus.BLOCKED
            item.touch()
            try:
                self.team.board.update(item)
            except Exception as e:  # noqa: BLE001
                self.log(f"[warn] board.update failed for {ci.name}: {e}")
        status = "ok" if result.ok else f"ERROR: {result.error}"
        self.log(f"{ci.name} turn -> {status} ({len(result.output)} chars)")
