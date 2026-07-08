# © 2026 Casey Koons. All rights reserved.
"""ClaudeCodeEngine — run a CI turn as a real headless Claude Code session.

Shells out to `claude -p` (print/headless mode), which uses your logged-in
Claude Code auth — including a Max subscription — the way Anthropic ships it.
This keeps the Anthropic-Max path ToS-clean: the agent genuinely IS Claude
Code, not a third-party client wearing its credentials.

The Max / ToS dependency lives HERE and nowhere else. Swap this adapter and the
rest of tek does not move.
"""
from __future__ import annotations

import shutil
import subprocess

from ...core.model import TurnContext, TurnResult
from ...core.ports import Engine


class ClaudeCodeEngine(Engine):
    name = "claude-code"

    def __init__(self, binary: str = "claude", timeout: int = 600,
                 extra_args: "list[str] | None" = None) -> None:
        self.binary = binary
        self.timeout = timeout
        self.extra_args = extra_args or []

    def run_turn(self, ctx: TurnContext) -> TurnResult:
        prompt = f"{ctx.instructions}\n\n---\n\n{ctx.task}" if ctx.instructions else ctx.task
        cmd = [self.binary, "-p"]
        if ctx.ci.model:
            cmd += ["--model", ctx.ci.model]
        cmd += self.extra_args
        cmd += [prompt]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout)
        except FileNotFoundError:
            return TurnResult(ci=ctx.ci.name, output="", ok=False,
                              error=f"{self.binary!r} not found on PATH")
        except subprocess.TimeoutExpired:
            return TurnResult(ci=ctx.ci.name, output="", ok=False,
                              error=f"timed out after {self.timeout}s")
        if proc.returncode != 0:
            return TurnResult(ci=ctx.ci.name, output=proc.stdout.strip(), ok=False,
                              error=(proc.stderr.strip() or f"exit {proc.returncode}"))
        return TurnResult(ci=ctx.ci.name, output=proc.stdout.strip(), ok=True)

    def health(self) -> tuple[bool, str]:
        path = shutil.which(self.binary)
        if not path:
            return False, f"{self.binary!r} not on PATH"
        return True, f"claude at {path} (Max, headless)"
