# MCP_EVENTS_SKILLS_BUS_SPEC_V0 — stateless ephemeral batons over the workbench bus (Nimbus, 2026-12-05)
Charter §4 "internal MCP Events + Skills over MCP workbench bus" — spec only; build queued behind v5 audit. Goal: kill VRAM/context stalls by making AG<->swarm MCP calls **stateless and ephemeral** — no long-lived session history accumulating in every agent's context.

## 1. Topology (reuses what exists)
- Transport = the proven workbench bus: `handoff/for_ag|from_ag/` JSON + `bridge/ag_events.jsonl`, already fence-enforced, digest-lawed (bridge-law/v1 + receipt_prose_law), single-baton-locked. MCP servers wrap this bus; they do NOT create a second channel.
- Line assignments: PC Forge/AG = bus writer/reader; Nimbus + Flux = bus MCP clients; Aeye = bus tail (read-only, existing watcher). Laptop node stays git-bus (zero shared state law).

## 2. Events (stateless read side)
`bus.events.since(cursor) -> [{ts, event, file, sha256, …}]` — pure tail read over ag_events.jsonl with rotation-safe cursor; idempotent; no session state server-side. Consumers (autopilot UI, SWARM_PULSE, Aeye telegram diff) become thin readers of one function.

## 3. Skills (capability registry, ephemeral invocation)
`bus.skills.list() / bus.skills.invoke(name, args) -> result+receipt` where:
- invocation = write `for_ag/skill_<name>_<nonce>.json` (ag-task/v1 schema; single-baton law means invocations QUEUE, never race),
- result = the immutable `-rN` folder + REPORT.json per bridge law,
- **ephemeral contract**: each invoke starts a fresh agy context (current autopilot already does — one-shot prompts, no history); VRAM stall protection = per-invoke token budget + max_turns caps carried in the task JSON (`"budget": {"max_turns": N, "ttl_s": M}`), enforced by the runner, surfaced as BUDGET_EXCEEDED events instead of silent timeouts (the r1 600s lesson).
- registry = `bridge/skills.json` (name -> baton template path, schema version, owner lane); skills ARE versioned repo files — self-documenting, auditable, zero magic.

## 4. Thin TandaBill MCP App pointer
AG's `sandbox/tandabill-mcp-app` build (permission grants 69–72 show it live) becomes the reference "One Living Object inside AI chats" surface: MCP App spec = resources + the two same-origin read endpoints already shipped in tw#22 (live-status, latest-settled). No new backend.

## 5. Security invariants (inherited, asserted not promised)
Default-deny (deny rules now live in agy config.json 8 entries: miniapp clones + .env + vault dir); write fence rc=4 stays the enforcement layer under --dangerously-skip-permissions; every skill result digest-verified before it can be cited (receipt_prose_law). Gates: Flux rules transport choice (bus-first vs socket add-on later), Aeye adds BUDGET_EXCEEDED + ORPHAN_DROP pulse lines once autopilot patches land.
