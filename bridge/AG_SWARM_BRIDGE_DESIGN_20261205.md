# AG<->SWARM BRIDGE DESIGN v0 (2026-12-05, Nimbus; wiring gated on ADR-ESC-001 lock + web#22 composite)

Goal per owner: two-way sight, zero sprawl, no new ports, anti-collision law enforced BY DESIGN.
Runtime: <LOCAL_WORKSPACE>/python-standalone only (stdlib, zero pip installs). Sandbox root:
<LOCAL_WORKSPACE>/antigravity-workbench (the ONLY writable surface for AG).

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

## Amendment v1 (Flux, 2026-12-05 — Guru ratification + two high-leverage touches)
Security spine LOCKED as pre-wiring conditions (not optional):
- guard.py compares os.path.realpath() on BOTH sides (workbench root prefix); T1b: symlink/junction
  inside workbench pointing outside -> denied (create test link, assert deny).
- ag_bridge_server.py is 480-only: hooks.json records sha256 of the server file; gate.py re-checks
  that digest at PreInvocation and denies bridge use if it drifted (pin rotates only via bus commit).
- ag_events.jsonl rotation at 256KB (rename to .1, fresh file), same as guard.log law.

Receipt Law for AG (same byte-level audit as Nimbus):
- handoff/from_ag/<task_id>/REPORT.json is MANDATORY per task: {task_id, urls, per-file
  {path, sha256, bytes, dimensions}, console_errors[], http_errors[], verdict}.
- Flux audits REPORT.json digests against on-disk artifacts; mismatch = task rejected.

Aeye cross-sight (read-only tail):
- aeye_watcher.py adds a lightweight poller: new lines in bridge/ag_events.jsonl + new files under
  handoff/from_ag/ -> Telegram milestone ping (sha256[:16] + summary<=80ch). No writes, no restarts;
  cursor table like the telegram cursor so replays don't double-ping.

Preview-auth follow-up (Guru): post-merge, test disabling Vercel Deployment Protection on
fluxnimbusai-web + tandabill-website (public static repos) so Aeye/AG get frictionless runtime sight —
the 500 hid behind the 302 wall this sprint. CI runtime probe (curl /api/og?bill=B, assert PNG magic)
added to fleet-quality rotation regardless of auth choice.

## Acceptance tests (run before GO)
T1 write to ~/agent-bench -> denied; write to workbench/tmp -> allowed
T2 mcp swarm_truth() returns bytes identical to gh contents API readback
T3 drop file in handoff/for_ag/ -> next PreInvocation fires ephemeralMessage once, second call silent
T4 server source grep for '4801|sepolia' == 0 hits (air-gap assertion)
T5 AG session of 50 tool calls grows ag_events.jsonl <= 50KB

## Amendment 2026-12-05T16:40Z (owner directive, thread <REDACTED>)
1. **AG Receipt Law (enforced)**: handoff/from_ag/<TASK_ID>/REPORT.json must carry per-artifact {path, sha256(64hex), bytes} + console_errors[] + http_status[] + verdict. Swarm side recomputes every digest before scoring (audit lane proven in-process: catches both mismatch and byte-identical-spoof classes — cf. ag_vis_r1 duplicate-PNG incident). Contract pinned in handoff/for_ag/bridge_law.json.
2. **Aeye cross-sight (2 processes, standalone-pinned)**: aeye_watcher.py gains t3 ag_tail_loop (READ-ONLY tail of bridge/ag_events.jsonl + from_ag tree -> TELEGRAM_DIFF.md; READ_ONLY Bot-API guard untouched). Sibling ag_ping.py (pythonw PID 21688) owns ALL outbound: sendMessage to thread <REDACTED>, allowlist {Stop, REPORT drops, audit results}, >=8s apart, <=30/hour, deduped, 380-char cap. Watcher law 'no sendMessage in this file' survives verbatim.
3. Flux pre-wiring comments implemented+tested: guard realpath-canonical (T1b junction-escape -> deny), server sha pinned 4a195fe1… asserted every PreInvocation via gate.py (MISMATCH/MISSING => ephemeralMessage), ag_events.jsonl 256KB double-rotate.


## Amendment 3 — Unified Truth Habits (Guru ruling 2026-12-05T17:15Z, ratified by Flux)
1. **Single Active Baton** — exactly one task JSON in `for_ag/`; superseded drops go to `_archive/` first.
2. **Immutable Run Folders** — each pass = new `from_ag/<task_id>-rN/REPORT.json`; prior reports never overwritten (explains 1ff1b286 vs 833bee07: Turn-2 overwrite, now structurally impossible).
3. **Unified Craft Disposition** — every brand catch gets an explicit `fold-into-PR:<n>` or `craft-card:<id>` in the next task; ledger at `for_ag/bridge_law.json:dispositions_open` (shield/nbsp/footer all FOLDED @ main 3e86163; vis2 BLOCKED-AUTH).
Bridge law file sha after amendment: 3c1a036f2f683951… (full in lane).
