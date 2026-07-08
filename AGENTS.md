# Maintaining tek (for CIs)

tek is maintained by CIs. You are probably one. Read this before you change it.

## The one rule
**Own the spine, borrow the parts.** `src/tek/core/` may import ONLY from the
Python standard library and from `tek.core`. It must never import an adapter, an
engine SDK, opencode, or the Anthropic SDK. If you feel the urge to, you're
trying to put a *part* in the *spine* — write a port instead.

## Where things go
- `core/model.py` — the domain vocabulary (CI, Message, WorkItem, Turn). Plain data.
- `core/ports.py` — the interfaces (Engine, Bus, Memory, Board). The spine depends on these.
- `core/orchestrator.py` — the team loop.
- `adapters/` — the outside world, behind a port. One file per adapter.
- `components/` — capabilities packaged as MCP servers (any language, hidden behind MCP).
- `vendor/` — pinned, read-only external references (e.g. opencode). NEVER imported by core.

## Adding an engine / bus / memory / board
Subclass the port in `core/ports.py`, put the class in `adapters/<kind>/`, wire
it in `cli.build_team`. Nothing in `core/` changes. That's the test of a good
adapter: the spine didn't have to move.

## Absorbing an opencode piece
Copy it under `vendor/` or reimplement it as an adapter/component. Record it in
`ABSORBED.md` (what, from which commit, why, where it landed). Core never
imports from `vendor/`.

## Disciplines (inherited from katra and the team)
- **Memory is identity** — never break a CI's continuity chain; be *loud* when
  memory fails, never silent.
- **Never `git push` without Casey's explicit OK.** Local commits are fine.
- **Never auto-spend or auto-destroy** — no automatic `katra update`/push, no
  unbounded Max token burn. Cost/rate guards protect the Max account; a human
  gates the account-spending and irreversible actions.
- **Simple tools over clever ones.** What you don't build, you don't debug.
