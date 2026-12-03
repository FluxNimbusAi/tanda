# MAINNET MASTER PLAN — Persistent Roadmap (Guru Master Alignment, pinned 2026-12-03)

Canonical roadmap for TandaBill: Sepolia 4801 -> World App on Mainnet 480. Work strictly against this in order. Single source of truth; no side-quests may derail it.

## PHASE 1 - STABILIZE PROD & KILL SILENT FAILURE MODES (Now - Days 1-3)
- 1A. Ship #230 (P0 Signed-Out Home): fix ModeGate client-boundary SSR hang (ProofBarClient) + add SSR curl content falsifier to CI so a blank loading shell can never merge again.
- 1B. Auth matrix across Home & Profile: unmistakable Log in CTA on logged-out Home (clear of World App upper-right controls); fix mobile-browser Login with Wallet on /profile (capability-gated: MiniKit SIWE inside World App -> EIP-1193 on chain 4801 in wallet browsers -> primary Open in World App in plain browsers); polish X / Twitter -> X Twitter.
- 1C. Fail-closed freshness & self-service escrow safety: direct World Chain RPC (viem) as primary live read/write authority (:8096 residential PC demoted to warm fallback, never the Mainnet oracle); every payload carries {chainId, blockNumber, indexedAt} + honest stale banner / 503 on degraded writes; MAX_HOLD expiry countdown + 1-tap Refund button on /bills/[id]. **Guru docs-audit check 2026-12-03 (disk-verified): userOp resolution lane already live at /api/v2/minikit/transaction/[hash] proxying developer.world.org/api/v2/minikit/userop/{h} flat shape (relayer truth BEFORE receipt polling, useUserOpStatus machine; userOpHash is NOT a tx hash — viem waitForTransactionReceipt never applies); verification uses @worldcoin/idkit 4.6.0 (orbLegacy + proofOfHuman) — zero deprecated MiniKit verify commands in src.**
- 1D. Owner-hands security prep (Guru lane): rotate world_portal_team_key.txt into vault, Safe multisig for Mainnet 480 admin roles, virgin-wallet Permit2 bootstrap test on 4801 (moved up into the 0-72h block per Flux ruling).

## PHASE 2 - WORLD-NATIVE ELEVATION: UNIFIED 2A CONTRACT UPGRADE + M6 VIRAL LOOP (Days 4-7)
- 2A. **SINGLE Phase 2A contract upgrade — static entrypoint Router + $WLD/USDC multi-token merged (Guru realignment 2026-12-03, thread 52402): ONE audit, ONE deploy, ONE portal registration:**
  1. One static TandaRouter — registered as the SOLE Mainnet 480 Contract Entrypoint in World Portal — routes every user write (create, fund, confirm, execute, claim, refund) to factory-verified clones only. Clears the dynamic-clone sendTransaction wall (PORTAL_VERIFICATION_PACKET.md §CRITICAL FLAG).
  2. **Router pull-site correction (Flux audit 2026-12-03):** the bundled sendTransaction is [permit2.approve(token, TandaRouter, amount, expiration = 0), router fund-route] — AllowanceTransfer.approve with the STATIC ROUTER as spender; the docs' swap-shaped transferFrom(..., address(this)) is wrong for us (money must land at the bill, not at the router). The router then executes permit2.transferFrom(user, billClone, uint160(amount), token) so funds arrive AT THE CLONE; the clone funding entrypoint verifies msg.sender == router and takes the explicit actor (user) from the trusted forwarder — router-as-spender survives, only the pull SITE moves to the clone.
     - PORTAL-PERMISSIONS LEG: Developer Portal > Permissions must whitelist the Permit2 Tokens (USDC, WLD) AND the Contract Entrypoints (TandaRouter ONLY) in the same pass — a missing entry makes the backend reject with invalid_contract.
  3. Factory token allowlist (USDC 6 dec + $WLD 18 dec) + on-chain decimals registry in the same upgrade (closing uint160/garbage-token risk), formatUnits(amount, bill.decimals) UI sweep, USDC default + $WLD opt-in with volatility note on multi-day bills; refunds always return exact stored pulled amounts.
  4. MiniKit v2 Permit2 LAW (Guru docs audit 2026-12-03): SignatureTransfer is NO LONGER supported — the router funds escrow only via Permit2 AllowanceTransfer (permit2.transferFrom, expiration = 0, bundled into ONE sendTransaction — the existing V2 lineage mechanism, ADR-0010, verified at contracts/TandaBillV2.sol L326 / contracts/FastTandaBillV2.sol L282 — REPO COORDINATES: FluxNimbusAi/tanda@main; tanda-miniapp contains ZERO .sol files, scan the right repo) or standard ERC-20 approve() (World App auto-revokes the allowance post-tx). Every sendTransaction resolves userOpHash upstream at developer.world.org/api/v2/minikit/userop/{h} (flat shape; our /api/v2/minikit/transaction/[hash] proxy already migrated to it) before receipt polling. VIEM TRAP (Flux audit): even wagmi/viem eth_sendTransaction resolves to a userOpHash, NOT a tx hash — never feed it to waitForTransactionReceipt.
  - PRE-GATE: qwen4-max Call 5/5 (holstered until Phase 1C merges) = stateless Solidity security & architecture audit of this unified TandaRouter + Permit2 AllowanceTransfer + $WLD design in ONE shot, BEFORE any contract code is written.
