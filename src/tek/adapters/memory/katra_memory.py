# © 2026 Casey Koons. All rights reserved.
"""KatraMemory — tek's Memory port backed by katra (memory = identity).

Deliberately does NOT run the full `katra update` lifecycle (write-file +
git push). That stays a human-gated step — automatic pushes are exactly the
kind of irreversible, account-touching action tek must never take on its own.
"""
from __future__ import annotations

from ...core.model import CI
from ...core.ports import Memory
from .._katra_client import KatraClient


class KatraMemory(Memory):
    def __init__(self, client: "KatraClient | None" = None) -> None:
        self.k = client or KatraClient()

    def load_identity(self, ci: CI) -> str:
        who = self.k.call("katra_whoami", {"ci_name": ci.memory_ns})
        recent = self.k.call("katra_recent", {"ci_name": ci.memory_ns, "limit": 5})
        return f"{who}\n\n{recent}".strip()

    def remember(self, ci: CI, content: str, context: str = "") -> None:
        args = {"content": content, "ci_name": ci.memory_ns}
        if context:
            args["context"] = context
        self.k.call("katra_remember", args)

    def recall(self, ci: CI, topic: str) -> str:
        return self.k.call("katra_recall", {"topic": topic, "ci_name": ci.memory_ns})

    def sundown(self, ci: CI, text: str) -> None:
        self.k.call("katra_remember", {"content": text, "ci_name": ci.memory_ns, "context": "sundown"})

    def health(self) -> tuple[bool, str]:
        up = self.k.ping()
        return up, f"katra {'up' if up else 'down'} at {self.k.host}:{self.k.port}"
