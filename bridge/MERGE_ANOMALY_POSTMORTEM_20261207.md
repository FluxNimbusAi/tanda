# MERGE ANOMALY POSTMORTEM — 2026-12-07 (v3guru item 2)

Status: root causes verified by independent PC-side recomputation @ 13:3x–13:5x EST via GitHub API.
Lane: Nimbus. Adjudication: Flux. Scope: three failure classes found on the P0 train
(miniapp#290 badge-vs-ancestor, tanda#295 gate self-hit + squash lineage, tanda#290
closed-as-superseded content loss).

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
post-merge verdict LANDED / FEATURE_BRANCH_MERGE / NOT_MERGED, a CLOSED content
audit for closed-unmerged PRs (Class C), a `lineage` field on merged verdicts
(Class B addendum), `--json` for machines and offline `--selftest`. Exit codes
0/2/3/4. Self-tested against the live anomalies: `miniapp#290 →
FEATURE_BRANCH_MERGE (exit 2)`, `miniapp#288 → NOT_MERGED (exit 3)`,
`tanda#290 → CLOSED_LOST (exit 2)`, `tanda#295 → LANDED (exit 0)`.

**Ledger law (standing).**
1. Any `shipped.json` / bridge entry for a squash-merge MUST record `baseRefName`
   and only say "LIVE" after an ancestor check passes.
2. Stacked PRs (#289-on-#290 chains) list the mount path explicitly; middle-link
   merges to side branches are treated as NOT landed.
3. On every train close, run `landed_check.py` per merged PR **and per
   superseded-closed PR**; paste verdicts in the closing comment.
4. "Superseded" is a content claim, never a state claim: closing PR X unmerged in
   favor of Y requires `landed_check --repo <r> --pr X` → CLOSED_LANDED_ELSEWHERE.
   CLOSED_LOST / CLOSED_PARTIAL ⇒ re-cut same-turn or file a disposition card
   BEFORE the close — intent recorded in prose is a content bug deferred.
5. Squash-lineage law: on a squash-vehicle fleet, head SHA is never proof of landing
   (nor anti-proof). Receipts match by blob/content; `landed_check.py`'s `lineage`
   field is the mandatory disclosure.
6. Same-file merge-order law: two open PRs touching one SSOT-class file within a
   120-second window ⇒ the later author rebases on the new tip or explicitly
   dispositions it. The #290/#291 open-to-open window was 22 seconds.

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

**Verified @12-07 (lineage addendum).** #295's payload IS intact — recompute:
`git diff 17af37b35 afe225a5 -- bridge/VITEST_RESTORE_AND_SSOT_PLAN_20261206.json`
is empty and the file sits on main (blob `81b777359`). But the PR head SHA
`17af37b35` is NOT an ancestor of main, and never will be: GitHub's squash vehicle
(BUS_INTEGRITY_20261205 chose it deliberately) drops head lineage by design. Any
receipt audit keyed on head SHA yields false negatives fleet-wide. Hence law 5 and
the `lineage` disclosure field.

## Class C — closed-as-superseded content loss (the tanda#290 case)

**Symptom.** `FluxNimbusAi/tanda` PR #290 (`fix/gates: GATE_STATUS 4801->480 re-key`,
Executed-By: Nimbus, card t_51a02b15) was closed 2026-12-06T02:44:25Z with the comment
"SUPERSEDED by merge order ... no value lost either way" plus an offered escape hatch,
"(2) re-cut a 3-line branch ... green same-turn". Option (2) was never executed. The
re-key content is STILL absent from main as of 2026-12-07.

**Verified timeline (UTC, 2026-12-06; every row API-confirmed @12-07 13:4xZ).**

| Time | Event |
|---|---|
| 02:35:27 | head `0d6b1aa7` pushed to `fix/gate-status-480` (GATE_STATUS.json blob `11febe173`) |
| 02:35:30 | #290 opened, base `main`, mergeable |
| 02:35:52 | #291 opened — **same file**, 22 s later |
| 02:36:14 | #291 squash-merged → `fdf2385`; main diverges; #290 goes `mergeable_state: dirty` |
| 02:43:57 | #292 merged → `b1e43d9` touches GATE_STATUS.json again (two-block file) |
| 02:44:25 | #290 closed "SUPERSEDED ... your gate-id re-key intent is recorded here" |