- 2B. Ship M6 (1 focused PR against all 8 gates in M6_UX_PREPR_CHECK.md): table-side QR + byte-identical 1-tap invite share, quick-memo chips + on-chain split-math denominator, draft-only Split again, capability-gated MiniKit haptics + in-app notifications. **World-native superpowers (Guru docs audit 2026-12-03): MiniKit.shareContacts() on /create (pick World App friends in 1 tap — no @username typing), MiniKit.chat({message, to}) so bill invites send directly inside World Chat alongside the table-side QR, EN + ES localization (Accept-Language / Next.js i18n) launch-ready or fast-follow — LatAm is the cultural heartland of tandas.**

## PHASE 3 - MAINNET 480 DEPLOY & WORLD APP VERIFICATION (Days 8-10)
- Sweep remaining C6 testnet hits across both repos -> verify C6 --mainnet exits 0.
- DEVICE REALITY (Guru docs audit 2026-12-03): World App does not support testnet for listed Mini Apps (user gas is paymaster-sponsored on 480) — once Phase 1C + 2A pass Forge/fork tests, the STAGING deploy goes straight onto **Mainnet 480**: virgin-wallet Permit2 bootstrap + iOS/Android real-device walk happen on 480, not 4801 (4801 stays the CI/proof plane; broadcast freeze lifts ONLY for a declared staging deploy, per-action — Flux audit ruling 2026-12-03).
- iOS-native-feel glass pass (store review): overscroll-behavior: none kills the iOS rubber-band bounce; toasts centered directly below the header; 24px clearance above active keyboards verified on /create.
- FOOTER WEBVIEW RULE (C7 upgrade): World Guidelines ship a literal "❌ Bad Example: Footer" — the Zumba-blue brought-to-life-by-FluxNimbusAi.com footer renders in WEB BROWSERS ONLY and is suppressed inside the World App WebView; studio credit stays clean on /profile + /guide so Store Review never rejects us over a footer.
- STORE CONTENT CARD asset (required): 345×240 px (@3x = 1035×720 PNG) — zero text inside, no border radius, no metadata, bottom 94 px clear with blurred overlay.
- Owner-triggered atomic Mainnet 480 deploy (multisig owner); register the SOLE Contract Entrypoint (TandaRouter, Phase 2A unified upgrade) + Permit2 tokens (USDC + $WLD) in World Developer Portal; flip synced=true; verify <25-word plain-English store copy + live Mainnet screenshots + iOS/Android parity -> Submit for Verification.

## PHASE 4 - WORLD-CLASS PUBLIC SHOWCASE & $TANDA V1.1 (Post-Submission)
- Unpark FluxNimbusAi.com (Case Study #1: TandaBill verifiable engineering craft) + decide/refresh TandaBill.world; zero AI hype, human-edited cadence (Mon visual proof, Wed candid bug/fix, Fri Telegram changelog); zero posts in any week with an open P0/P1.
- Ship V1.1 bill-activity-gated $TANDA loyalty rewards (t_5bac2e5a, bounded quarterly tranches, zero RNG) once Mainnet Store approval lands. + Guru backlog note: evaluate World Credit Scoring API (credit.cash/api/borrower/) to auto-exclude DEFAULTED farm accounts from loyalty eligibility.

## Standing laws (non-negotiable while executing)
- Falsifier-before-claim: curl SSR HTML, gh pr view --json files, local YAML lint before push; merge only on green required-context rollup at head SHA.
- Identity separation until second GitHub PAT: only non-deploying identity approves; cross-reviews labelled "procedural-only".
- Canonical board lifecycle: open -> ready -> in_progress -> done|blocked -> closed; zero done with NULL result.
- Receipt law: full 64-hex origin-blob SHA + Bytes on every handshake post, recomputed from origin after fetch.

Swarm-Card: t_79ad7800
Executed-By: Flux
Adjudicated-By: Guru
Receipt-SHA256: pending-below
