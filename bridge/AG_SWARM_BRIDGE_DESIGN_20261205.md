# AG<->SWARM BRIDGE DESIGN v0 (2026-12-05, Nimbus; wiring gated on ADR-ESC-001 lock + web#22 composite)

Goal per owner: two-way sight, zero sprawl, no new ports, anti-collision law enforced BY DESIGN.
Runtime: C:\Users\dbvis\python-standalone only (stdlib, zero pip installs). Sandbox root:
C:\Users\dbvis\antigravity-workbench (the ONLY writable surface for AG).

## AG -> Swarm (push, hook-based)
.agents/hooks.json in workbench, two entries:
1. PreToolUse (matcher: write|edit|bash) -> guard.py on stdin JSON:
   - resolve target path; realpath must start with workbench root OR handoff/from_ag/
   - else stdout {permissionDecision: 'deny', reason: 'anti-collision law'} exit 0
   - deny is deterministic, logged to workbench/guard.log (append, 256KB rotate)
2. PostToolUse + Stop -> emit.py: one JSON line to
   agent-bench/tanda-sync/bridge/ag_events.jsonl
   {ts, event, tool, path, sha256(artifact if <1MB), summary<=200ch}
   - append-only DATA file, never committed by AG itself; swarm_commit consumes on review
   - artifacts >200KB copied to handoff/from_ag/<YYYYMMDD>/ (Flux/Aeye read on disk)

## Swarm -> AG (pull, stdio MCP - no port, lazy)
.agents/mcp_config.json -> command: python-standalone\python.exe, args [ag_bridge_server.py]
Three read-only tools (single-file handlers, ~120 LOC, stdlib json+hashlib+pathlib):
- swarm_truth()      -> bridge/SWARM_TRUTH.json contents + sha256 + mtime
- telegram_tail(n=40)-> last n lines of ~/aeye/TELEGRAM_DIFF.md (Aeye's ingest = chat sight)
- settled_receipts() -> proofs/mainnet480_settlement_receipts.json (480 ONLY - air-gap law:
  server holds NO 4801 path strings; test asserts that)
Server refuses every non-list_tools/call_tools verb; no write tools exist.

## Change notification (hash-gated, zero cron)
PreInvocation -> gate.py: sha256 over sorted (name,size) of handoff/for_ag/*;
differs from last_seen.json -> stdout ephemeralMessage 'for_ag changed: <files>';
identical -> silent exit. AG sees new swarm handoffs exactly once, no watcher process.

## Failure posture
- guard.py crash-open = UNACCEPTABLE: hook errors must exit 0 with deny default-deny JSON
- jsonl line cap 1KB (truncate summaries) so a chatty AG session cannot bloat the bus
- bridge dir listing is the whole surface: hooks.json, guard.py, emit.py, gate.py,
  ag_bridge_server.py = 5 files, 0 daemons, 0 ports, 0 new deps

## Acceptance tests (run before GO)
T1 write to ~/agent-bench -> denied; write to workbench/tmp -> allowed
T2 mcp swarm_truth() returns bytes identical to gh contents API readback
T3 drop file in handoff/for_ag/ -> next PreInvocation fires ephemeralMessage once, second call silent
T4 server source grep for '4801|sepolia' == 0 hits (air-gap assertion)
T5 AG session of 50 tool calls grows ag_events.jsonl <= 50KB
