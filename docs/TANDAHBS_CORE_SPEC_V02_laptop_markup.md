# TANDAHBS_CORE_SPEC_V0.2 — DRAFT-MARKUP (laptop red-team fold, for PC write-lane)

Status: DERIVED from V0.1 (bus `4dfa0c6`, sha recompute pending on commit) per Guru ruling item 2. This file is the laptop lane's complete V02 draft: V0.1 text (unchanged where sound) + Harley's five structural counters folded inline + World ID 4.0 / ZK-tier / mutual-partial-release anchors. PC lane commits as `docs/TANDAHBS_CORE_SPEC_V02.md` after Flux gate. Anchor spec: OWNER directive 2026-12-05 item 2.

---

## 1. Score domain (unchanged from V0.1)
HBS(w) ∈ [0, 1000] per address, computed per EPOCH (7d) on NET SETTLED FLOW, published as a Merkle-committed state root (snapshot = balances, not tx-count — a zero-net loop produces an identical root to never having run).

## 2. Core formula (V0.1, with Harley A1/A2 sharpeners inline)
`HBS_e(w) = clamp( HBS_{e-1}(w) · λ^(Δe)  +  Σ_c  min(Δ_c, κ_c) · w_class(c) · g(w,c) )`

- `Δ_c` = net SETTLED VALUE for counterparty-cluster c this epoch (cluster-net law: same funding graph = same cluster; cycles net to zero by construction). **[A1-INLINE]** `Δ_c` is computed from **net funded value** per cluster per epoch — never gross bill volume, never event count. A cluster whose net flow across any rolling 3-epoch window ≈ 0 accrues ≈ 0 regardless of how many bills cleared inside it. This kills the "pay epsilon friction as the price of reputation" variant of wash farming: net-negative epsilon is still ≈ zero-value, so farming it buys nothing.
- `w_class` = counterparty class weight (§4 table): Verified Human 1.0 / BiStander 0.4 / Agent 0.15 (unchanged).
- `g(w,c)` = graph fairness weight (unchanged V0.1): distinct-ID bonus, time-spacing (2s collusion already zero-net), min economic friction.
- **Micro-band soft cap [A1-INLINE]:** Δ_c contributing to HBS is computed per VALUE BAND — micro (< $15), routine ($15–$200), significant ($200–$2k), milestone (> $2k). A wallet's HBS is a band-matrix sum; climbing in one band does not lift reputation across all bands. Micro-band wash farmers cap out as "reliable micro-band" and buy nothing in significant/milestone tiers.
- `κ_c` = per-cluster per-epoch cap = 25 (unchanged; calibration still open to river budget).
- `λ` recency λ = 0.97/epoch (unchanged).
- **Positive replacement (V0.1) + [A2-INLINE] value-proportionate correction:** penalties P attach to the same decay curve: `P_e = P_{e-1}·0.85^Δe`; a corrected dispute (resolution in good faith) halves remaining P at once. **[A2]** A correction resets/decays a PENALTY ONLY IF it is **value-proportionate to the defaulted value**: corrective good ≥ 50% of the defaulted amount AND the root pattern changed (different counterparty-set or value band). Tiny completions accumulate as positive evidence but NEVER resurrect fast-decay of a real default (closes default→micro-completion alternation). Repeated uncorrected same-class pattern within 4 epochs stops decaying (charter, unchanged).
- **Comeback trigger (V0.1, unchanged):** wallet returning after ≥8 dormant epochs with ≥4 consecutive clean epochs re-enters at `max(0, HBS_pre_dormancy · 0.5)` — celebrated arc, no full resurrection.
- **Cold start (V0.1, unchanged):** new wallet = HBS 0 + low-history flag (NOT penalty); first 3 verified-human-counterparty settlements unlock full class weights.

