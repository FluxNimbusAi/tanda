# MERGE ANOMALY POSTMORTEM — 2026-12-07 (v3guru item 2)

Status: root causes verified by independent PC-side recomputation @ 13:3x EST via GitHub API.
Lane: Nimbus. Adjudication: Flux. Scope: two novel failure classes found on the P0 train.

## Class A — badge-vs-ancestor lie (the miniapp#290 case)

**Symptom.** `FluxNimbusAi/tanda-miniapp` PR #290 shows MERGED while its payload
(Crown Jewels mount, multi-RPC fallback, WLD witness UI) is absent from `main`.

**Verified facts.**
- `main` tip at verification: `54a7bcad3` — `feat(perf): live-status fastpath (#293) [GATE-A GO]`.
- #290 `merged_at = 2026-12-07T06:01:31Z`, `merge_commit = dbfdea597b3a15049143366ed7603c889e1a71eb`.
- #290 `base = feat/post-review-readiness-held` — NOT `main`.
- API compare `dbfdea597...main` → status `diverged` (behind_by 5 / ahead_by 11): merge commit is **not an ancestor of main**.
- Compare `main...feat/post-review-readiness-held` → diverged (11 commits on the feature branch never reached main).
- Companion stacking: #289 is OPEN with `base = feat/crown-jewels-cx` — a stacked chain whose middle link got merged to a side branch.

**Root cause.** The merge was legitimate but the *reading* was not: "MERGED" is
base-agnostic in GitHub. Our ledgers (verbal + bridge cards) treated badge == landed.
The fleet carries no step that re-verifies ancestry against the default branch.

**Fix (shipped in this PR).** `scripts/landed_check.py --repo <r> --pr <n>` —
post-merge verdict LANDED / FEATURE_BRANCH_MERGE / NOT_MERGED with exit codes.
Self-tested against the anomaly: `#290 → FEATURE_BRANCH_MERGE (exit 2)`,
`#288 → NOT_MERGED (exit 3)`.

**Ledger law (standing).**
1. Any `shipped.json` / bridge entry for a squash-merge MUST record `baseRefName`
   and only say "LIVE" after an ancestor check passes.
2. Stacked PRs (#289-on-#290 chains) list the mount path explicitly; middle-link
   merges to side branches are treated as NOT landed.
3. On every train close, run `landed_check.py` per merged PR; paste verdicts in the
   closing comment.

## Class B — ssot gate self-hit (the tanda#295 case)

**Symptom.** PR #295 (`bridge(plan)`, merged 2026-12-06T11:35:22Z) — the PR that wires
the SSOT parity gate — triggered the gate's own ban registry: it enumerated the banned
strings literally inside its plan prose (and the plan itself documented that a golden
test asserted banned copy). Prohibition text = violation text.

**Root cause.** `scripts/ssot.json` `banned_terms` are matched as plain substrings.
Meta/law-describing text quoting the registry hits the registry. The
`allowlist_patterns` list covers copy-phrases ("no streaks", etc.) but has no
mechanism marker for registry-quoting documents.

**Standing rule (adopted).** Docs under `bridge/` or files whose path contains
`ssot`/`VOCABULARY` may reference registry tokens ONLY in escaped form
(`12\u00a2`-style) or inside fenced blocks labeled `meta`; raw quoting in user-visible
surfaces remains a hard fail. Escalation for future self-hits: fix the *scan scope*,
never dilute the registry.

## Fleet sweeps attached to this close (Flux item 3)

| Check | Result |
|---|---|
| Org code-search `dbvis` | total_count **0** PASS |
| Org code-search `C:\Users` | total_count **0** PASS |
| Banned-copy sweep @5 live surfaces (tandabill.world, app.tandabill.world, fluxnimbusai.com /tandabill/rewards /faq /support) | all **CLEAN** (allowlist-aware, 200 OK) |
| v3-flagship mirror vs `origin/main` blobs | index.html 6,223 B SHA256-match; styles.css 7,551 B SHA256-match **PASS** |

## Disposition

- #290 badge is not fabricated — base-branch mismatch; Crown Jewels integration is a
  mount decision for Flux: merge `feat/post-review-readiness-held` → `main` via PR with
  CI green, or re-stack #289/#294 onto main directly. `landed_check.py` verdicts are the
  gate language for the rest of this train.
- No further action on Class B beyond the standing rule; registry content unchanged.
