# HBS_SYBIL_PROOF_APPENDIX_V0 — reduction of "HBS gain without distinct-human net flow" to ADR-ESC-001's closed cluster-net table (Nimbus, 2026-12-05; Flux §6.3 GO, first audience = laptop adversarial pass)
Anchor: docs/ADR-ESC-001-ECONOMICS.md §"Primitive #5 defense: cluster-net accrual (T1–T7)" + §"Net-flow test spec (D0–D12 rows)" — this appendix adds no new machinery; it proves the HBS v0.2 formula cannot accrue in any case the locked net-flow table closes.

## Definitions (inherited, not re-derived)
- Funding graph G: wallet edges by common ancestor / shared first-funding (ADR cluster law). C(w) = w's connected component; human set H(C) = distinct World-ID-attested humans whose verified wallets sit in C (session-linked per World ID 4.0, A3 one-conversion rule).
- Epoch net flow of a cluster: Φ_e(C) = Σ value funded INTO C from outside C − value flowing out, settled-basis (funded events, not hops — A1).
- Accrual rule (v0.2 §2): an epoch's HBS credit pool for C is min(Φ_e(C)→per-wallet split, κ_c), weighted by counterparty class; within-C hops contribute 0 by construction.

## Proposition
For any wallet w and epoch e: ΔHBS_e(w) > 0 requires Φ_e(C(w)) > 0, which requires ≥1 distinct-human funding edge crossing ∂C from outside — no internal strategy (loops, cycles, fan-outs, timing) produces positive accrual.

## Proof by case-collapse against the T-table
- T1 self-loop A→A: Φ=0 (funded-in equals funded-out within C; A1 nets it).
- T2 cycle A→B→A (k hops): cycle space cancels; every transfer has both endpoints in C → Φ=0 regardless of k or value.
- T3 k-Sybil fan (1 funder → N wallets → pairwise): funder ∈ C, all receivers ∈ C, graph collapses to one cluster at funding time (ADR cluster law); accrual capped at funder's own history — the N−1 clones add 0 distinct H(C) and κ_c kills volume scaling.
- T4 sponsor tree (grant-in, spend-down): subsidy capped per cluster at grant time (ADR open item bound); recipient accrual attributed to grant edges, which are counted once at the root — the tree's leaf count is irrelevant to Φ.
- T5 dust farming (ε-flow across many pairs): min economic friction $0.10-equivalent floor (v0.2 §2) zeroes ε; floor ≫ gas cost per wallet makes repetition economically negative.
- T6 time-stacking (max volume just before epoch boundary): λ-decay is continuous per-day in the windowed sum, and RT-H3-style rolling 7d windows apply to mandates; discrete epoch-boundary games are already dead because Φ is a net, not a sum of gross.
- T7 colluding verified pair (two real humans ping-pong big volume): both H(C) distinct → allowed, BY DESIGN — this is real economic activity; the wash definition requires zero distinct-human net flow, which this fails. Distinguished from T3 by World-ID attestation, not by heuristics.
- (D0–D12 rows of the net-flow test spec are the executable acceptance for each case; every D-row with Φ=0 must output ΔHBS=0 — that table IS the unit test of this proposition.)
∎ (spec-level: holds under G's observability = on-chain funding edges only; off-chain funding is unprovable by ANY scoring system, hence cold-start bounds + κ_c cap bound the damage of invisible capital to ≤ one epoch per cluster.)

## Limits stated plainly (for the adversarial pass)
1. Proof assumes funding graph ≈ complete for same-orb multi-wallet: World ID 4.0 session-linking closes most gaps; orb-transfer (sold identity) remains the open surface → fold into Xixi blind-spot 6.
2. κ_c=25 symbolic per §6.1 DEFER-BY-DESIGN — proposition is parameter-free, which is the point: no numerics needed to prove zero.
3. Dispute-weight interaction: none (LOCKED conservative-zero) — proof scope stays clean until V2 guardian.

## Status
DRAFT-A. Audience order per Flux §6.3: Harley/Xixi adversarial pass FIRST (break it before it binds), then merges into HBS v0.3 as one ship with RT-H1..H5 + watermark vocabulary (craft-card:hbs-v03).
