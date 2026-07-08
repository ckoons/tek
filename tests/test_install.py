# © 2026 Casey Koons. All rights reserved.
"""tek install helpers — symlink placement + idempotent PATH edit (tmp paths only)."""
from pathlib import Path

from tek import cli


def test_place_symlink_creates_link(tmp_path):
    launcher = tmp_path / "repo" / "bin" / "tek"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("#!/bin/sh\n")
    bindir = tmp_path / "mybin"
    assert cli._place_symlink(bindir, launcher) == 0
    link = bindir / "tek"
    assert link.is_symlink()
    assert link.resolve() == launcher.resolve()


def test_place_symlink_replaces_existing(tmp_path):
    launcher = tmp_path / "bin" / "tek"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("x")
    bindir = tmp_path / "b"
    bindir.mkdir()
    (bindir / "tek").write_text("stale")          # pre-existing non-symlink
    assert cli._place_symlink(bindir, launcher) == 0
    assert (bindir / "tek").is_symlink()


def test_add_path_writes_dedup_block(tmp_path):
    rc = tmp_path / ".zshrc"
    rc.write_text("# my shell\nexport FOO=1\n")
    tek_bin = tmp_path / "tek" / "bin"
    tek_bin.mkdir(parents=True)
    cli._add_tek_bin_to_path(tek_bin, rc=rc)
    text = rc.read_text()
    assert cli._TEK_MARK_START in text
    assert str(tek_bin.resolve()) in text
    assert 'case ":$PATH:"' in text               # runtime dedup guard present
    assert "export FOO=1" in text                 # original content preserved


def test_add_path_is_idempotent(tmp_path):
    rc = tmp_path / ".zshrc"
    rc.write_text("export FOO=1\n")
    tek_bin = tmp_path / "bin"
    tek_bin.mkdir()
    cli._add_tek_bin_to_path(tek_bin, rc=rc)
    cli._add_tek_bin_to_path(tek_bin, rc=rc)       # run twice
    text = rc.read_text()
    assert text.count(cli._TEK_MARK_START) == 1    # block not duplicated
    assert (tmp_path / ".zshrc.tek-bak").exists()  # backup made


def test_shell_rc_prefers_zshrc(tmp_path, monkeypatch):
    monkeypatch.setenv("SHELL", "/usr/bin/zsh")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert cli._shell_rc() == tmp_path / ".zshrc"