**[A3-INLINE] Conversion gate — per-wallet, no inheritance:**
- BiStander provisional ledger (0.4×, locked, not burned) converts to earned **exclusively on that exact wallet's own World App verification**. No delegation of verification class across addresses; one human = one World ID = one conversion path. Unverified wallets withdraw bot-tier (fee-flow) value at most; human Community-River value requires the wallet's own attestation.
- World ID 4.0 anchors [OWNER V02]: verification binds to **session_id continuity** (persistent proof across sessions), **genesis_issued_at** (Orb longevity — older verification is a stronger attestation, not just "verified"), and **multi-key recovery** (lost-key rotation preserves the human's session continuity instead of resetting to cold start). Recovery that rotates keys WITHOUT a new orbital attestation retains the wallet's HBS history; the human-registered flag survives only through session_id.
- **ZK tier attestations:** class proof may be presented as zero-knowledge attestations (prove "Verified Human with longevity ≥ X epochs" without revealing the raw World ID). Reward tier and HBS class both accept ZK-form proofs; the score input is `class + attested_longevity_ge`, never the raw identifier.

## 3. Settlement inputs (V0.1) + [A4-INLINE] attribution-first law
Signals read from: SeatAdded (4e34be87), BillInitialized (24dc5ada), clone BillCreated/settle/claimM logs + D1 refund receipts. Longevity = epochs since first settled bill. Completion rate = settled/(settled+expired-refunded). Clean exit = claim/refund without dispute entry.

**[A4 — new law, dignity floor]**
1. **Attribution-first:** every HBS event records ROLE + exact action — funder-funded / confirmer-confirmed / executor-executed / claimer-claimed / owner-refunded. Score is derived from attributed events; no stored un-attributed "bad" at bill granularity.
2. **Refund-path exemption:** on `refundSettlement` (MAX_HOLD), the bad keys to the party whose inaction caused the timeout per the funding/confirm log; ALL conforming parties receive a neutral event, never a bad. The honest user in a circle with a stalled griefer loses nothing.
3. **Pattern-based auto-relief:** if a wallet receives a bad where the contra party has its own pattern of defaults, the victim's bad is voided for scoring within the window — zero-friction, no appeal spam channel. One-off G does not trigger relief; serial griefers poison only themselves.
4. **Grief-by-claim-abandon:** late claim caused by another party's non-confirm (window not elapsed) attributes to the non-confirmer, not the claimer.

## 4. Class tables (V0.1) + [A5-INLINE] human-delegated-agent mode
| Class | Identify | River rewards | Fee rate | Permissions |
|---|---|---|---|---|
| Verified Human | World ID proof attached to wallet (orb/cloud verified) | 1.00× accrual + full redemption | standard | human governance weight |
| BiStander (unverified human) | no World ID, human-shaped behavior graph | provisional 0.4× ledger (locked, not burned) — unlocks retroactively on verification | standard | full escrow access, zero governance weight |
| Bot / AI Agent | declared agent key or agent-shaped funding graph | 0 river share (never siphons human pool) | standard fees — they FEED the river | escrow rails unlimited; river claims structurally impossible |
| **[A5] Human-Delegated Agent** | Verified Human wallet + explicit runtime "bot-assisted" flag per settlement (human attestation retains the wallet class) | **human multiplier applies ONLY to human-attested actions;** bot-assisted volume earns reliability but not the human river multiplier | standard + optional enterprise/API tier (open-book infra rail) | full escrow + bounded spending rules the Human sets |

Anti-impersonation (V0.1, unchanged): a BiStander cannot be a Bot by declaration alone — World ID absence + verified-agent signature are the only switches; a claimed-agent wallet that later proves human verification converts with its provisional ledger intact. **[A5-INLINE]** A human-delegated agent is NOT a new class switch — the wallet stays Verified (the human's attestation); the per-settlement bot-assisted flag is recorded for score attribution, so an LLM executor cannot harvest human-tier rewards on unattested actions.

**Mutual partial release [OWNER V02]:** for ≥ $15,000 contractor milestones, settlement supports **mutual partial release** — incremental escrow release per both-signed milestone tranche instead of all-or-nothing. HBS class weights apply per tranche; a contractor's reliability on earlier tranches is positive evidence for the next, and a client's release cadence is recorded as attribution-first input (protects the honest contractor from "paid-in-full" credit being claimed while funds sit unreleased).

## 5. Neutrality clause (immutable — V0.1, unchanged)
"No wallet — including 0xb3d6c7745d84bcd845dbbc996994fe698dd171f8, the founder's personal World account — receives, is exempt from, or can modify any HBS input, weight, cap, decay, or redemption rule except by the public schedule in this spec. Founder history scores exactly as any wallet's: same classes, same caps, same decay. Any code path where an address literal influences a score, weight, or exemption is a defect by definition and a [GOVERNANCE_BREACH] if shipped."

## 6. Open items for the gate (V0.1 + V02 additions)
1. κ_c / λ calibration vs river budget (unchanged) — numeric still symbolic until canonical deploy.
2. Dispute module hook (V2 guardian) — V0.1 conservative-zero; V02 adds attribution-first plumbing (§3) so the hook attaches cleanly later.
3. Sybil formal proof appendix (unchanged: reduce to closed cluster-net T-table).
4. Laptop red-team: cold-start UX + ES/PT/ID class-naming wording (BiStander especially) — Xixi lane deliverable.
5. **[V02]** World ID 4.0 migration path: session_id continuity must be verifiable without trusting a client-supplied value — the attestation comes from the Orb/cloud verification endpoint, not from wallet input (avoid oracle-injection by design).
6. **[V02]** Mutual partial release: define tranche predicate + release-oracle honestly (chain-only release events in v0.2; off-chain milestone oracle deferred to v0.3 with the same attribution-first discipline).

## Receipts
- This markup: laptop-authored draft for PC commit; receipt sha256-LF computed at write on the laptop copy.
- Dependencies: PC lane commits as docs/TANDAHBS_CORE_SPEC_V02.md; Flux gate; Xixi UX copy pass; Nimbus ERC-8004 feasibility lands alongside.