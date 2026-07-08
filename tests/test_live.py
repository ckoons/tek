# © 2026 Casey Koons. All rights reserved.
"""Gated live smoke tests — hit the REAL backends, auto-skip when unreachable.

Run just these with:   pytest -m live
Skip them with:        pytest -m "not live"
"""
import pytest
from _util import http_up, tcp_up

from tek.adapters._katra_client import KatraClient
from tek.adapters.bus.katra_bus import KatraBus
from tek.adapters.engine.ollama import DEFAULT_HOST, OllamaEngine
from tek.core.model import CI, Seat, TurnContext

pytestmark = pytest.mark.live


def _small_model(eng):
    names = [m["name"] for m in eng._get("/api/tags").get("models", [])]
    for pref in ("gemma3:4b", "qwen2.5-coder:7b-instruct", "solar:10.7b"):
        if pref in names:
            return pref
    return names[0] if names else None


def test_ollama_real_turn():
    if not http_up(f"{DEFAULT_HOST}/api/tags"):
        pytest.skip("ollama not reachable")
    eng = OllamaEngine()
    model = _small_model(eng)
    if not model:
        pytest.skip("no ollama models pulled")
    ci = CI(id="s", name="Scout", seat=Seat.WORKER, engine="local", model=model)
    ctx = TurnContext(ci=ci, instructions="Answer in one short word.", task="Say the word 'ready'.")
    result = eng.run_turn(ctx)
    assert result.ok, result.error
    assert result.output.strip()


def test_katra_say_hear_roundtrip():
    if not tcp_up("127.0.0.1", 3141):
        pytest.skip("katra daemon not reachable")
    bus = KatraBus(KatraClient())
    bus.hear("TekTestListener")                          # drain first
    bus.say("TekTestSender", "tek live smoke ping", recipients="TekTestListener")
    msgs = bus.hear("TekTestListener")
    assert isinstance(msgs, list)                        # live MCP roundtrip did not crash
