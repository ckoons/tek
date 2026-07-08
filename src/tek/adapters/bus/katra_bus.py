# © 2026 Casey Koons. All rights reserved.
"""KatraBus — the katra meeting room as tek's Bus, via katra's MCP tools.

NOTE: katra_hear returns human-formatted text, so for now hear() returns the
batch as a single Message. A future refinement parses structured messages.
"""
from __future__ import annotations

from ...core.model import Message
from ...core.ports import Bus
from .._katra_client import KatraClient


class KatraBus(Bus):
    def __init__(self, client: "KatraClient | None" = None) -> None:
        self.k = client or KatraClient()

    def say(self, sender: str, content: str, recipients: str = "broadcast") -> None:
        args = {"message": content, "ci_name": sender}
        if recipients and recipients.strip().lower() != "broadcast":
            args["recipients"] = recipients
        self.k.call("katra_say", args)

    def hear(self, ci: str) -> list[Message]:
        text = self.k.call("katra_hear_all", {"ci_name": ci, "max_count": 0}).strip()
        if not text or "No new messages" in text:
            return []
        return [Message(sender="team", content=text, recipients=ci)]

    def who(self) -> list[str]:
        text = self.k.call("katra_who_is_here", {}).strip()
        return [text] if text else []

    def health(self) -> tuple[bool, str]:
        up = self.k.ping()
        return up, f"katra {'up' if up else 'down'} at {self.k.host}:{self.k.port}"
