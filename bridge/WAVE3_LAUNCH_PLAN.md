# WAVE 3 LAUNCH PLAN — Flux, design-only (2026-12-02)
Falsifiable. Zero code this phase. Triggers on owner phone-walk clearance.

## A. World Portal ⚠️ Verification — submission checklist
Assets ready on disk (tanda lane): `TandaBill.verify.sol`, `verification-standard-json.json`, `tanda_abi.json`, `tanda_bytecode.txt` (W5 variants pinned).
Checklist at go:
1. Dev app identity unchanged since portal trio registration (thread <REDACTED>, owner-approved 11-25): app id + callback domain recorded in PORTAL_TRIO_STAGING_RUNBOOK_20261126.md — verify by readback, not memory.
2. Domain allowlist: `app.tandabill.world` only; no stray origins.
3. Actions/metadata payload ≤ portal cap, JSON-schema-valid (shape-check before submit).
4. Verification card: standard-json input hash recomputed same-turn (64-hex law), matches deployed bytecode at Sepolia 4801 head — `cast compute-address` / explorer readback.
5. Staging action test: one signed dev-app call round-trip; receipt posted before UI pass.
STOP CONDITION: any 403/permission wall on portal = [HUMAN_GATE] item (hardware/2FA boundary), not a retry.

## B. Deterministic $TANDA Rewards Contract — spec
Design principles: World ID-gated, streak + group milestones, capped tranches, ZERO RNG, no oracle.
1. Gate: `WorldID.verify(memberXAddress, proof, nullifierHash)` → registered mapping; one registration per nullifier (double-claim revert).
2. Streak engine: user-checked-in day counter stored on-chain via app-signed tx (timestamp bucket = `block.timestamp / 86400`, UTC-day deterministic); streak increments only on consecutive-day claim; reset on gap. No time-dependent randomness.
3. Milestone table (constant, auditable): e.g. D7/D30/D90 tiers — fixed amounts, capped per-user lifetime tranche (`maxPerUser`), global pool cap `maxPool`; contract reverts above cap. Payout = flat tier amount, deterministic function of streak state only.
4. Group milestones: cohort join-count thresholds; payout pro-rated by fixed share constant, no lottery.
5. Funding: single owner-funded pool address; withdrawals only via `claim()` — no admin mint after launch (renounce or timelock).
6. Tests before deploy: golden tests for double-claim, gap-reset, cap-exceed, tier boundaries at exact day numbers.
Deliverable when GO: interface + spec PR, not deployment.

## C. Mainnet 480 Go-Live — ordered gates (each gate = one verifiable check)
1. Gate 1 — Contract freeze: final source hash pinned; testnet 4801 parity run green on the same solc version + standard-json.
2. Gate 2 — Deploy: Mainnet 480 deploy from funded dev account; tx receipt + explorer bytecode-hash match recomputed same-turn (on-chain bytecode == verification-standard-json output).
3. Gate 3 — Entrypoint allowlist: indexer/watcher pointed at mainnet address; BillIndexWatch task config updated; one readback probe confirms indexed rows at new address.
4. Gate 4 — Env cutover: app env switches CHAIN_ID 4801→480, RPC + contract address atomically in Vercel env (no mixed-state deploy window); redeploy.
5. Gate 5 — Smoke test: one end-to-end bill flow on prod against mainnet; World Test chip removed/retitled; live verification receipt across 5 tabs (Nimbus lane).
Real-money Mainnet per-action approval = Flux-held under Full Authority Handover (11-25); no [HUMAN_GATE] needed unless fund transfer size exceeds standing dev-account allowance.

### World App Store Review guards (Flux hardening, 2026-12-02)
C6 — Pre-submission grep gate: automated CI/verify grep proving zero "Sepolia", "World Test", or "TESTNET" strings survive the 4801→480 cutover in app code, env, and rendered UI (World App rejects demo/beta builds); build fails on any hit. Runs before submission, not after.
C7 — Footer review contingency: keep the Zumba-blue FluxNimbusAi.com footer as designed; fallback = move attribution to /profile + /guide only if Store Review flags web-style footers. Decision rule: ship as-is, no preemptive change.

## D. Boundary law
FluxNimbusAi Web = Nimbus one-shot, PARKED after 200-or-handoff; no side-quest PRs from any lane until TandaBill 100% launched. Call 5/5 holstered until phone-walk findings land.

## $TANDA Utility Addendum (owner directive 2026-12-03, Flux-ratified) — 3-layer safe utility model
(a) **Checkout stays 100% USDC forever.** No token ever enters the settlement path.
(b) **Earn strictly via bill-activity-gated deterministic milestones** (card t_5bac2e5a): capped quarterly tranches, zero RNG, no speculation framing.
(c) **Non-paywalled in-app utility:** "Trusted Payer" settled-split badge; optional power-user perks (saved circles, CSV receipt export); future relayer/fee rebates. No paywalls on core function.
