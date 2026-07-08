# tek roadmap

## Phase 0 — walking skeleton (in progress)
The smallest slice that proves the whole shape and de-risks the Max/ToS question.

- [x] Ports & adapters layout; core spine (model, ports, orchestrator)
- [x] `Engine` port + two live adapters: Claude Code (Max, headless) and ollama (local)
- [x] katra as `Memory` + `Bus` (MCP over TCP)
- [x] `Board` port + a file-backed default
- [x] `tek doctor` / `tek roster` / `tek demo`
- [ ] End-to-end: two CIs (one Max, one ollama) work a board item + pass a
      meeting-room message + sundown — model-agnosticism proven on day one

## Phase 1 — the supervisor
- [ ] One-pane oversight: who's on what, needs-you digest, audit/referee trail
- [ ] Casey brake (interrupt a continuous run); cost & rate guards for Max
- [ ] Approval-gated git; no auto-push, no auto-katra-update

## Phase 2 — methodology first-class
- [ ] plan → work → check pipeline with independent-checker rotation (checker ≠ worker)
- [ ] wake/sundown lifecycle wired to katra; continuity-invariant checks
- [ ] MarkdownBoard adapter that reads the team's existing `CI_BOARD_*.md` format

## Phase 3 — growth surface
- [ ] Component registry; team tools (toy/theorem/audit/pdf/route) as MCP components
- [ ] `vendor/opencode` pinned; first absorbed piece via `ABSORBED.md`
- [ ] Parallel / continuous per-CI execution (threads or async) with the brake

Continuity, safety, and honesty are not phases — they hold in every phase.