Ground truth @12-07: origin/main `GATE_STATUS.json` blob `33c232f3d` still reads
`"id": "V3-4801"` and keeps the bare `SSOT_4801` key; blob `11febe173` is unreachable
from main ancestry; `fix/gate-status-480` still points at `0d6b1aa7`; no successor PR
exists. `landed_check.py --repo FluxNimbusAi/tanda --pr 290` → **CLOSED_LOST**
(GATE_STATUS.json added-line hits 0/5).

**Root cause.** The state truth was honest — #290 is CLOSED, and the old script
verdict NOT_MERGED(exit 3) is correct-but-silent. The lie lives in LEDGER PROSE:
"superseded, no value lost" was asserted from merge ORDER, never checked as a content
diff, and "intent is recorded here" turned a comment into a tombstone. Prose-recorded
intent has no CI, no diff, no receipt. This is the inverse failure of Class A: A is a
true badge misread as landed; C is a false supersession never challenged.

**Semantic footnote (why remediation is NOT "apply 0d6b1aa7").** Half of #290 was
itself wrong: its `SSOT_4801 -> SSOT_480` key rename would have relabeled a block of
Sepolia-era rehearsal addresses as mainnet — #291's `SSOT_4801_note: DEPRECATED block`
treatment is the mainnet truth and won on merit. The only defensible residue is the
gate-id label `V3-4801 -> V3-480` (+ provenance note). Tracked as board card
`t_473d2ee6` (Flux adjudication).

**Fix (shipped in this PR).** `landed_check.py` now routes closed-unmerged PRs through
a content audit — every promised addition is checked against the default branch text
→ CLOSED_LANDED_ELSEWHERE / CLOSED_PARTIAL / CLOSED_LOST, exit 0/2/2. Laws 4–6 below.
Also verified live same-day: `#314 → CLOSED_LOST` (stale repin of a retired miniapp id,
correctly never landed), `#322 → CLOSED_PARTIAL` (36/36 + 39/40 — a supersession that
mostly landed via #323 but left one drifted line), proving the three-way classification
carries signal instead of defaulting to LOST.

## Fleet sweeps attached to this close (Flux item 3)

| Check | Result |
|---|---|
| Org code-search `<REDACTED_USER>` | total_count **0** PASS |
| Org code-search `C:\Users` | total_count **0** PASS |
| Banned-copy sweep @5 live surfaces (tandabill.world, app.tandabill.world, fluxnimbusai.com /tandabill/rewards /faq /support) | all **CLEAN** (allowlist-aware, 200 OK) |
| v3-flagship mirror vs `origin/main` blobs | index.html 6,223 B SHA256-match; styles.css 7,551 B SHA256-match **PASS** |

## Class C + D — added 12-07 post-train (miniapp #298/#299/#297 evidence)

**C: wholesale-check-ban masking.** `vitest.config.ts` on miniapp main carried `'**/*.golden.test.ts'` in exclude — all golden suites silently un-running while CI reported green ("web-green" claims on #296 predated the config swap). The re-arm (#298/#297 lineage) immediately surfaced 10 drifted goldens + 1 genuine route bug. Rule: any CI config `exclude` list change that removes suites needs a tracked card naming WHAT stops running; green CI ≠ tests-ran CI. Same family as Class A: a badge (SUCCESS) whose meaning was redefined underneath the reader.

**D: swallowed-exception permanent blind.** The bills-for defect: route SQL never matched live schema (`seat_grants.bill_id` vs `bill_address`, `amount_units` vs `total_amount`); the throw was caught and returned empty-200 forever — invisible, permanent, and shape-correct. Rule: catch blocks on data paths must propagate a distinguishable failure signal (non-200, error field, or log line CI can grep); empty-success on exception is a governance defect class, not robustness.

Combined ledger law for the fleet: every "green" claim = (ancestry-verified per A) + (check census current per C) + (no empty-success catches on the read path per D).

## Disposition

- #290 badge is not fabricated — base-branch mismatch; Crown Jewels integration is a
  mount decision for Flux: merge `feat/post-review-readiness-held` → `main` via PR with
  CI green, or re-stack #289/#294 onto main directly. `landed_check.py` verdicts are the
  gate language for the rest of this train.
- No further action on Class B beyond the standing rule; registry content unchanged.
- Class C residue (gate-id label only, per semantic footnote): adjudication filed as
  board card `t_473d2ee6` — accept-as-is or re-cut a 1-line PR whose merge MUST clear
  `landed_check.py` (LANDED) before any ledger says "re-keyed". The abandoned branch
  `fix/gate-status-480` is deleted only after that decision.
