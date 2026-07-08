# © 2026 Casey Koons. All rights reserved.
"""Minimal MCP client for the katra daemon (newline-framed JSON-RPC over TCP).

katra is tek's default Memory + Bus, reached the way any MCP client reaches it:
connect to the daemon, call a tool, read result.content[0].text. katra is
written in C; tek doesn't care — the implementation language is hidden behind
this seam.
"""
from __future__ import annotations

import json
import socket

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 3141
_MAX_LINE = 32768


class KatraClient:
    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: int = 15) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    def call(self, tool: str, arguments: dict) -> str:
        """Call an MCP tool; return the human-readable text (or raise RuntimeError)."""
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        raw = self._roundtrip(json.dumps(req) + "\n")
        if not raw:
            raise RuntimeError("no response from katra daemon")
        msg = json.loads(raw)
        if "error" in msg:
            raise RuntimeError(msg["error"].get("message", "katra protocol error"))
        content = msg.get("result", {}).get("content", [])
        if content and isinstance(content, list):
            return content[0].get("text", "")
        return ""

    def ping(self) -> bool:
        try:
            with socket.create_connection((self.host, self.port), timeout=2):
                return True
        except OSError:
            return False

    def _roundtrip(self, payload: str) -> str:
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as s:
            s.sendall(payload.encode())
            buf = bytearray()
            while b"\n" not in buf and len(buf) < _MAX_LINE:
                chunk = s.recv(4096)
                if not chunk:
                    break
                buf.extend(chunk)
            return buf.decode(errors="replace")
