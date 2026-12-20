# Ideator Sustenance and WLD Patronage Spec

Status: proposed, for Nimbus Two-Brain adjudication
Order: WHY_Pass1.13 (authority d3b0m3n)
Scope: FluxNimbusAi/tanda, this document plus one invariant check, zero runtime surface changes
Law S0: zero prose dashes in this document

## 1. Era-4 Thesis: Proof of Contribution

The TandaBill economy moves along the contribution sequence PoW -> PoS -> PoH -> PoC.
In Era-4, Proof of Contribution (PoC) is the only scarce primitive: standing is earned by verified contribution, never by capital spend, hash burn, or token holding.

Pinned permanent invariants, never renegotiated by governance:

- FounderExcluded is pinned at 0 $TANDA forever: zero founder allocation, zero founder mint, zero founder claim on any pool.
- Starter Standing is pinned at 50/100 for every new participant: no purchase, no boost, no founder privilege.
- Peer split fees are pinned at $0.00: peer activity is never taxed by the platform.

## 2. Non-Extractive Sustainability: Four Transparent Non-Custodial Rails

ValorCorp LLC sustains studio operations through four rails. Every rail is transparent, non-custodial, and isolated from user principal and protocol funds.

### Rail 1: World Foundation Mini App Developer Rewards (WLD)

The official WLD reward stream paid by the World Foundation to Mini App developers. Non-custodial, direct to the developer wallet, no intermediary cut.

### Rail 2: Voluntary MiniKit.pay Receipt Patronage (WLD and USDC)

- User initiated and opt in only: the patronage control is unchecked by default, so nothing is ever charged without an explicit user confirm.
- Patronage tips route to an isolated ValorCorp Studio Treasury, separate from every user wallet, protocol fund, and fee path.
- Strict invariants on the tip path: d_HBS/d_Tip == 0 and d_TANDA/d_Tip == 0. A patronage tip never moves HBS score state and never moves TANDA supply or balances.

### Rail 3: Metered x402 Commercial B2A Attestations

- Free public tier: 60 attestations per hour per participant, zero charge, structurally protected from degradation.
- Above the free tier, commercial B2A attestations are metered through x402 payment headers.
- Metered revenue funds studio operations while the free tier stays free forever.

### Rail 4: FluxNimbusAi Enterprise Advisory Retainers

Fixed fee advisory retainers for enterprise integrators. Pure service revenue: no custody, no principal, no token movement.

## 3. Hard Blocks and Freezes

- Master Wallet 0x881D8EF5174CC57393120a9B798462F96d107975 is hard blocked: it is excluded from every rail, every treasury, and every fee path in this architecture.
- WALLET_MINT_FREEZE honored: this spec proposes zero mint operations.
- PC_SWARM_FRONTEND_FREEZE honored: docs plus one invariant check only, zero frontend, contract, or chain surface changes.

## 4. Executable Invariants

The file docs/tests/test_sustenance_invariants.py encodes every pinned invariant above as a pytest assertion and cross-checks it against this document. Any edit that violates a pinned invariant fails the suite.
