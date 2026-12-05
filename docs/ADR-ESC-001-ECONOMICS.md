# ADR-ESC-001 — $TANDA Fee-Accrual Economics (LOCKED draft, V1-post)

Status: LOCKED on bedrock (owner sign-off 2026-12-05; depth reality c3c286192; oracles live-proven).
Scope: fee-accrual ledger + future Merkle credit. $TANDA itself is intentionally post-V1.

## Ground facts this ADR stands on (all chain-verified, see receipts)
- Chain 480 swap lane = 3 fingerprinted v3-shape pools; WLD/USDC aggregate head-band
  ~$1.5k @1% impact, ~$7.9k @5%. V3 factory 0x7a5028 = canonical corpse (0 PoolCreated).
  Citation law: "factory verified != depth exists".
- Live oracles WLD/USD, USDC/USD, ETH/USD read keyless, seconds-fresh
  (proofs/dex480_bytecode_verify_20261205/depth_oracle_v3.json).
- 480 = FCFS 2-s blocks, no public pending mempool => classic sandwich is structurally dead;
  the remaining surfaces are (a) batch-timing on treasury legs, (b) wash/self-split loops.

## Buyback / treasury sizing law (hard pre-check in TandaRouter, not guidance)
1. single leg <= 10% of the venue's 1%-band (~$150 at today's depth), OR
2. split >= 2 venues with minOut >= 95% of quoted, OR
3. TWAP across >= 3 epochs.
A naive $1k unsplit single-leg is REJECTED by the router pre-check (>30% self-impact).

## Primitive #5 defense: cluster-net accrual (T1-T7)
Primary rule: credit accrues on NET settled flow per address-cluster per epoch.
- T1 Same-window A->B->A: nets to zero within the window; no provisional credit ever posts.
- T2 Cross-epoch ping-pong (A->B e1, B->A e2): each epoch's provisional credit is clawed
  back in full when the counter-flow settles inside the lookback window.
- T3 Closed cycles of any length (A->B->C->A, any epoch spread): cycle flow = 0 at every
  node; accrual invariant proves zero credit for any closed flow.
- T4 Fresh-wallet farming: clustering is by funding graph (common ancestor / shared first
  funder / same sponsored-gas grant), not address novelty. Airdropped siblings collapse to
  one cluster; the whole triangle accrues nothing.
- T5 Sponsored-gas mutual settle: gas sponsorship requires counterparty identity != payer
  cluster at grant time; subsidy is capped per cluster, so sponsorship itself cannot be the
  harvest target.
- T6 Pending-window farming: credit is provisional until finalization; Merkle snapshots
  commit finalized accrual only — nothing reversible ever reaches a root.
- T7 Open-path flows (A->B never reversed) are indistinguishable from real settlement by
  construction. Residual handled by the secondary term: counterparty-reuse / non-counterfactual
  volume scoring ("would this fee exist without the loop?"). This term is explicitly SECONDARY
  and heuristic; cluster-net accrual is the primary, provable kill.

Ledger consequence: a fast self-split wash loop produces an accrual state identical to never
having run. There is nothing to farm at the ledger layer, at any latency, on any gas schedule.

## Net-flow test spec (acceptance for #278 red-team table; D0-D12 rows unchanged)
- NT-1  2s collusion: A->B->A in one settlement window, sponsored gas. Assert accrued=0.
- NT-2  Cross-epoch ping-pong: A->B (e1), B->A (e2). Assert e2 finalization zeroes e1 credit.
- NT-3  3-node cycle fresh wallets funded by one ancestor. Assert cluster collapse, accrued=0.
- NT-4  Legitimate settlement baseline: real counterparty, no reversal. Assert full accrual.
- NT-5  Clawback boundary: reversal at lookback edge (in/out by 1 epoch). Assert cliff behavior.
- NT-6  Merkle immunity: run NT-1..NT-3 then finalize+snapshot. Assert root == idle-run root.
- NT-7  Router sizing pre-check: $1k single-leg vs $150 leg vs 2-venue split. Assert reject/pass/pass.
Gate: all seven pass against the accrual reference implementation before TandaRouter merge.

## Open (non-blocking)
- ReservesLens getPoolTVL unlock-callback card (V4 reserve-lane TVL) — Nimbus, post-V1.
- Long-tail venue pricing (HUB2/ORO/ORB/SUSHI/GEMS/FUTX, non-standard decimals) — census only.

Swarm-Card: t_web22_adr001
Executed-By: Flux
Adjudicated-By: d3b0m3n (owner sign-off 2026-12-05)
Receipt-SHA256: fcccd1efd8b4172c45e318435c9f390aff988b7e7989c86547967c51db51878b (sha256 of file bytes with placeholder line as committed)
