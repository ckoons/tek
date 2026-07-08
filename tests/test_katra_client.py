# © 2026 Casey Koons. All rights reserved.
"""KatraClient unit tests — JSON-RPC framing + parsing, no socket."""
import json

import pytest

from tek.adapters._katra_client import KatraClient


def _client(monkeypatch, response):
    c = KatraClient()
    monkeypatch.setattr(c, "_roundtrip", lambda payload: response)
    return c


def test_call_parses_text(monkeypatch):
    resp = json.dumps({"jsonrpc": "2.0", "id": 1,
                       "result": {"content": [{"type": "text", "text": "hello"}]}})
    assert _client(monkeypatch, resp).call("katra_whoami", {"ci_name": "x"}) == "hello"


def test_call_raises_on_protocol_error(monkeypatch):
    resp = json.dumps({"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "bad args"}})
    with pytest.raises(RuntimeError, match="bad args"):
        _client(monkeypatch, resp).call("katra_say", {})


def test_call_raises_on_empty_response(monkeypatch):
    with pytest.raises(RuntimeError):
        _client(monkeypatch, "").call("katra_whoami", {})


def test_request_is_newline_framed_tools_call(monkeypatch):
    c = KatraClient()
    seen = {}

    def fake_roundtrip(payload):
        seen["payload"] = payload
        return json.dumps({"result": {"content": [{"text": "ok"}]}})

    monkeypatch.setattr(c, "_roundtrip", fake_roundtrip)
    c.call("katra_say", {"message": "hi", "ci_name": "Scout"})
    sent = json.loads(seen["payload"])
    assert sent["method"] == "tools/call"
    assert sent["params"]["name"] == "katra_say"
    assert sent["params"]["arguments"]["message"] == "hi"
    assert seen["payload"].endswith("\n")
