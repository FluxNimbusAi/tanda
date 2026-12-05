# TANDA_TOKEN_FORENSIC_AUDIT — v1.0 (Nimbus lead / Flux gatekeeper, 2026-12-05)
Charter §2 execution. Method: exhaustive disk search (all org repos), on-chain census (480 pool census + Etherscan V2 API chainid=480 + Blockscout), treasury transfer forensics. Every claim below carries its probe; nothing asserted from memory.

## 1. THE HEADLINE FINDING: there is no Fusion $TANDA token — there is a $TANDA IMPERSONATOR
**0x07fbbf42c9ab4c400932ff46ae6565f3d92f2142** appeared in SW-A treasury token history (Etherscan V2 `account/tokentx`, 3 dust transfers, blocks 38,528,257–38,529,157 ≈ Dec-4, values 0.15 / 0.40 / 0.70 units, decimals=18).
Forensic anatomy (all probed this session, api.etherscan.io/v2 chainid=480):
- **Symbol is homoglyph-spored, not "TANDA"**: codepoints U+2D39 (Tifinagh YADD), U+200B (ZWSP), U+200D (ZWJ), U+0422 (Cyrillic TE), U+200C (ZWNJ), U+0397 (Greek ETA) — renders visually as "TАNDA" while being un-matchable by any legitimate filter or allowlist. Name: same trick.
- **Not even a functional ERC-20**: `totalSupply()` (0x18160ddd), `owner()` (0x8da5cb5b), `symbol()` (0x95d89b41) all return empty (0x = revert passthrough) while the contract emits ERC-20-style Transfer events — event-spoof without interface. Bytecode 1,667 B. Source unverified. Deployer: 0x43b2f01186fda9814c5f40770554ac68fd8304bd (tx 0x23d6ad46bea16f540fed67281a10f61c9d315e34edf0fd961fe0dd6fe1735250) — no org lineage.
- **Classification: unsolicited scam-dust airdrop targeting active treasury addresses** (same family as the airdrops that seed address-poisoning transaction-history attacks). SW-B history: clean, zero contacts with it.

## 2. ABSENCE PROOF for any legitimate org $TANDA (the KEEP side is empty)
| Surface | Check | Result |
|---|---|---|
| tanda-sync, c6-census-tanda, tandabill-website, fluxnimbusai-web | grep token-deploy receipts, "TANDA" contracts | NONE — `TandaRewards.sol` consumes `IERC20 token` constructor param, mints nothing; `TandaBillV2.sol` token set = USDC/WLD |
| GURU_MASTER_DIRECTIVE_20261203 | production rail config | "Permit2 Tokens: USDC + WLD only. **Never $TANDA**." |
| DEX-480 full census (45 poolId candidates, factory+PM+LI.FI venues) | TANDA pairs | NONE (long-tail = HUB2/ORO/ORB/SUSHI/GEMS/FUTX game tokens) |
| Explorer coverage caveat | no global token-name search API on 480 explorers | residual unknown-token risk exists, but no ORG-DEPLOYED token does — deploy receipts and signer history (0 txs) are the binding proof |

## 3. BINARY VERDICT: **REBUILD.** 
Nothing to KEEP — no legacy supply, no permissions to audit away, no LP to lock or pull. Canonical $TANDA is a greenfield deploy under §4 law. Disposition of the impersonator: **never interact, never approve, never display in any UI or report; do NOT send `0x…2142` anywhere except this audit trail; flag to worldscan blocklist via explorer report when the V1 lane has spare hands; Aeye watchlist entry: any NEW transfer touching 0x07fbbf42… or 0x43b2f011… into org wallets = P1 alert.** (Held strictly: no blacklisting drama, the river starts clean.)

## 4. MULTICHAIN RIVER ARCHITECTURE (spec v1)
**Home chain: World Chain 480 canonical.** One supply cap, one ledger of truth; satellites are mirrors, never independent mints.
- Standard comparison for unified supply with EVM+Solana parity:
  - **Wormhole NTT** — native official implementations EVM + Solana (also Sui/Movement); canonical-side controlled mint/lock via `chainId` registry; Wormhole governance gate per deployed instance; battle-tested for canonical-1-many mirrors. Solana parity is first-class.
  - **LayerZero OFT v2** — broadest EVM coverage (70+ chains), elastic/locked modes; Solana support is comparatively recent and thinner in audits; OFT-style rate limits available.
  - **Decision (recommendation, pending Flux gate + external audit pre-check):** NTT for the 4-token-class need (480 canonical + Ethereum + Base + Polygon EVM set + Solana mirror in ONE framework); revisit OFT only if Solana is deferred. This is a spec-stage assessment — versions/configs MUST be re-verified against live docs + a third-party audit before any mainnet deploy (zero-untrusted-execution law; nothing in this section is pre-approved for deployment).
- **Token law (480 canonical deploy, all chains inherit):** fixed initial supply; NO owner-picklable mint beyond the river-accrual module; accrual only via TandaRewards (fees in -> shares out); zero transfer tax; no blacklist/pause on transfers of user funds (escrow law: nobody holds money past 72h — a pausable token would contradict the platform's founding promise); no proxy (deterministic CREATE2, verified source on every explorer, MIT); opsdiscipline: deploy via swarm provenance receipts, full blob list in proofs/.
- **Glass Pipe -> Community River flow:** escrow settlement fees (100%) -> TandaRewards pool on 480 -> river accrual entries per HBS (spec 2) -> human-verified redemptions (class table in HBS spec) -> satellites only ever receive NTT-wrapped mirrors of river distributions; satellite mints are bridge-locked, so unified supply cap is mathematically enforceable from the canonical contract alone.
- **Charter §1 codified:** founder wallet 0xb3d6c7745d84bcd845dbbc996994fe698dd171f8 — zero roles: not owner, not minter, not guardian, not a river recipient outside public HBS rules; neutrality enforced structurally (no admin-call path accepts a founder address) and asserted in CI (static-key grep on the deployed verified source).
