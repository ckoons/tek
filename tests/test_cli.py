# © 2026 Casey Koons. All rights reserved.
"""CLI unit tests — config loading, team building, command dispatch (no network)."""
import pytest

from tek import cli
from tek.core.model import Seat

CONFIG = """
[engines.local]
type = "ollama"
model = "llama3.1"

[[ci]]
name = "Scout"
seat = "worker"
engine = "local"
model = "llama3.1"
"""


def test_version_returns_zero(capsys):
    assert cli.main(["version"]) == 0
    assert "tek" in capsys.readouterr().out


def test_load_config_and_build_team(tmp_path):
    p = tmp_path / "tek.toml"
    p.write_text(CONFIG)
    team = cli.build_team(cli.load_config(p), tmp_path)
    assert len(team.roster) == 1
    assert team.roster[0].name == "Scout"
    assert team.roster[0].seat == Seat.WORKER
    assert "local" in team.engines


def test_build_team_rejects_unknown_engine_type(tmp_path):
    with pytest.raises(SystemExit):
        cli.build_team({"engines": {"x": {"type": "nope"}}}, tmp_path)


def test_roster_command_prints_team(tmp_path, capsys):
    p = tmp_path / "tek.toml"
    p.write_text(CONFIG)
    assert cli.main(["-c", str(p), "roster"]) == 0
    assert "Scout" in capsys.readouterr().out
