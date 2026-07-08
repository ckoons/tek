# © 2026 Casey Koons. All rights reserved.
"""OllamaEngine — run a CI turn on a local model hosted by ollama.

Pure stdlib HTTP, no external deps. Proves the Engine port with a fully local,
zero-cost, always-available backend — and demonstrates the ToS quarantine: if
the Max/Claude path is ever fenced, this keeps the team running.
"""
from __future__ import annotations

import json
import urllib.request

from ...core.model import TurnContext, TurnResult
from ...core.ports import Engine

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1"


class OllamaEngine(Engine):
    name = "ollama"

    def __init__(self, host: str = DEFAULT_HOST, model: str = DEFAULT_MODEL, timeout: int = 180) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def run_turn(self, ctx: TurnContext) -> TurnResult:
        model = ctx.ci.model or self.model
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": ctx.instructions or "You are a helpful teammate."},
                {"role": "user", "content": ctx.task},
            ],
            "stream": False,
        }
        try:
            data = self._post("/api/chat", payload)
            text = data.get("message", {}).get("content", "")
            return TurnResult(ci=ctx.ci.name, output=text, ok=True)
        except Exception as e:  # noqa: BLE001 - report, never crash the loop
            return TurnResult(ci=ctx.ci.name, output="", ok=False, error=str(e))

    def health(self) -> tuple[bool, str]:
        try:
            data = self._get("/api/tags")
            n = len(data.get("models", []))
            return True, f"ollama up at {self.host} ({n} model(s))"
        except Exception as e:  # noqa: BLE001
            return False, f"ollama unreachable at {self.host}: {e}"

    # -- http --------------------------------------------------------------
    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.host + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode())

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(self.host + path, timeout=10) as r:
            return json.loads(r.read().decode())
