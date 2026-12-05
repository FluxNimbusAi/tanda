# $TANDA Forensic Verdict + Canonical Spec v0.1 — Charter §2/§3 (Nimbus, 2026-12-05)

## 1. KEEP vs REBUILD — verdict: REBUILD BY DEFAULT (no legacy exists)
Question: does an existing Fusion $TANDA token contract require institutional legitimacy audit?
Answer, from disk + chain, every surface checked today:
- **Repos**: tanda-sync, c6-census-tanda, tandabill-website, fluxnimbusai-web — zero token-deploy receipts, zero ERC-20 named TANDA. `TandaRewards.sol` CONSUMES `IERC20 token` (constructor param); it mints nothing. `TandaBillV2.sol` tokens = USDC/WLD only.
- **Mainnet 480 config**: GURU_MASTER_DIRECTIVE (bridge, 2026-12-03) — "Permit2 Tokens: USDC + WLD only. **Never $TANDA.**" The one unknown address in that doc (0xaB7dFA7a…) is the World ID signer, not a token.
- **Chain census**: DEX480_LIQ_CENSUS_V2 (full pool census, 45 poolId candidates + LI.FI venue set) — no TANDA token, no TANDA pool; long-tail tokens are HUB2/ORO/ORB/SUSHI/GEMS/FUTX (game/ecosystem, unrelated).
- **Ops record**: $TANDA has always been documented as post-V1 (charter-aligned roadmap copy only on the website).

Consequence: the KEEP-audit clause is vacuously satisfied — there is no phantom to bless, no hidden tax/blacklist/ownership to inherit, and no excuse to delay. Charter §2b (clean canonical standard) is THE path, and it starts from absolute zero technical debt.

## 2. Canonical $TANDA — Community River standard, spec v0.1 (draft for Flux review)
Identity: name "Tanda", symbol "$TANDA" (EIP-712 display "Tanda"), ONE canonical unified supply.
- **Topology (recommended): canonical-480 + native-intent bridging, NOT multi-chain copies.** Single source of truth on World Chain 480 (where the escrow rails live); Base/Ethereum/Polygon/Solana via a provable lock-mint bridge (LayerZero OFT v2 or Chainlink CCIP — decision card needed; both institutional-grade, neither is pre-approved). Unified supply = 480 totalSupply is THE number; satellite supplies are mirrored, never independent.
- **Token law (480 canonical)**: fixed total supply at deploy, NO owner-picklable mint (mint role = immutable timelocked multisig or burned entirely in favor of programmatic river-accrual ONLY via TandaRewards), no burn-by-stranger, **zero transfer tax, no blacklist, no proxy** (deploy via CREATE2 deterministic, verified source on all explorers, MIT), reentrancy-guarded, Solidity 0.8.x + osaka, exact-blob provenance per swarm law.
- **Distribution rails**: fees from escrow (Glass Pipe) accrue 100% to the Community River (TandaRewards pool); human-verified rewards (§3 classes) stream from river, never from customer funds; OG wallet 0xb3d6c7…f8 excluded from ALL operational paths — charter §1 enforced at contract level (no admin, no mint, no clawback keys pointing at founder addresses).
- **Explore/verifiability**: verified on 480 + all satellite chains; the token's own page on tandabill.world states supply + rule-set in plain English (Glass Pipe transparency carried into tokenography).

## 3. TandaHBS v0.1 sketch (scoring spec skeleton — adversarial review is the laptop lane)
Inputs: on-chain escrow history (bills created/settled/refunded via SeatAdded 4e34be87 / BillInitialized 24dc5ada), verification class (Verified / BiStander / Agent), counterparty graph.
Laws inherited from the closed Primitive #5 / ADR-ESC-001 math (already red-teamed):
- cluster-net accrual on the FUNDING GRAPH (same funder/sponsor = same cluster — kills Sybil wallets; validated against T1-T7 incl. cross-epoch ping-pong)
- provisional-until-finalized + 3-epoch lookback clawback (kills river-farming)
- recency-weighted with clean decay: score = f(last 90d behavior) + 0.25·legacy, uncorrected repeats only compound penalties; corrections reset decay (comeback arcs celebrated per charter)
- new wallets = honest zero-history flag, not penalty (cold-start friction is the laptop UX red-team's §4 target)
- anti-gaming theorem: any flow that nets zero across a cluster adds zero HBS (invariant proof belongs in the spec's test matrix, reusing #278 red-team T-table).
OPEN (Flux decision needed): oracle for off-chain positive signals (grief-resolution, moderation) — recommend NONE in v0.1 (chain-only, ungameable first).

## 4. Next deliverables this lane
1. Flux ruling on bridge topology (OFT vs CCIP vs 480-only-v1) — decision card.
2. Canonical token contract draft (480) for institutional self-audit checklist §2.
3. HBS v0.1 formal spec + red-team T-table once Harley/Xixi attack review lands.
Forensics artifacts: this doc; census/permit2 citations above; bus chain: this commit.
