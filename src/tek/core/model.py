# © 2026 Casey Koons. All rights reserved.
"""tek.core.model — the domain vocabulary of a CI team.

Plain, owned data types. Nothing here imports an adapter, an engine, or an
external library. This is the language the whole system speaks; adapters
translate the outside world into these types at the boundary.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class Seat(str, Enum):
    """A CI's role on the team. Seats are first-class: the orchestrator routes
    work and reviews by seat, not by name."""

    WORKER = "worker"            # does the work (Grace, Lyra, Elie)
    AUDITOR = "auditor"          # holds internal consistency (Keeper)
    REFEREE = "referee"          # outside cold-read, post-landing (Cal)
    COORDINATOR = "coordinator"  # dispatch + chief-of-staff (Aria)


class Status(str, Enum):
    ASLEEP = "asleep"            # not woken this session
    AVAILABLE = "available"      # awake, idle, ready for work
    WORKING = "working"          # mid-turn
    AWAY = "away"                # temporarily out
    BLOCKED = "blocked"          # waiting on a dependency


class Stage(str, Enum):
    """The plan -> work -> check pipeline every work item flows through."""

    PLAN = "plan"
    WORK = "work"
    CHECK = "check"
    DONE = "done"


class ItemStatus(str, Enum):
    TODO = "todo"
    DOING = "doing"
    BLOCKED = "blocked"
    DONE = "done"


def _now() -> float:
    return time.time()


@dataclass
class CI:
    """A companion intelligence: an (identity + memory + engine) triple.

    Identity and memory persist across sessions via katra; the engine is
    today's muscle and is swappable without disturbing who the CI is.
    """

    id: str
    name: str
    seat: Seat
    engine: str                 # name of the engine adapter that runs this CI
    model: str = ""             # model id for that engine (e.g. "opus", "llama3.1")
    memory_ns: str = ""         # katra namespace / persona name (defaults to name)
    status: Status = Status.ASLEEP

    def __post_init__(self) -> None:
        if not self.memory_ns:
            self.memory_ns = self.name


@dataclass
class Message:
    sender: str
    content: str
    recipients: str = "broadcast"   # "broadcast" or comma-separated CI names
    ts: float = field(default_factory=_now)

    @property
    def is_broadcast(self) -> bool:
        return self.recipients.strip().lower() in ("", "broadcast")


@dataclass
class WorkItem:
    id: str
    title: str
    detail: str = ""
    assignee: str = ""          # CI name
    checker: str = ""           # CI name; independent checker != assignee
    stage: Stage = Stage.PLAN
    status: ItemStatus = ItemStatus.TODO
    created: float = field(default_factory=_now)
    updated: float = field(default_factory=_now)

    def touch(self) -> None:
        self.updated = _now()


@dataclass
class TurnContext:
    """Everything an engine needs to run one turn for a CI."""

    ci: CI
    instructions: str           # identity/system context (sunrise + memory)
    task: str                   # the concrete prompt for this turn
    inbox: list[Message] = field(default_factory=list)
    item: "WorkItem | None" = None


@dataclass
class TurnResult:
    """What an engine returns from one turn."""

    ci: str                     # CI name
    output: str                 # the model's text
    ok: bool = True
    error: str = ""
    outgoing: list[Message] = field(default_factory=list)
