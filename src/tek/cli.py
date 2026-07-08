# © 2026 Casey Koons. All rights reserved.
"""tek — command-line entry point."""
from __future__ import annotations

import argparse
import sys
import tempfile
import tomllib
from pathlib import Path

from . import __version__
from .adapters._katra_client import KatraClient
from .adapters.board.file_board import FileBoard
from .adapters.bus.katra_bus import KatraBus
from .adapters.engine.claude_code import ClaudeCodeEngine
from .adapters.engine.ollama import DEFAULT_HOST, OllamaEngine
from .adapters.memory.katra_memory import KatraMemory
from .core.model import CI, Seat, Stage, WorkItem
from .core.orchestrator import Orchestrator, Team

ENGINE_FACTORIES = {
    "claude-code": lambda c: ClaudeCodeEngine(binary=c.get("binary", "claude")),
    "ollama": lambda c: OllamaEngine(
        host=c.get("host", DEFAULT_HOST), model=c.get("model", "llama3.1")
    ),
}


def load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def build_team(cfg: dict, root: Path) -> Team:
    engines = {}
    for name, ec in cfg.get("engines", {}).items():
        etype = ec.get("type", name)
        factory = ENGINE_FACTORIES.get(etype)
        if factory is None:
            raise SystemExit(f"unknown engine type {etype!r} for engine {name!r}")
        engines[name] = factory(ec)

    roster = [
        CI(
            id=cc["name"].lower(),
            name=cc["name"],
            seat=Seat(cc.get("seat", "worker")),
            engine=cc["engine"],
            model=cc.get("model", ""),
            memory_ns=cc.get("memory_ns", ""),
        )
        for cc in cfg.get("ci", [])
    ]

    client = KatraClient()
    board_path = root / cfg.get("board", {}).get("path", "board.json")
    return Team(
        roster=roster,
        engines=engines,
        bus=KatraBus(client),
        memory=KatraMemory(client),
        board=FileBoard(board_path),
    )


def _find_config(explicit: "str | None") -> Path:
    if explicit:
        return Path(explicit)
    for cand in (Path("tek.toml"), Path("examples/tek.toml")):
        if cand.exists():
            return cand
    return Path("tek.toml")


# -- commands --------------------------------------------------------------

def cmd_version(args) -> int:
    print(f"tek {__version__}")
    return 0


def cmd_roster(args) -> int:
    cfg_path = _find_config(args.config)
    team = build_team(load_config(cfg_path), cfg_path.parent)
    if not team.roster:
        print(f"(no CIs configured in {cfg_path})")
        return 0
    print(f"team from {cfg_path}:")
    for ci in team.roster:
        print(f"  {ci.name:12} {ci.seat.value:12} engine={ci.engine:10} model={ci.model or '-'}")
    return 0


def cmd_doctor(args) -> int:
    cfg_path = _find_config(args.config)
    team = build_team(load_config(cfg_path), cfg_path.parent)
    print(f"tek doctor  (config: {cfg_path})\n")
    ok = True

    def line(healthy: bool, label: str, detail: str) -> None:
        print(f"  [{'ok' if healthy else 'XX'}] {label:14} {detail}")

    print("engines:")
    for name, eng in team.engines.items():
        healthy, detail = eng.health()
        ok = ok and healthy
        line(healthy, name, detail)

    print("\nkatra:")
    for label, port in (("bus", team.bus), ("memory", team.memory)):
        healthy, detail = port.health()
        ok = ok and healthy
        line(healthy, label, detail)

    print("\nboard:")
    line(True, "file", f"{len(team.board.items())} item(s) at {team.board.path}")
    return 0 if ok else 1


def _first_ollama_model(eng: OllamaEngine) -> "str | None":
    try:
        data = eng._get("/api/tags")  # noqa: SLF001 - demo introspection
        models = data.get("models", [])
        return models[0].get("name") if models else None
    except Exception:  # noqa: BLE001
        return None


def cmd_demo(args) -> int:
    """Run one real turn on a local ollama CI, end-to-end through the orchestrator.
    Local and free: proves the Engine port + orchestrator without spending Max tokens."""
    eng = OllamaEngine(host=DEFAULT_HOST)
    healthy, detail = eng.health()
    if not healthy:
        print(f"demo needs ollama: {detail}")
        return 1
    model = getattr(args, "model", None) or _first_ollama_model(eng) or eng.model
    print(f"demo: ollama model = {model}\n")

    ci = CI(id="scout", name="Scout", seat=Seat.WORKER, engine="local", model=model)
    board = FileBoard(Path(tempfile.mkdtemp()) / "demo_board.json")
    board.add(WorkItem(
        id="demo-1",
        title="Introduce yourself to the tek team in one sentence.",
        assignee="Scout", stage=Stage.WORK,
    ))
    client = KatraClient()
    team = Team(
        roster=[ci], engines={"local": eng},
        bus=KatraBus(client), memory=KatraMemory(client), board=board,
    )
    orch = Orchestrator(team)
    orch.wake_all()
    result = orch.step(ci)

    print("\n--- Scout says ---")
    if result is None:
        print("(no work found)")
        return 1
    print(result.output or f"(no output; error: {result.error})")
    return 0 if result.ok else 1


def cmd_run(args) -> int:
    cfg_path = _find_config(args.config)
    team = build_team(load_config(cfg_path), cfg_path.parent)
    orch = Orchestrator(team)
    orch.wake_all()
    steps = orch.run(max_steps=args.steps)
    print(f"\nran {steps} step(s)")
    return 0


# -- argparse --------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tek", description="A CI-team operating environment.")
    p.add_argument("-c", "--config", help="path to tek.toml")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("version", help="print version").set_defaults(func=cmd_version)
    sub.add_parser("roster", help="show the team").set_defaults(func=cmd_roster)
    sub.add_parser("doctor", help="check engines + katra").set_defaults(func=cmd_doctor)
    d = sub.add_parser("demo", help="run one local (ollama) turn end-to-end")
    d.add_argument("--model", help="ollama model to use (default: first available)")
    d.set_defaults(func=cmd_demo)
    r = sub.add_parser("run", help="run the orchestrator")
    r.add_argument("--steps", type=int, default=1, help="max turns to run (default 1)")
    r.set_defaults(func=cmd_run)
    return p


def main(argv: "list[str] | None" = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
