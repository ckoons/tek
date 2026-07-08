# © 2026 Casey Koons. All rights reserved.
"""OllamaEngine unit tests — mocked HTTP, no network."""
from tek.adapters.engine.ollama import OllamaEngine
from tek.core.model import CI, Seat, TurnContext


def _ctx(model="llama3.1"):
    ci = CI(id="s", name="Scout", seat=Seat.WORKER, engine="local", model=model)
    return TurnContext(ci=ci, instructions="be nice", task="say hi")


def test_run_turn_builds_payload_and_returns_output(monkeypatch):
    eng = OllamaEngine()
    captured = {}

    def fake_post(path, payload):
        captured["path"] = path
        captured["payload"] = payload
        return {"message": {"content": "hello"}}

    monkeypatch.setattr(eng, "_post", fake_post)
    result = eng.run_turn(_ctx(model="gemma3"))
    assert result.ok and result.output == "hello"
    assert captured["path"] == "/api/chat"
    assert captured["payload"]["model"] == "gemma3"    # ci.model wins over default
    assert [m["role"] for m in captured["payload"]["messages"]] == ["system", "user"]


def test_run_turn_reports_error(monkeypatch):
    eng = OllamaEngine()

    def boom(path, payload):
        raise RuntimeError("500")

    monkeypatch.setattr(eng, "_post", boom)
    result = eng.run_turn(_ctx())
    assert not result.ok and "500" in result.error


def test_health_counts_models(monkeypatch):
    eng = OllamaEngine()
    monkeypatch.setattr(eng, "_get", lambda path: {"models": [{"name": "a"}, {"name": "b"}]})
    ok, detail = eng.health()
    assert ok and "2 model" in detail
