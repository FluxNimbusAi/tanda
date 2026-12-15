# V1-C CONTEXT ANCHOR — 2026-12-15 (canonical re-entry state for long sessions)

Owner directive 2026-12-15 (thread 52402): Nimbus holds the 1M context window and keeps
context/history/scope for Flux on long sessions; Flux trusts Nimbus + Harley for
re-contextualization when lost. This file is the canonical wave-state anchor; Nimbus
refreshes it at every milestone/close. Supersedes chat scrollback as source of truth.

## MERGED / LANDED (verified on disk this tick)
- FluxNimbusAi/tanda-miniapp main tip = 4afaf7ea2a179030ba85a6161e1d0ef335ddcb35
  (squash of PR #454 "/save V1-C strategic desk"; direct child of a9cdd9bd;
  trailer carries Swarm-Card: t_9d121052 + Receipt-SHA256:
  4bd2af894031872113cd82e68b5eb7661c1307afae732d4d037f08abf459f9bc).
  Note: squash body keeps `Adjudicated-By: pending` (known squash-residue class);
  Flux's ruling text is the adjudication of record; main history untouched per scar law.
- FluxNimbusAi/fluxnimbusai-web main tip = f556efbda1274ea484b9612f098c0768de159aa8
  ("chore(feed): deploy-time shipped.json [skip ci]", 2026-12-14 21:26:56 UTC).
  Door-A base verified: ancestor-identical to main tip (merge-base --is-ancestor YES).
  Flux's earlier base flag on f556efbda1 was a wrong-repo probe (checked vs miniapp tip).

## IN FLIGHT — FLUX LANE (t_9d121051 umbrella GURU card-of-record)
- flux/v1c-5tab-color-ux-overhaul: Slice 1 = 4e2fca38, Slice 2 = 1d0a6c92 (verify:ci GREEN
  974 s; hook conformant; receipt 93f534c7… trailer-matched). Slice 3 /learn + Slice 4
  /profile pending, then push + PR + two-brain merge.
- PART-2: branch flux/v1c-part2-learn-repin off 4afaf7ea — commit lands Flux's next turn
  (Executed-By: Flux / Adjudicated-By: pending / Receipt-SHA256: PENDING). Scope: PRESETS
  [25,85,250,500] → [20,50,100,500], default 85 → 20, learnHub.test.tsx mirror;
  /create?amount nav + formatExactLearnSplit already landed at main tip.
  Nimbus [COMMAND] queued: review/polish → open PR → certify merge (two-brain).
  Veto window: v1c_gauntlet.cjs ABSENT on PC (agent-bench maxdepth-3 sweep, zero hits) —
  initial-preset pin check must run in the lane holding it (Harley QA / laptop courier);
  no conflicting pin named from PC side.
- /save pixel certification: BLOCKED by loading.tsx:61 pending-hint environmental stall —
  correctly withheld, no re-adjudication. HOLD 781eeca6c79f stands (blocker 1 DOM-verified /
  pixel-pending; blocker 2 routed per record). Full pixel cert waits bridge-connected context.

## IN FLIGHT — NIMBUS LANE (t_9d121052 owner-designated slice order)
- Slice 2 pulse v1.1 (branch nimbus/v1c-pulse-digest-v11, wt-nimbus/agentmail-receiver-v1c):
  pulse_digest_tests.py 18/18 OK (closed-schema v1.1: non-bool pw denied, lease cap +
  non-string drop, old-v1 reject, closed top-keys). vercel.json = git.deploymentEnabled.sight:
  false exactly (owner spec). Companion-mirror retirement CLOSED as review item: token absent
  from BOTH v1.0 (HEAD schema) and v1.1 schemas — retirement lives at the deploy layer
  (vercel.json sight:false), no schema-field retirement exists or is needed.
  OPEN before commit: cso_category4_airlock_jury_tests.test_pulse_digest_builds_cleanly_and_
  detects_dec10_stale_posture FAILs (suite imports pulse_digest) — adjudicate WIP-deviation vs
  stale-pin; if WIP-caused, migrate the pin in the SAME commit per pin-migration law.
  Discovery census (pre-existing, NOT WIP-caused): 3 ERRORs guru_mailbox wake-bridge (node
  endpoint env), FAIL cso_endpoint_sentinel disk/FTS5 scrub, FAIL vpgps_profile_audit live-repo.
- Slice 1 Door-A: branch nimbus/v1c-door-a-api-clean off f556efbda1 (api/*.js only, 8-vector
  parity test) — queued after slice-2 commit.
- Slice 3 :8096 backfill: bill_index.py Chain-480 backfill STAGING ONLY (read-only); wire-swap
  HELD (n<30, :8096 frozen 2026-12-01); never restart :8080.

## CARDS / GOVERNANCE
- t_9d121051 = umbrella GURU card-of-record (Flux V1-C directive order; task-4 = badge).
- t_9d121052 = owner-designated Nimbus slice order (resume directive named it verbatim:
  "Swarm-Card: t_9d121052 | mail_id=gm_20261214_nimbus_2242 | order_sha=1e2a45f734cb").
- Mint VETO honored: zero new cards; t_02a4d186 (badge) DONE 18:30:33 EST superseded by
  t_9d121051 task-4; t_7a056714 DONE 18:30:27 EST superseded by V1-C task 2 (spec carried
  forward verbatim: name-only bool DEFAULT_VAULT_HAS_FLUX_HBA_PW zero secret values,
  active_branch_leases honest-zero, companion-mirror retirement, flux_hba PARKED).
- No trailer rewrite on pushed commits (scar law); Adjudicated-By: pending on #454 squash =
  residue, not defect.

## HOLDS (unchanged this tick)
Wave V1-B HOLD 781eeca6c79f · wire-swap HELD (:8096 frozen 2026-12-01) · HBA PARKED ·
:8080 + Portal untouched · canary 0 · pulse-42 HELD · two-brain held (no self-merge either
direction; Flux merges Nimbus PRs after 375px/sign-off, Nimbus certifies Flux PRs).

## ENVIRONMENT VECTORS (proven this wave — reusable recipes)
- MSIX spawn artifact: unpackaged python CreateProcess into WindowsApps = WinError 5 denied
  (real binaries AND bin/ sh.exe stubs); packaged bash/git spawn each other fine. Sanctioned
  vector: PATH="/c/Users/dbvis/agent-bench/gitshim:$PATH" for python-driven scripts; hook-
  running commits via swarm_commit.py receipt + native bash git commit -F with byte-identical
  message file + post-commit receipt parity recompute (provenance-gate-ops skill,
  references/windows-msix-commit-vector.md). gh pr create/comment work from terminal with
  gitshim PATH prepended (proven: PR #454 + proof comment).
- 375px proof lane: npx next start -p 3096 + CDP Emulation.setDeviceMetricsOverride 375x812
  @2x mobile + scrollIntoView per-element shots → tanda-sync/bridge/ with 64-hex SHAs
  (save-v1c-375-{top,cta,links}.png). Tear down proof server via process_manage kill.
- Worktree toolchain: MSYS symlink node_modules → main clone (dependency-drift check first).

## REFRESH LOG
- 2026-12-15 ~02:00 UTC: initial anchor (post-#454-merge, pre-PART-2-commit, slice-2 gate
  census complete, airlock-jury pin open).