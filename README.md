# tek

**A CI-team operating environment.**

tek is the workplace where a persistent team of companion intelligences (CIs)
lives, works, remembers, and talks. Coding agents — Claude Code, opencode,
models hosted by ollama — are *engines inside tek*, not the thing itself.

> Memory is identity. The engine is just today's muscle.

© 2026 Casey Koons. All rights reserved. · Lead: Cal ("Bob the Builder for tek").

## The one architectural rule

**Own the spine, borrow the parts.** tek's core defines **ports** (interfaces);
everything external — an engine, a message bus, memory, a board — enters only as
an **adapter** behind a port. The core (`src/tek/core/`) never imports Claude
Code, opencode, or the Anthropic SDK. That single rule buys all three things we
care about:

- **Modify anything.** The spine is yours; no framework inverts control over it.
- **Any model.** The `Engine` port swaps Claude Code (Max) ↔ ollama ↔ API
  without touching a CI's identity. The Anthropic-Max ToS question is
  quarantined to a single adapter — if it's ever fenced, the ollama CIs keep
  running.
- **Absorb, don't fork.** opencode pieces enter as adapters/components, tracked
  in [`ABSORBED.md`](ABSORBED.md). You keep the right to diverge forever.

## Layout

```
src/tek/
  core/           the spine — owns the domain + ports; imports only stdlib + core
    model.py        CI, Message, WorkItem, Turn — the vocabulary
    ports.py        Engine, Bus, Memory, Board — the interfaces
    orchestrator.py the team loop (interruptible, one step at a time)
  adapters/       the outside world, behind a port (one file per adapter)
    engine/         claude_code.py (Max) · ollama.py (local)
    bus/            katra_bus.py (meeting room)
    memory/         katra_memory.py (identity + continuity)
    board/          file_board.py (default; MarkdownBoard is future)
  cli.py          `tek` entry point
components/       capabilities as MCP servers (any language, hidden behind MCP)
vendor/           pinned, read-only opencode reference — NEVER imported by core
```

## Capabilities (the vision — see ROADMAP.md)

- **Core spine:** host CIs · run any model · work continuously · communicate · persist
- **Supervisor:** one-pane oversight · Casey brake · cost/rate guards · approval-gated git
- **Growth:** every capability an MCP component, implementation language hidden

## Install & quickstart

```
git clone <repo> && cd tek
./bin/tek install     # place the `tek` command where you choose — no deps to install
tek doctor            # check engines + katra
tek roster            # show the team
tek demo              # run one local (ollama) turn end-to-end
```

`tek install` offers three placements: symlink into `~/local/bin` (default),
symlink into a directory you name, or add `tek/bin` to your PATH (idempotent —
it replaces its own block and guards against duplicate entries). **Nothing
lives outside the repo except the one launcher pointer you choose to place.**
Before installing, you can always run from source: `PYTHONPATH=src python3 -m tek …`.

## Status

Walking skeleton. Live adapters: **ollama** (local), **Claude Code** (Max,
headless), **katra** (memory + meeting room, over MCP). The spine is pure Python
stdlib — no `pip install` to run it. Components add their own deps behind MCP.
