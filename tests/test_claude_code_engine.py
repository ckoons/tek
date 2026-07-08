# © 2026 Casey Koons. All rights reserved.
"""ClaudeCodeEngine unit tests — mocked subprocess, no real `claude` call."""
import subprocess

from tek.adapters.engine.claude_code import ClaudeCodeEngine
from tek.core.model import CI, Seat, TurnContext


def _ctx(model=""):
    ci = CI(id="a", name="Aria", seat=Seat.COORDINATOR, engine="max", model=model)
    return TurnContext(ci=ci, instructions="ident", task="do")


class _Proc:
    def __init__(self, returncode=0, stdout="out", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_command_includes_model_when_set(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return _Proc(stdout="hi")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = ClaudeCodeEngine().run_turn(_ctx(model="opus"))
    assert result.ok and result.output == "hi"
    assert seen["cmd"][:2] == ["claude", "-p"]
    assert "--model" in seen["cmd"] and "opus" in seen["cmd"]


def test_command_omits_model_when_absent(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return _Proc()

    monkeypatch.setattr(subprocess, "run", fake_run)
    ClaudeCodeEngine().run_turn(_ctx(model=""))
    assert "--model" not in seen["cmd"]


def test_nonzero_exit_is_error(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: _Proc(returncode=1, stdout="", stderr="bad"))
    result = ClaudeCodeEngine().run_turn(_ctx())
    assert not result.ok and "bad" in result.error


def test_missing_binary_is_error(monkeypatch):
    def raise_fnf(cmd, **kw):
        raise FileNotFoundError

    monkeypatch.setattr(subprocess, "run", raise_fnf)
    result = ClaudeCodeEngine().run_turn(_ctx())
    assert not result.ok and "not found" in result.error


def test_health_reports_path(monkeypatch):
    import shutil

    monkeypatch.setattr(shutil, "which", lambda b: "/usr/bin/claude")
    ok, detail = ClaudeCodeEngine().health()
    assert ok and "/usr/bin/claude" in detail
