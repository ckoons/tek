# © 2026 Casey Koons. All rights reserved.
"""tek.core.ports — the interfaces the spine depends on.

The orchestrator talks ONLY to these abstractions. Every engine, message bus,
memory store, and board is an adapter behind one of these ports. Because the
core depends on the port and never on a concrete adapter, you can:

  - modify the harness in any way (the spine is yours),
  - swap the engine (Claude Code / ollama / API) without touching identity,
  - absorb an opencode piece by writing one adapter, never a fork.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from .model import CI, Message, TurnContext, TurnResult, WorkItem


class Engine(ABC):
    """Runs one turn for a CI on some model backend.

    Adapters: ClaudeCodeEngine (Max, ToS-clean), OllamaEngine (local), and
    later OpenCodeEngine / ApiEngine. This is where model choice — and the
    Anthropic-Max ToS question — is quarantined to a single class.
    """

    name: str = "engine"

    @abstractmethod
    def run_turn(self, ctx: TurnContext) -> TurnResult: ...

    def health(self) -> tuple[bool, str]:
        """(reachable, detail) — override to report live status for `tek doctor`."""
        return True, "no health check"


class Bus(ABC):
    """Inter-CI communication — the meeting room. Default adapter: katra."""

    @abstractmethod
    def say(self, sender: str, content: str, recipients: str = "broadcast") -> None: ...

    @abstractmethod
    def hear(self, ci: str) -> list[Message]:
        """Drain and return messages waiting for `ci`."""

    @abstractmethod
    def who(self) -> list[str]:
        """Names of CIs currently present in the room."""

    def health(self) -> tuple[bool, str]:
        return True, "no health check"


class Memory(ABC):
    """Persistence + identity continuity. Default adapter: katra.

    Memory is identity: this port's first duty is to never break the chain.
    """

    @abstractmethod
    def load_identity(self, ci: CI) -> str:
        """Return the wake context for a CI (sunrise + most recent sundown)."""

    @abstractmethod
    def remember(self, ci: CI, content: str, context: str = "") -> None: ...

    @abstractmethod
    def recall(self, ci: CI, topic: str) -> str: ...

    @abstractmethod
    def sundown(self, ci: CI, text: str) -> None:
        """Persist end-of-session state for a CI."""

    def health(self) -> tuple[bool, str]:
        return True, "no health check"


class Board(ABC):
    """Shared work: today's board + the backlog, as first-class state.

    Default adapter: a file-backed board. A MarkdownBoard that reads the team's
    existing CI_BOARD_*.md format is a natural future adapter — same port.
    """

    @abstractmethod
    def next_item(self, ci: CI) -> "WorkItem | None":
        """The next item this CI should pick up, or None."""

    @abstractmethod
    def items(self) -> list[WorkItem]: ...

    @abstractmethod
    def update(self, item: WorkItem) -> None: ...

    def health(self) -> tuple[bool, str]:
        return True, "no health check"
