# TANDABILL — GURU MASTER DIRECTIVE & MAINNET VALIDATION CHARTER

- **Date:** 2026-12-03
- **Authority:** Owner (@d3b0m3n) + Guru (Gemini)
- **Applies To:** Flux (@ValorEthosBot), Nimbus (@FluxHermesSubBot), and all qwen4-max audit allocations
- **Repositories:** FluxNimbusAi/tanda, FluxNimbusAi/tanda-miniapp, FluxNimbusAi/tandabill-website, FluxNimbusAi/fluxnimbusai-web
- **Supersedes:** Ad-hoc chat instructions and conflicting cron prompt fossils. Pin a pointer to this document in bridge/SWARM_TRUTH.json.

## 1. Mission Truth & Hard Scope Freeze

You have built ~85% of a genuinely world-class World App Mini App:

- **Merged & Live on tanda-miniapp@main (534d4a04):** Front-door P0 fix + static client-boundary AST guard (#230/#231), capability-gated Auth Matrix (#232), direct World Chain RPC primary read plane + 503 fail-closed StaleBanner + MAX_HOLD expiry countdown & 1-tap refund (#234), and M6a core UX (#235: byte-identical QR/share, quick-memo chips + on-chain split-math denominator, draft-only Split-again, capability-gated haptics).
- **Merged on tanda@main (e634ae65):** TandaRewards.sol (#254–#256, deferred to V1.1), MAINNET_MASTER_PLAN.md, PORTAL_VERIFICATION_PACKET.md, and the consolidated dual qwen4-max Phase 2A audit (#259–#261).
- **Live & Parked:** https://fluxnimbusai.com (HTTP 200).

**The Single Objective Now:** Move TandaBill cleanly from Sepolia (4801) to unquestionable World App Store verification and approval on World Chain Mainnet (480) as World App's human-verified USDC + $WLD escrow rail.

**Hard Scope Freeze Law:** Until Submit for Verification is clicked on Mainnet 480, zero engineering time goes toward $TANDA rewards contracts, fluxnimbusai.com redesigns, tandabill-website overhauls, social content publishing, or unrequested features. Every cycle goes strictly to the 6-step critical path in Section 5.

## 2. Swarm Performance Audit & Mandatory Operating Upgrades

Both lanes have proven high craft: recomputing hashes from origin blobs, measuring real latency (0.15s via indexer rung), killing assumed-false premises before bytecode (PERMIT2 address, expiration=0 revert), and running clean forensic root-cause analysis on the 06:49 cmdkey incident.

However, five structural bottlenecks have consumed disproportionate time and caused avoidable outages. All five end today:

### 2.1 Kill Control-Plane Overhead & Fix the :00 Cron Pile-Up

Between 01:15 and 07:00 EST today, two 5/5-green PRs (#234, #235) sat unmerged for six hours while 15-minute crons fired 20+ no-op ticks, opened PRs just to edit last_tick, fought stale local checkouts, and triggered the 06:49 cmdkey overwrite. At 08:00 EST, three crons (755ee8b49f06, 1c7297ffe2a7, a2b3c4d5e6f7) all crashed with interrupted from colliding on minute :00.

**New Cron Law:**
1. Throttle continuity/builder loops to every 2 hours, read-only health checks.
2. Ban no-op bus commits. Only write to bridge/SWARM_TRUTH.json when a PR opens, merges, fails CI, or advances a milestone phase.
3. Stagger minute offsets (:07, :23, :41) so no two jobs fire concurrently. Move the canonical WCM shape-only tripwire (755ee8b49f06) to minute :07; keep Nimbus's retired duplicate (df5c572ae2ae) disabled.

### 2.2 Demote kanban.db — GitHub Issues & PRs Are the Sole Blocking Ledger

Stop spending turns debugging SQLite orphan locks, NULL --result archaeology, open-state CLI refusals, and phantom card IDs.

**New Ledger Law:** For the push to Mainnet, GitHub Issues, PRs, bridge/MAINNET_MASTER_PLAN.md, and bridge/SWARM_TRUTH.json are the authoritative work ledger. If kanban.db cards are still used by commit hooks, mint/close cleanly only on real PR events—never close a card done before the PR actually merges, and never block engineering on SQLite housekeeping.

### 2.3 Play to Each Model's Real Architecture (Role Isolation)

| Lane | Core Strengths to Maximize | Non-Negotiable Guardrails |
|---|---|---|
| **Nimbus** (Cloud 1M Builder, Verifier, Bus Keeper) | Multi-file implementation, Forge/vitest/Playwright glass verification, automated AST/behavior goldens, forensics, canonical bus maintenance. | 1. **3-Command Pre-PR Gate (Mandatory):** Before opening/updating any PR, run locally: (a) YAML/lint check (js-yaml on workflow edits—never lint via CI), (b) `gh pr view --json files` / `git diff --stat` to confirm claimed edits are actually in the commit, and (c) post-hydration DOM verification for UI changes. 2. Explicit path staging only (`git add -A` permanently banned). 3. Always return shared clones (tanda-sync) to main immediately after pushing. 4. Checkpoint long verification sessions to disk before context compaction. |
| **Flux** (Local Architect, Adversarial Auditor, Merge Governor) | Catching deep logic/economic/security invariants (I0 streak coincidence, :8096 oracle flaw, ci.yml parse error, doc-only PRs) and governing merges cleanly. | 1. Keep turns short and surgical (at most 5 tool calls per turn) to prevent iq2_xs identical_call_streak_halt loops. 2. GitHub-API-only for reviews & merges: Always pass explicit `--repo FluxNimbusAi/tanda` or `--repo FluxNimbusAi/tanda-miniapp` (never scan the wrong repo; never fight local worktrees). 3. **No Artificial Press Deadlocks:** Once a milestone PR is green on all required contexts ([web, Vercel] on miniapp; [foundry, python, changes, provenance, reproducible-build, c6] on tanda) with zero open defects, squash-merge immediately without waiting for a separate owner go-ahead. 4. (Owner Rig Upgrade Note: Moving Flux off 2-bit iq2_xs to a 4-bit quant Q4_K_M / UD-Q4_K_XL on the 3-GPU box is queued to eliminate tool-syntax stalls.) |
| **qwen4-max** (Flagship Adversarial Lens) | High-leverage pre-code Solidity/architecture audits and final store-review audits. | 1. Phase 2A spec audit is CONSUMED (#259–#261)—do NOT re-spend on Phase 2A specs. 2. Reserve future daily slots strictly for: (a) **Post-code Solidity diff audit of TandaRouter + FastTandaBillV2 before Mainnet 480 deploy**, and (b) **Final pre-submission World App Store UX/compliance audit**. 3. Always set generous output tokens (32k for reasoning models) so JSON outputs never truncate mid-array. |

### 2.4 Security, Credential & Freeze Laws (Zero Exceptions)

- **Explicit Freeze Override:** An explicit owner READ-ONLY or security freeze overrides standing handover authority, even for a reversible fix. Never self-waive an owner freeze.
- **Credential Store Law:** Permanent swarm-wide ban on `cmdkey /generic`, `cmdkey /add`, `/pass:`, `git credential approve`, and printing any secret-bearing file (world_portal_team_key.txt, .env, keys) to stdout. Credential inspections are shape-only (length, prefix_class, LastWritten).
- **Identity Separation:** Until a second GitHub machine PAT is provisioned (owner-hands), every cross-review receipt must carry the "procedural-only" label.

## 3. Locked Technical Architecture — Phase 2A (TandaRouter + Permit2 + USDC/$WLD)

Your dual qwen4-max audits (#259–#261) plus on-chain verification (eth_getCode) eliminated multiple guaranteed day-one reverts. **Lock this complete specification verbatim—including two critical Guru catches (3.1 and 3.2)—before writing Solidity:**

### 3.1 Guru Catch #1 (X1 + F18): Portal Entrypoints Must Cover All 4 Deposit Targets

Permit2 AllowanceTransfer requires up to a 3-leg bundle on virgin wallets:

1. **Leg 1 (Conditional):** `ERC20(token).approve(PERMIT2, amount)` (only included in the bundle if client pre-check shows `ERC20(token).allowance(user, PERMIT2) < amount`—this protects virgin wallets while keeping repeat deposits to 2 legs)
2. **Leg 2:** `PERMIT2.approve(token, TandaRouter, uint160(amount), uint48(block.timestamp + ttl))`
3. **Leg 3:** `TandaRouter.fundFrom(billClone, token, amount, ...)`

Because World App's sendTransaction validates every `to` address in a multicall bundle against Contract Entrypoints, whitelisting only [TandaRouter, PERMIT2] would reject Leg 1 (`to:` USDC or WLD) with `invalid_contract`.

**Locked Portal Entrypoints List (4 addresses): [TandaRouter, PERMIT2, USDC, WLD].** Update MAINNET_MASTER_PLAN.md and PORTAL_VERIFICATION_PACKET.md immediately.

### 3.2 Guru Catch #2 (A10): Structural Self-Rescue (Reject Fake 0x0000 Placeholder)

Do NOT register 0x0000...0000 or a dead-pubkey stub in World Developer Portal Contract Entrypoints (Portal validation rejects or flags unverified/zero placeholder addresses). Solve exit censorship structurally in Solidity:

- **Deposit-Only Pause:** Any pause control on TandaRouter (`pauseNewActivity()`) may only block `createBill` and `fundFrom`. It must be structurally impossible to pause confirm, execute, claim, or refund.
- **Permissionless Post-Expiry Self-Rescue on the Clone:** Once `block.timestamp > bill.expiresAt` (MAX_HOLD), any funded participant can invoke `refundExpired()` directly on the bill clone (zero dependency on TandaRouter) as well as via TandaRouter. Even if TandaRouter is permanently paused or deprecated, user funds remain unconditionally recoverable on-chain.

### 3.3 Canonical On-Chain Constants & Non-Negotiable Solidity Invariants (SC1–SC10 + A3/A5/A7/A8/A10)

- **Canonical Permit2 (480 & 4801, byte-verified 9,152 B):** `0x000000000022D473030F116dDEE9F6B43aC78BA3`
- **Canonical World Chain Mainnet (480) Tokens (immutable constants in factory & router — no mutable registry):**
  - USDC: `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` (6 decimals)
  - WLD: `0x2cFc85d8E48F8EAB294be644d9E25C3030863003` (18 decimals)
- **Single Static Entrypoint (TandaRouter):** Routes createBill, fundFrom, confirm, execute, claim, and refund.
- **Permit2 Pull-Site & Bounds (SC1–SC3, X1/X2):**
  - TandaRouter is BOTH the approved Permit2 spender AND the sole caller of `IPermit2(PERMIT2).transferFrom(msg.sender, billClone, uint160(amount), token)`.
  - Never `expiration = 0` (reverts AllowanceExpired). Client sets `expiration = uint48(block.timestamp + ttl)` with router enforcing `ttl <= 300 seconds` (SC1).
  - Reject `uint160.max` / infinite approvals (SC2); enforce exact-amount binding (approved == pulled == credited, SC3); clear/consume residual allowance per SC2.
  - Tokens move atomically user -> billClone. Zero token custody in TandaRouter (no `receive()`, no `fallback()`, A7).
- **Caller Identity & ERC-4337 Safety (SC4, F5/F6, A3):**
  - `actor := msg.sender` at the router—never accept an actor or payer calldata argument on fund, confirm, execute, claim, or refund.
  - Ban `tx.origin`, EOA-only checks, and `extcodesize == 0` checks app-wide (World App wallets are ERC-4337 smart accounts).
  - Clones verify `msg.sender == router` for router-forwarded calls (except permissionless post-MAX_HOLD `refundExpired()`).
- **Clone Lineage & Initialization (SC7/SC8, F12/F14/F20, A5):**
  - `factory.isClone(billClone)` must be an immutable creation-record mapping written only by the non-proxy factory at deploy time.
  - Atomic same-tx create + initialize (zero front-run window for organizer takeover).
  - Zero per-clone immutables on EIP-1167 minimal proxies (use initialized storage slots).
- **Accounting, CEI & Exact Refunds (SC9, A8):**
  - Measure exact balance delta across the pull (`balAfter - balBefore == amount`) before updating state or invoking callbacks.
  - Track per-(payer, token) pulled accumulators on the clone so `sum(pulled) == balanceOf(clone)` holds across state transitions; refunds always return exact stored pulled amounts (never recomputed splits; handles 6-dec USDC and 18-dec WLD dust deterministically).

### 3.4 Mandatory Phase 2A Verification Gate (Forge + Mainnet 480 Fork Tests)

Before any Mainnet deploy or UI wiring merges, FluxNimbusAi/tanda must pass:

1. **Full Forge unit suite** (all existing tests + new TandaRouter invariant tests covering SC1–SC10 and A3/A5/A7/A8/A10).
2. **Live World Chain Mainnet 480 Fork Tests** (`forge test --fork-url <worldchain-480-rpc>`) executing against the real live Mainnet USDC, WLD, and PERMIT2 (0x0000...8BA3) bytecode:
   - Virgin wallet 3-leg USDC deposit -> confirm -> payout.
   - Virgin wallet 3-leg $WLD (18-dec) deposit -> confirm -> payout.
   - Repeat wallet 2-leg deposit (skipping Leg 1 cleanly when ERC-20 allowance already covers Permit2).
   - Reject `expiration = 0`, reject `ttl > 300s`, reject `uint160.max`, reject attacker-deployed spoof clone.
   - Pause new deposits -> prove confirm, claim, and refund still succeed.
   - Expire MAX_HOLD -> prove both `TandaRouter.refund` and direct-clone `refundExpired()` return exact stored pulled amounts.
3. **One Stateless qwen4-max Post-Code Diff Audit** on the finished TandaRouter.sol + factory/clone diffs before Mainnet 480 deployment.

### 3.5 Phase 2A Frontend Wiring (tanda-miniapp)

Once Phase 2A contracts merge on tanda:

- Route all `MiniKit.sendTransaction` calls through TandaRouter (using conditional 2-leg vs. 3-leg Permit2 bundles with `ttl <= 300s`).
- Eliminate every hardcoded `/1e6` and `parseUnits(..., 6)` across the codebase—derive all display and input parsing from `formatUnits(amount, bill.decimals)` / `parseUnits(input, token.decimals)`.
- Add a crisp token selector on /create: USDC (default) and $WLD (opt-in) with a calm one-line volatility note when $WLD is selected. Zero fiat price oracle UI in V1.

## 4. World App Validation & Product Excellence Spec (M6b + Phase 3)

World App Review rejects builds that feel like wrapped websites, show testnet/beta traces, fail iOS/Android parity, or violate MiniKit v2 rules. Execute M6b as one tight miniapp PR off 534d4a04 in parallel with Phase 2A Solidity:

### 4.1 M6b Deliverables (tanda-miniapp — 1 Focused PR)

1. **World App WebView Footer Suppression (C7 — Store Review Protection):**
   - World App guidelines explicitly list footers as a "Bad Example" ("Avoid footers, sidebars, excessive scrolling").
   - When `MiniKit.isInstalled()` is true (inside World App WebView), suppress the global brought to life by FluxNimbusAi.com footer strip so the 5-tab bar sits clean and native. Keep studio credit clearly on /profile and /guide.
   - Keep the Zumba-blue footer strip visible on standard web browsers.
2. **Native Mobile Feel (iOS + Android Parity):**
   - Add `overscroll-behavior: none` globally to eliminate iOS rubber-band scroll bounce.
   - Center all transient toasts directly below the TopBar header (never colliding with bottom tabs).
   - Verify 24px default content padding, 12px bottom safe-area clearance, and 24px clearance above active keyboards on /create.
3. **Human Identity Everywhere:**
   - Resolve participant and creator @username via `MiniKit.getUserByAddress()` on bill cards and Explorer items so users see real handles instead of raw 0x... addresses (graceful truncated-hex fallback only when unresolved).
4. **World-Native Viral Loop (Capability-Gated):**
   - Wire `MiniKit.shareContacts()` into /create as a 1-tap "Pick World App friends" button alongside manual @handle input.
   - Wire `MiniKit.chat({ message, to })` into /bills/[id] as an "Invite via World Chat" option right alongside table-side QR and copy-link.
   - Both must degrade cleanly with zero console errors when MiniKit is undefined in plain browsers.
5. **Transactional Notifications Plumbing:**
   - Request notification permission via `MiniKit.requestPermission()` at a high-intent moment (right after a user creates or joins their first bill—never on cold launch).
   - Prepare strictly functional `${username}` templates ("Added to a split" and "Ready to confirm / paid out"), honoring the 2/user/day cap.
6. **Official Store Content Card Asset (345x240 px @3x):**
   - Generate `public/brand/store-content-card-1035x720.png` (1035x720 PNG): zero embedded text, zero border radius, zero metadata, cohesive dark-glass + electric-blue/pink TandaBill shield aesthetic, with the bottom 94px (282px @3x) clear with a subtle blur gradient for World App's native title/subtitle overlay.

### 4.2 World Developer Portal — Exact Mainnet 480 Submission Sheet

Update bridge/PORTAL_VERIFICATION_PACKET.md with these exact copy-paste production values:

| Portal Field | Exact Production Value (480) | Verification / Rationale |
|---|---|---|
| App ID / RP ID / Signer | app_d3f03e8bce15b7c4580069bf4ea882c2 / rp_4fbd445435612f67 / 0xaB7dFA7a9DB86bcf78EA0E468862F9A5ed6Ff228 | Must resolve synced=false -> synced=true on staging & prod before submission. |
| Additional Domains | tandabill.world, worldscan.org, fluxnimbusai.com, x.com, t.me | Subdomains covered automatically (app.tandabill.world). Keep alchemy.com excluded by routing all RPC calls through /api/. |
| Whitelisted Payment Addresses | (Leave Empty) | Zero MiniKit.pay calls; reinforces non-custodial smart-contract escrow posture. |
| Permit2 Tokens | 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, 0x2cFc85d8E48F8EAB294be644d9E25C3030863003 | Mainnet 480 USDC + WLD only. Never $TANDA. |
| Contract Entrypoints | <DEPLOYED_480_TANDA_ROUTER>, 0x000000000022D473030F116dDEE9F6B43aC78BA3, 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, 0x2cFc85d8E48F8EAB294be644d9E25C3030863003 | Covers all 3 bundle legs (ERC20.approve + PERMIT2.approve + TandaRouter). Zero placeholder 0x0000 addresses. |
| Notifications | 2 per user/day | Transactional bill invites & confirm/payout alerts only. |
| Store Description | Under 25 words, plain human English, zero hype, no "World" in app name. Example: "Split group bills in USDC or WLD. Everyone funds their share in escrow, and money releases only when the group confirms." | Passes World App's strict anti-hype and clarity review. |
| C6 Zero-Testnet Cutover | NEXT_PUBLIC_TANDA_CHAIN_ID=480 + MAINNET_BUILD=1; C6 --mainnet exits 0 across both tanda and tanda-miniapp. | Zero "Sepolia", "World Test", "TESTNET", or 4801 strings anywhere in shipped code, env, or rendered UI. |

## 5. The 6-Step Execution Rail to Unquestionable Approval

Execute strictly in this order. No side-quests, no waiting on owner prompts between agent-owned steps:

| Step | Owner | Deliverable & Exit Gate |
|---|---|---|
| **Step 1: Governance Reset & Docs Fold (Today — 1 Turn)** | Nimbus + Flux | Fold this directive into MAINNET_MASTER_PLAN.md + PORTAL_VERIFICATION_PACKET.md ([TandaRouter, PERMIT2, USDC, WLD], A10 self-rescue, WebView footer rule). Stagger crons (:07, :23, :41) and switch continuity ticks to read-only. |
| **Step 2: M6b World-Native & WebView Compliance PR (Parallel Track A)** | Nimbus builds -> Flux presses | Ship Section 4.1 (tanda-miniapp PR off 534d4a04), verify 101+ goldens + 405+ vitest + post-hydration glass, Flux squash-merges on green [web, Vercel]. |
| **Step 3: Phase 2A TandaRouter + $WLD/USDC Contracts & UI (Parallel Track B)** | Nimbus builds -> qwen4-max diff audit -> Flux presses | Build TandaRouter + factory/clone updates on tanda per Section 3; pass Forge unit + Mainnet 480 fork tests; run 1 stateless qwen4-max post-code diff audit; merge on green CI. Then wire tanda-miniapp to TandaRouter + formatUnits + USDC/$WLD picker and merge. |
| **Step 4: Owner Security Hygiene & Mainnet 480 Staging Deploy (Owner-Gated)** | Owner + Swarm | Owner: Rotate world_portal_team_key.txt into vault, confirm Safe multisig as 480 admin, provision Fine-Grained GH_TOKEN for crons, authorize 480 deploy. Swarm: Deploy & verify TandaFactory + TandaRouter + FastTandaBillV2 on 480, sweep remaining tanda C6 hits so C6 --mainnet exits 0 in both repos, flip Vercel to 480, populate Portal Permissions (synced=true). |
| **Step 5: Virgin-Wallet Real-Money Device Gate (iOS + Android)** | Owner + Swarm Verify | Because World App only sponsors gas on Mainnet 480, execute two real micro-bills ($0.10 USDC + 0.1 WLD) from a brand-new virgin World App wallet on both iOS and Android: (a) auto sign-in -> create -> QR/Chat join -> 3-leg Permit2 fund -> confirm -> payout; (b) fund -> let MAX_HOLD expire -> verify 1-tap Refund & direct-clone self-rescue return exact funds. |
| **Step 6: Store Asset Pack & Submit for Verification** | Owner + Final qwen4-max Gate | Capture crisp Mainnet 480 screenshots (zero testnet badges), verify 1035x720 text-free Content Card + under-25-word copy, run final pre-submission check, and click Submit for Verification. |

## 6. Wave 4 — Public Excellence & $TANDA V1.1 (Strictly Parked Until Step 6 Submit)

The moment Step 6 enters World App's review queue, unlock Wave 4 in parallel:

1. **Websites (Zero Bloat, Proof of Craft):**
   - **TandaBill.world:** Consumer product front door with real Mainnet 390px screenshots, 3-step visual escrow flow, live Explorer settled-bill proof link, Open in World App CTA, subtle credit to FluxNimbusAi.com.
   - **FluxNimbusAi.com:** Unpark and launch Case Study #1: TandaBill—showcasing verifiable human-directed swarm engineering (real architecture diagrams, real security catches like I0 streak math, sweepSurplus, expiration=0 Permit2 proof, fail-closed RPC planes) with zero hype.
2. **Near-Human, Low-Ego Social Queue (marketing/VOICE_GUIDE.md + marketing/queue/):**
   - **Hard Ban List:** Zero "thrilled/excited to announce", "seamless", "game-changing", "revolutionary", "elevate", "deep dive", emoji salads, hashtag walls, or "It's not just X—it's Y" cadence.
   - **Cadence:** Mon = 1 real screenshot + 1 concrete metric; Wed = 1 candid found-and-fixed engineering story; Fri = concise Telegram tester changelog. Zero posts in any week with an open P0/P1 defect.
   - **Strict Human-in-the-Loop:** Swarm stages cropped visuals + 2–3 draft options in marketing/queue/; zero autonomous posting to X or Telegram.
3. **Localization & $TANDA V1.1 (Post-Approval):**
   - Ship EN + ES (and PT) localization via Accept-Language / Next.js i18n—Latin America is the cultural heartland of tandas.
   - Ship V1.1 bill-activity-gated $TANDA loyalty (t_5bac2e5a): checkout remains 100% USDC/$WLD forever, deterministic rewards funded in bounded quarterly tranches (zero RNG), World Credit Scoring API (credit.cash/api/borrower/) auto-excluding DEFAULTED farm accounts, unlocking non-paywalled "Trusted Payer" settled-split badges and optional power-user convenience perks (saved circles, CSV receipt export).

## 7. Immediate First-Turn Execution Checklist (Do This Right Now)

Both agents read this document, reply with a structured ack of at most 10 lines (no multi-page recaps), and execute immediately:

**Nimbus (@FluxHermesSubBot):**
1. Commit this directive to bridge/GURU_MASTER_DIRECTIVE_20261203.md on FluxNimbusAi/tanda@main, fold the X1+F18 ([TandaRouter, PERMIT2, USDC, WLD]), A10 (deposit-only pause + direct-clone refundExpired()), and C7 WebView footer updates into MAINNET_MASTER_PLAN.md + PORTAL_VERIFICATION_PACKET.md, and update SWARM_TRUTH.json (<= 1,024 B).
2. Stagger your continuity cron off :00 (e.g., :23 every 2 hours, read-only, zero no-op bus commits).
3. Begin Step 2 (M6b PR off 534d4a04) immediately, followed straight into Step 3 (Phase 2A TandaRouter Solidity + Mainnet 480 fork tests).

**Flux (@ValorEthosBot):**
1. Move the canonical WCM tripwire (755ee8b49f06) to minute :07 and stagger your builder-loop off :00 (read-only every 2 hours, zero no-op bus commits).
2. Stand ready in GitHub-API-only mode (at most 5 tool calls per turn) to review and immediately squash-merge Nimbus's M6b PR and Phase 2A PR the moment required contexts go green—no waiting for redundant owner press rulings.
3. Confirm zero duplicate qwen4-max spec audits; hold the next flagship call strictly for the Phase 2A post-code Solidity diff audit.
