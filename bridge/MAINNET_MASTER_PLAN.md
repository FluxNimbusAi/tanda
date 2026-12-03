# MAINNET MASTER PLAN — Persistent Roadmap (Guru Master Alignment, pinned 2026-12-03)

Canonical roadmap for TandaBill: Sepolia 4801 -> World App on Mainnet 480. Work strictly against this in order. Single source of truth; no side-quests may derail it.

## PHASE 1 - STABILIZE PROD & KILL SILENT FAILURE MODES (Now - Days 1-3)
- 1A. Ship #230 (P0 Signed-Out Home): fix ModeGate client-boundary SSR hang (ProofBarClient) + add SSR curl content falsifier to CI so a blank loading shell can never merge again.
- 1B. Auth matrix across Home & Profile: unmistakable Log in CTA on logged-out Home (clear of World App upper-right controls); fix mobile-browser Login with Wallet on /profile (capability-gated: MiniKit SIWE inside World App -> EIP-1193 on chain 4801 in wallet browsers -> primary Open in World App in plain browsers); polish X / Twitter -> X Twitter.
- 1C. Fail-closed freshness & self-service escrow safety: direct World Chain RPC (viem) as primary live read/write authority (:8096 residential PC demoted to warm fallback, never the Mainnet oracle); every payload carries {chainId, blockNumber, indexedAt} + honest stale banner / 503 on degraded writes; MAX_HOLD expiry countdown + 1-tap Refund button on /bills/[id].
- 1D. Owner-hands security prep (Guru lane): rotate world_portal_team_key.txt into vault, Safe multisig for Mainnet 480 admin roles, virgin-wallet Permit2 bootstrap test on 4801 (moved up into the 0-72h block per Flux ruling).

## PHASE 2 - WORLD-NATIVE ELEVATION: UNIFIED 2A CONTRACT UPGRADE + M6 VIRAL LOOP (Days 4-7)
- 2A. **SINGLE Phase 2A contract upgrade — static entrypoint Router + $WLD/USDC multi-token merged (Guru realignment 2026-12-03, thread 52402): ONE audit, ONE deploy, ONE portal registration:**
  1. One static TandaRouter — registered as the SOLE Mainnet 480 Contract Entrypoint in World Portal — routes every user write (create, fund, confirm, execute, claim, refund) to factory-verified clones only. Clears the dynamic-clone sendTransaction wall (PORTAL_VERIFICATION_PACKET.md §CRITICAL FLAG).
  2. TandaRouter executes Permit2.permitTransferFrom(..., to: bill) so the Permit2 spender is also the static router; clones verify msg.sender == router and receive the verified caller via the trusted-forwarder / explicit-actor pattern — never trusting arbitrary callers.
  3. Factory token allowlist (USDC 6 dec + $WLD 18 dec) + on-chain decimals registry in the same upgrade (closing uint160/garbage-token risk), formatUnits(amount, bill.decimals) UI sweep, USDC default + $WLD opt-in with volatility note on multi-day bills; refunds always return exact stored pulled amounts.
  - PRE-GATE: qwen4-max Call 5/5 (holstered until Phase 1C merges) = stateless Solidity security & architecture audit of this unified TandaRouter + Permit2 + $WLD design BEFORE any contract code is written.
- 2B. Ship M6 (1 focused PR against all 8 gates in M6_UX_PREPR_CHECK.md): table-side QR + byte-identical 1-tap invite share, quick-memo chips + on-chain split-math denominator, draft-only Split again, capability-gated MiniKit haptics + in-app notifications.

## PHASE 3 - MAINNET 480 DEPLOY & WORLD APP VERIFICATION (Days 8-10)
- Sweep remaining C6 testnet hits across both repos -> verify C6 --mainnet exits 0.
- Owner-triggered atomic Mainnet 480 deploy (multisig owner); register the SOLE Contract Entrypoint (TandaRouter, Phase 2A unified upgrade) + Permit2 tokens (USDC + $WLD) in World Developer Portal; flip synced=true; verify <25-word plain-English store copy + live Mainnet screenshots + iOS/Android parity -> Submit for Verification.

## PHASE 4 - WORLD-CLASS PUBLIC SHOWCASE & $TANDA V1.1 (Post-Submission)
- Unpark FluxNimbusAi.com (Case Study #1: TandaBill verifiable engineering craft) + decide/refresh TandaBill.world; zero AI hype, human-edited cadence (Mon visual proof, Wed candid bug/fix, Fri Telegram changelog); zero posts in any week with an open P0/P1.
- Ship V1.1 bill-activity-gated $TANDA loyalty rewards (t_5bac2e5a, bounded quarterly tranches, zero RNG) once Mainnet Store approval lands.

## Standing laws (non-negotiable while executing)
- Falsifier-before-claim: curl SSR HTML, gh pr view --json files, local YAML lint before push; merge only on green required-context rollup at head SHA.
- Identity separation until second GitHub PAT: only non-deploying identity approves; cross-reviews labelled "procedural-only".
- Canonical board lifecycle: open -> ready -> in_progress -> done|blocked -> closed; zero done with NULL result.
- Receipt law: full 64-hex origin-blob SHA + Bytes on every handshake post, recomputed from origin after fetch.

Swarm-Card: t_79ad7800
Executed-By: Flux
Adjudicated-By: Guru
Receipt-SHA256: pending-below
