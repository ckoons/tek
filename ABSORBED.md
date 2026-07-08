# ABSORBED — opencode provenance ledger

tek benefits from opencode without forking it. Every piece we take is recorded
here so we can (a) keep attribution honest and (b) re-check upstream deliberately.

**Rule:** `src/tek/core/` never imports from `vendor/`. Absorbed pieces enter as
adapters or MCP components behind a tek port.

| date | what | opencode source (commit / path) | how it entered tek | why |
|------|------|---------------------------------|--------------------|-----|
| —    | *(nothing absorbed yet)* |                       |                    |     |

The opencode reference will be pinned under `vendor/opencode/` (a read-only
snapshot or submodule) when the first piece is absorbed.
