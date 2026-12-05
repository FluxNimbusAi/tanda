# TANDAHBS_CORE_SPEC_V0.1 — Flux lead, Nimbus co-author (2026-12-05)
Status: DRAFT for Flux gate. Math reuses the adversarially-closed Primitive #5 / #278 machinery (T1–T7 red-team, funding-graph clustering, lookback clawback) — HBS inherits those proofs rather than inventing new ones. Laptop node (§4 charter) red-teams every section named here.

## 1. Score domain
HBS(w) ∈ [0, 1000] per address, computed per EPOCH (7d) on NET SETTLED FLOW, published as a Merkle-committed state root (snapshot = balances, not tx-count — a zero-net loop produces an identical root to never having run).

## 2. Core formula
`HBS_e(w) = clamp( HBS_{e-1}(w) · λ^(Δe)  +  Σ_c  min(Δ_c, κ_c) · w_class(c) · g(w,c) )`
- `Δ_c` = net settled value for counterparty-cluster c this epoch (cluster-net law: same funding graph = same cluster; cycles net to zero by construction)
- `w_class` = counterparty class weight (§4 table): Verified Human 1.0 / BiStander 0.4 / Agent 0.15
- `g(w,c)` = graph fairness weight = f(distinct World ID counterparty, time-spacing, min economic friction) — anti wash-trading:
  - distinct-ID bonus: 10th+ epoch with same single counterparty decays ×0.5^n beyond 3
  - time-spacing: >2 settlements to same cluster inside 1h count once (2s collusion already zero-net via cluster law)
  - min economic friction: flows below $0.10 equivalent accrue 0 (dust farming dead; the DF bills stay real because they're REAL, but they accrue via distinct-ID + human class, not volume)
- `κ_c` = per-cluster per-epoch cap = 25 (bounded river dilution; scaling constant, laptop lane to sanity-check against reward budget)
- `λ^(Δe)` recency: λ = 0.97/epoch (~72% half-life ≈ 23 weeks) — longevity still matters, recent behavior dominates
- **Positive replacement:** penalties P (disputes lost, late exits, reversals inside lookback) attach to the SAME decay curve: `P_e = P_{e-1}·0.85^Δe` and any corrected dispute (resolution in good faith) halves remaining P at once. Repeated uncorrected same-class pattern within 4 epochs stops decaying (charter: "penalize only repeated uncorrected patterns").
- **Comeback trigger:** wallet returning after ≥8 dormant epochs with ≥4 consecutive clean epochs re-enters at `max(0, HBS_pre_dormancy · 0.5)` — the arc is celebrated, the old full score is not resurrected.
- **Cold start:** new wallet = HBS 0 + `n=low-history` flag (NOT a penalty); first 3 verified-human-counterparty settlements unlock full class weights. BiStanders build provisional HBS on behavior; verification converts pending→earned retroactively (one-time, capped so it can't be farmed by late verification).

## 3. Settlement inputs (all on-chain, all already emitted)
Signals read from: SeatAdded (4e34be87), BillInitialized (24dc5ada), clone BillCreated/settle/claimM logs + D1 refund receipts. Longevity = epochs since first settled bill. Completion rate = settled/(settled+expired-refunded). Clean exit = claim/refund without dispute entry. Dispute resolution = guardian verdict finality (post-V2 module — v0.1 treats disputes as absent, conservative zeros).

## 4. Class tables (charter §3 codified)
| Class | Identify | River rewards | Fee rate | Permissions |
|---|---|---|---|---|
| Verified Human | World ID proof attached to wallet (orb/cloud verified) | 1.00× accrual + full redemption | standard | human governance weight |
| BiStander (unverified human) | no World ID, human-shaped behavior graph | provisional 0.4× ledger (locked, not burned) — unlocks retroactively on verification | standard | full escrow access, zero governance weight |
| Bot / AI Agent | declared agent key or agent-shaped funding graph | 0 river share (never siphons human pool) | standard fees — they FEED the river | escrow rails unlimited; river claims structurally impossible |
Anti-impersonation: a BiStander cannot be a Bot by declaration alone — World ID absence + verified-agent signature are the only switches; a claimed-agent wallet that later proves human verification converts with its provisional ledger intact.

## 5. Neutrality clause (immutable)
"No wallet — including 0xb3d6c7745d84bcd845dbbc996994fe698dd171f8, the founder's personal World account — receives, is exempt from, or can modify any HBS input, weight, cap, decay, or redemption rule except by the public schedule in this spec. Founder history scores exactly as any wallet's: same classes, same caps, same decay. Any code path where an address literal influences a score, weight, or exemption is a defect by definition and a [GOVERNANCE_BREACH] if shipped."

## 6. Open items for the gate
1. κ_c and λ calibration vs river budget (needs token supply model from FORENSIC_AUDIT §4 — numeric not symbolic once canonical deploy lands).
2. Dispute module hook (V2 guardian) — v0.1 conservative-zero.
3. Sybil formal proof appendix: reduce "HBS gain without distinct-human net flow" to the closed cluster-net T-table — write the proof, not the prose.
4. Laptop red-team: cold-start friction UX + ES/PT/ID wording of class names (BiStander especially).
