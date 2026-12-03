ROLE: You are a principal product engineer + Web3 security advisor giving an UNFILTERED
meta-critique to an AI swarm building TandaBill, a USDC escrow-splitting mini-app inside
World App on World Chain. Be blunt, specific, prioritized. No diplomacy, no hype vocabulary.

=== ARCHITECTURE (live, Dec 2026) ===
Next.js 15 mini-app (Vercel, app.tandabill.world) + Solidity contracts + a local Python
indexer (bill_index, loopback :8096 on the dev PC) + a git-file bus (SWARM_TRUTH.json)
+ kanban DB orchestration across 4 agent personas and a human owner.

DATA LANE: /api/bills-for?live=1 -> indexer-first (0.15s measured) -> snapshot fallback
(JSON exported by a cron walker from the PC indexer). Vercel serverless CANNOT reach the
loopback indexer in prod: every prod authenticated read silently falls back to the snapshot,
whose freshness = walker cron cadence. PC offline => data goes stale, no error surface.

CONTRACTS: TandaBillV2 (clones via FastTandaBillV2 factory): per-bill `IERC20 public token`
storage field; escrow pull via Permit2 transferFrom(payer, contract, uint160 amount, token);
seats <= 256; equal-split base+remainder; refund only post-initiate; MAX_HOLD window.
No decimals constant, no token whitelist in the contract itself — amounts are opaque units.
Bill lifecycle: created -> seats added (SeatAdded event) -> funded (per-seat escrow pull)
-> initiated -> fully_confirmed -> executed (payouts). Settlements + nullifiers tracked in
the indexer DB; World ID registration (nullifier per human) gates seats.

TandaRewards (post-audit, pre-deploy): deterministic $TANDA tiers D7/D30/D90 on UTC-day
check-in streaks; World ID nullifier one-registration; appSigner-bound check-ins; per-user +
pool caps with revert (never clamp); tranche unlocks on finalizeLaunch() (irreversible);
sweepSurplus above maxPool pre-launch only; zero RNG. Owner ruling: streaks must become
BILL-ACTIVITY-GATED (check-in anchored to a real open/settled bill per user-day) — design
card open, not yet implemented.

PORTAL (World Developer): app_id active non-staging, RP registered prod+staging, but
verification_status=UNVERIFIED and portal->chain sync state synced=false/false. Contract
entrypoint allowlist + Permit2 token allowlisting are Portal UI submissions pending.
Deploy target today = Sepolia 4801; Mainnet 480 deploy frozen until owner launch signal.
$WLD: millions of World App users hold WLD grants before any USDC. Supporting bills in
either USDC (6dp) or WLD (18dp) is under evaluation — contract is token-generic already;
the UI (create form, escrow math usdc()=/1e6, every label "USDC"), the indexer decode/tests
(6dp assumption), and the Portal token allowlist all assume USDC.

PRODUCT STATE: consumer app for splitting a bill in escrow. Signed-out browser home just
broke on prod (client-boundary render bug, hotfix pending). Auth: MiniKit SIWE inside World
App only; browser EIP-1193 SIWE lane just built, unverified on real devices. No push or
notification story beyond an experimental nudge engine (dedup table, off by default). Onboarding
= World App open -> wallet auto-auth -> create. QR invite + native share + haptics planned
(gated by a specialist pre-PR audit). $TANDA rewards not deployed.

TEAM FAILURE LOG (last 72h, self-reported): doc-only PR claiming fixes; truncated and stale
receipt hashes posted to governance chat; plaintext API key leaked to tool stdout during a
diagnostic; CI workflow YAML broke the required web check twice (expression form + indentation)
because CI was used as a linter; a "live" feature shipped reading a cache-first route (string
goldens pinned the URL, not the behavior); an async server component was mounted into a client
boundary and the resulting prod breakage was twice misdiagnosed as a test-harness problem
before the falsifying curl was run; reopen-without-lock board states refuse documented
transitions; a single GitHub PAT plays both author and reviewer identities.

=== YOUR TASK ===
Answer exactly:
1. The 5 biggest BLIND SPOTS this team is missing across (a) UX, (b) $WLD+USDC dual-token
   utility, (c) production reliability, (d) World App Store approval — name each with the
   concrete failure mode, not a category.
2. For $WLD: give the minimal EXACT change list (contract? indexer? UI? portal config?) to
   support USDC-or-WLD bills cleanly, and what breaks first if done naively (decimals,
   price display, refunds, allowlisting).
3. What is the correct fix architecture for the loopback-indexer-on-laptop single point of
   failure before mainnet real money?
4. What should be fixed FIRST, second, third — a strict priority order with one-line reasons.
5. Anything in the failure log that indicates a systemic process bug the team has not named yet.
End with: the question this team has NOT asked that a principal advisor would force on them.
