# © 2026 Casey Koons. All rights reserved.
from __future__ import annotations

import pytest
from fakes import FakeBoard, FakeBus, FakeEngine, FakeMemory

from tek.core.model import CI, Seat
from tek.core.orchestrator import Orchestrator, Team


@pytest.fixture
def worker() -> CI:
    return CI(id="scout", name="Scout", seat=Seat.WORKER, engine="fake")


@pytest.fixture
def build():
    """build(roster, engine=, bus=, memory=, board=) -> (orchestrator, team, logs)."""

    def _build(roster, engine=None, bus=None, memory=None, board=None):
        logs: list[str] = []
        team = Team(
            roster=roster,
            engines={"fake": engine or FakeEngine()},
            bus=bus or FakeBus(),
            memory=memory or FakeMemory(),
            board=board or FakeBoard(),
        )
        return Orchestrator(team, log=logs.append), team, logs

    return _build
