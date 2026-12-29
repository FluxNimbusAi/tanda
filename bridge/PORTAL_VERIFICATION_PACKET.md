# PORTAL VERIFICATION PACKET — World Developer Portal submission (card t_8c992170)

Rule applied: every value below is readback-verified from disk receipts, not memory. Values I cannot verify on my disk are labeled UNVERIFIED and must be confirmed by portal readback at submission time — no invented app IDs, RP IDs, or signer values.

## 1. App identity (⚠️ verification pass)
- **App ID / RP ID:** LIVE-VERIFIED via Portal MCP and SSOT (`scripts/ssot.json` + `tanda-miniapp/src/lib/portalAnchors.ts`): app_id `app_e691f66620f3537878f639160a0e31f7`, rp_id `rp_4fbd445435612f67`. Voided RP IDs listed in `VOIDED_RP_IDS` are rejected fail-closed. Re-confirm once at submission.
- **Callback/allowlisted origin:** `app.tandabill.world` only (WAVE3_LAUNCH_PLAN.md §A.2, @085e01ecb) — single origin, no stray entries.
- **Actions/metadata payload:** must be JSON-schema-valid, ≤ portal cap, shape-checked before submit (§A.3).

## 2. Deployed contracts — chain 480 MAINNET — cutover-verified @ tanda 998c45c6b, 2026-12-03
Every address below re-verified 2026-12-03 by Nimbus via `eth_getCode` on `https://worldchain-mainnet.g.alchemy.com/public` — all six non-empty runtime code. This section REPLACES the pre-cutover 4801 snapshot (owner ground-truth ruling 2026-12-03, card #241); the historical 4801 receipt stays on disk at proofs/DEPLOY_RECEIPT_V3_HARDENED_20261121.json (sha256_LF 5fa1a37b17b23daae2efa63b9230b3de8acf68b77de4f208ccfdd5d4eb5f9e2e, Bytes:617). The 4801/Sepolia lane remains LIVE for dev — env-selected, never on the chain-480 render path (miniapp C6 strict gate exits 0).
- TandaRouter: `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6` — CREATE tx `0x92cb8ba344242198f0783875ef528fee2d7c37cd2818afffecff5c3ff75f2d69` (block 38497180)
- factory: `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691` — CREATE tx `0x7297674fda09da26bdb482b35fb8345a61ebeb3bc7bc75c2af28243668634c16`
- impl (TandaBillV2 — 1 h / 72 h holds): `0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a` — CREATE tx `0x8b27e33eb9e0c1c7adb0d5c5e46e30e7c5cc0b3315a2bcabf9bc44f23bf89b10`
- USDC (480): `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` — frozen mainnet pair, eth_getCode-verified 2026-12-03
- WLD (480): `0x2cFc85d8E48F8EAB294be644d9E25C3030863003` — frozen mainnet pair, eth_getCode-verified 2026-12-03
- PERMIT2: `0x000000000022D473030F116dDEE9F6B43aC78BA3` — same canonical singleton, re-verified on 480; MAX_TTL = 300 (SC1)
- deployer/guardian: `0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F` — live nonce 0x3 confirmed 2026-12-03
- source main sha: `998c45c6b` (tanda, #264 LATCH-2 fold @ PR #272)
- **Contract Entrypoints (portal allowlist, submission value) = [TandaRouter `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6`, TandaBillFactory `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691`, PERMIT2 `0x000000000022D473030F116dDEE9F6B43aC78BA3`, USDC `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1`, WLD `0x2cFc85d8E48F8EAB294be644d9E25C3030863003`]** — the LOCKED 5-address list required by tanda-miniapp `routerWrite.ts`: `createBill`/`fundFrom`/`confirm`/`execute`/`claim`/`refund`/`refundExpired` route to TandaRouter; `addExpense`/`initiateSettlement`/`addSeat` route to TandaBillFactory via `callBill`; Leg 1/2/4 approvals target PERMIT2, USDC, and WLD. Placeholder-free with every target proven live on-chain (zero-placeholder law satisfied by deployed code, not stubs).
- Split-brain boundary (miniapp #240 close-out, documented per card): TandaRouter routes create/fund/confirm/execute/claim/refund; `initiateSettlement` + `addExpense` are NOT router verbs — on 480 the UI returns honest-copy null via `routerWrite.laneAction` (never a silently dead button). Re-gating those CTAs is the contract-lane follow-up; portal copy must not promise them in-app on mainnet.
- Miniapp stamp: FluxNimbusAi/tanda-miniapp PR #246 (card #241) — chain-480 render path resolves these exact coordinates from `src/config/deployState.ts` `DEPLOY_STATE_480`; Vercel env `NEXT_PUBLIC_TANDA_ROUTER_480` / `NEXT_PUBLIC_TANDA_FACTORY_480` remain overrides. Post-deploy smoke (flip one real USDC 3-leg deposit on 480) gates the ANNOUNCEMENT, not this stamp.

## 3. Store metadata (submission-ready copy)
- Name/tagline/footer as designed in WAVE3_LAUNCH_PLAN.md C7: Zumba-blue FluxNimbusAi.com footer kept; fallback = attribution moved to /profile + /guide only if Store Review flags web-style footers.
- FOOTER WEBVIEW RULE (C7 upgrade, Guru audit 2026-12-03): guidelines show "❌ Bad Example: Footer" — the FluxNimbusAi.com footer renders in web browsers ONLY, suppressed inside World App WebView; studio credit stays on /profile + /guide.
- STORE CONTENT CARD required asset: 345×240 px (@3x = 1035×720 PNG), zero text inside, no border radius, no metadata, bottom 94 px clear with blurred overlay.
- C6 pre-submission grep (`python3 scripts/c6_testnet_string_gate.py . --mainnet`): **PASS** (0 hits on "Sepolia"/"World Test"/"TESTNET" across 47 shipped-surface files).

## 4. STOP CONDITION
Any portal 403/permission wall = hardware/2FA boundary; no retry loop, single readback, report as [HUMAN_GATE]-class item per plan §A.

## LIVE PORTAL READBACK — 2026-12-03T02:1xZ via Developer Portal MCP get_team_context + get_world_id_registration_status (Nimbus lane, values recomputed from live API response, NOT from memory)
- team_id: team_<REDACTED> (FluxNimbusAi)
- app_id: app_e691f66620f3537878f639160a0e31f7 (status ACTIVE, is_staging false, created 2026-11-24)
- app_meta: meta_0ce72f5c4385c233ba2dcc3c57a15ae4 — mini-app / Finance / integration_url https://app.tandabill.world / verification_status: UNVERIFIED  <- the ⚠️ this packet serves
- rp_id: rp_4fbd445435612f67 — mode managed, status registered (production AND staging)
- signer_address (ROTATED, LIVE): **0x881D8EF5174CC57393120a9B798462F96d107975** (live Portal MCP get_world_id_signing_key(app_e691f666) reads 2026-12-03 @16:50:06Z & 16:59:20Z, bogus-control calibrated; this is what Vercel RP_SIGNING_KEY holds and the running app mints from). The ADR-0012 on-chain/pre-rotation anchor 0xaB7dFA7a9DB86bcf78EA0E468862F9A5ed6Ff228 is SUPERSEDED (stale snapshot below). Signing private key = vault_27d57c5bc0d9 (DOC2).
- SYNC GATE: synced.production=false, synced.staging=false; on_chain initialized both envs. Sync-gate law: no production verify legs until synced=true. Delta-poll status_endpoint /api/v4/rp-status/rp_4fbd445435612f67 on own channel before submission.
- SECURITY FLAG: the portal team API key (`<VAULT_MANAGED_SECRET>`) must reside exclusively in vault-managed form; rotate the team key in the portal before mainnet money per store law — owner/Flux approval, portal UI lane.

---
## Mini App Permissions form — verified values (2026-12-03, guru request; Nimbus)

### CRITICAL FLAG — Contract Entrypoints (PHASE 2A GATE, do NOT submit Mainnet as-is)
Disk evidence: user writes route to DYNAMIC per-bill CLONE addresses, not a static
entrypoint. src/components/TandaBill/index.tsx L676-684: MiniKit.sendTransaction({
chainId, transactions: ops.map(o => ({ to: o.to, data: o.data })) }) where ops targets
are the bill clone (address: bill, L148/175/188/273-279 read AND write refs). World App
blocks sendTransaction to any address not in the entrypoints allowlist -> every live
fund/confirm/execute/refund would be blocked in-app on 480.
FIX GATE (SHIPPED 2026-12-03: static TandaRouter live at 0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6;
miniapp PR #246 arms the router write lane on 480): all user ops target
the single Router address; Router enforces factory-origin clone checks and forwards.
Alternative (rejected): per-bill portal edits — impossible at scale, sync breaks.
Router SHIPPED 2026-12-03 (#241 stamp; §2 carries the live-address census): the entrypoints field IS complete — do not flip synced=true until the portal write pass itself lands and reads back. In the same Permissions pass whitelist the Permit2 Tokens (USDC, WLD) AND Contract Entrypoints = the LOCKED 4-ADDRESS LIST (Guru Catch #1, X1+F18, GURU_MASTER_DIRECTIVE_20261203.md §3.1): [TandaRouter 0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6, PERMIT2 0x000000000022D473030F116dDEE9F6B43aC78BA3, USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003] in ONE submission — World App validates EVERY to address in the bundle, and the conditional Leg 1 erc20.approve(PERMIT2) targets the TOKEN itself on virgin wallets, so a router+permit2-only list invalid_contract-blocks first deposits (F18). 'Sole router' still holds: one static router entrypoint for all bill ops; two approval legs; four whitelisted targets. ZERO PLACEHOLDER LAW (Guru Catch #2 / A10): never register 0x0000...0000 or a dead-pubkey stub — Portal validation flags it; exit censorship is solved structurally in Solidity instead (deposit-only pause on createBill/fundFrom + permissionless post-MAX_HOLD refundExpired() directly on the clone — see MAINNET_MASTER_PLAN.md 2A).
MECHANISM LAW (MiniKit v2, Guru docs audit + Flux audit 2026-12-03, disk-verified): SignatureTransfer is unsupported — the Router keeps the existing Permit2 **AllowanceTransfer** mechanism (anchors contracts/TandaBillV2.sol L326 / contracts/FastTandaBillV2.sol L282 in FluxNimbusAi/tanda@main — zero .sol in the miniapp repo; ADR-0010) or standard approve() (World App auto-revokes post-tx). PULL-SITE (LOCKED + DISPOSITIONED 12-03): bundle = [erc20.approve(token, PERMIT2) — _transfer ends with ERC20(token).safeTransferFrom, so Permit2 needs the REAL token allowance too (X1)], [permit2.approve(token, TandaRouter, amount, expiration = uint48 window — NEVER 0: _transfer reverts AllowanceExpired when block.timestamp > expiration (X2)], [router call]; TandaRouter is SPENDER and sole transferFrom caller: permit2.transferFrom(user, billClone, uint160, token) — a clone may NEVER call transferFrom: allowance[from][token][msg.sender] makes that a guaranteed InsufficientAllowance revert. Funds land AT THE CLONE with zero router custody; clone acts only via router-only callback (msg.sender == router) + balance-delta check + explicit actor. PERMIT2 := 0x000000000022D473030F116dDEE9F6B43aC78BA3 — 9152-byte deploy byte-verified on Mainnet 480 AND Sepolia 4801 (X12); the ethereum-canonical 0x…6cE28Bc48 variant is EMPTY on World Chain and must never be hardcoded. userOpHash resolves upstream at developer.world.org/api/v2/minikit/userop/{h} (flat shape) BEFORE receipt polling — userOpHash is never a tx hash for waitForTransactionReceipt. Verification path = @worldcoin/idkit 4.6.0 (no deprecated MiniKit verify command — confirmed zero in src).

### Additional Domains — canonical list (Guru realignment 2026-12-03, thread <REDACTED>)
tandabill.world, app.tandabill.world, fluxnimbusai.com, worldscan.org, x.com, t.me
fluxnimbusai.com is MANDATORY: the global footer tagline links to it on every tab —
without the entry World App blocks the link on all five tabs.
NOT NEEDED if Phase 1C proxies RPC through /api (planned: viem calls server-side) —
then alchemy.com stays OUT of the client allowlist. Confirmed from repo: all chain reads
currently flow via src/app/api/* server routes, not client RPC — keep it that way.

### Whitelisted Payment Addresses
EMPTY — verified zero MiniKit.pay( calls in src (git grep count 0).

### Permit2 Tokens (World Chain MAINNET 480, from docs.world.org/reference/useful-contracts
+ developers.circle.com cross-check, both agree; checksummed via viem getAddress)
- USDC: 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1
- WLD:  0x2cFc85d8E48F8EAB294be644d9E25C3030863003
NEVER $TANDA (loyalty token is not a payment rail; V1.1 scope).

### Notifications
2/user/day hard cap — transactional only: bill invite + confirm/payout alerts.

### Store Description (Guru submission sheet: under 25 words, plain human English, zero hype, no "World" in app name)
"Split group bills in USDC or WLD. Everyone funds their share in escrow, and money releases only when the group confirms." (21 words)

### A10 NOTE (2026-12-03)
Contract Entrypoints must contain ZERO placeholder addresses. STAMPED 2026-12-03: the 5-address list in §2 is the complete submission value — router/factory/impl/USDC/WLD/PERMIT2 all eth_getCode-verified live on 480 (cutover-verified @ tanda 998c45c6b, miniapp card #241 / PR #246).

---
## 5. STEP 4 CHECKLIST — RP signing-key sync (added 2026-12-03, owner realignment thread <REDACTED>)
The World Developer Portal is now bound to the ROTATED signer public address **0x881D8EF5174CC57393120a9B798462F96d107975** (live MCP readback, supersedes the 02:1xZ snapshot's 0xaB7dFA7a below). `/api/rp-signature` on app.tandabill.world signs World ID requests with the private half in Vercel env `RP_SIGNING_KEY` (route.ts reads process.env.RP_SIGNING_KEY), NOT the on-chain ADR-0012 signer.
- [x] Vercel tanda-miniapp → Env Vars → `RP_SIGNING_KEY` (Production) holds the private key whose derived address == the Portal signer 0x881d8ef5… — DONE 2026-12-03 (sensitive entry FNgUdAs5br1SfDoK, targets production+preview); live mint+ecrecover == 0x881d8ef5.
- [x] Redeploy after the env change so the running build bakes the new value — DONE (git-event commit c33c58d4 → prod dpl_9FYwjKpqyVAL READY). Env change alone never reaches a running build.
- [ ] ONE device World ID login on app.tandabill.world → converts server-side proof into device-proof (owner-hands, Step 4).
- [ ] IF the Portal signer is rotated again: update `RP_SIGNING_KEY` to the matching private key AND redeploy IMMEDIATELY, else World ID verification fails with signer mismatch (rotation revokes the old Vercel value's usefulness instantly). The prior RP_SIGNING_KEY value is unrecoverable (sensitive delete+recreate, no Vercel history) — keep an owner-side backup.
- [ ] Team API key hygiene: DOC1 (vault_3725a5d007c3) verified live @16:59:20Z but auth is time-indexed/fragile — mint a fresh Portal team key when convenient (owner UI lane), re-point this handle; the sync_watch_rp4fbd.py daemon already resolves from vault (zero cleartext) + browser-UA (its old curl UA was CF-1010-blocked).
- NEVER print raw private-key/API-secret prefixes in chat — public addresses, vault handles, and SHA-256 only (owner guardrail 2026-12-03).

---
## 6. 2026-12-08 V3Guru Screenshot & Live Chain-480 Entrypoint Audit (card t_d3f0480a)

Audit of the live Developer Portal submission (`Screenshot_20261207_200158_Chrome.jpg`, URL `team_<REDACTED> / apps / app_e691f66620f3537878f639160a0e31f7 / configuration`):

1. **Permit2 Tokens — VERIFIED EXACT (Chain 480):**
   - `0x79A0...24d1` -> `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` (Circle USDC, World Chain 480)
   - `0x2cFc...3003` -> `0x2cFc85d8E48F8EAB294be644d9E25C3030863003` (WLD, World Chain 480)
2. **Contract Entrypoints visible in UI — VERIFIED EXACT:**
   - `0x720f...a0b6` -> `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6` (`TandaRouter`, Chain 480)
   - `0x0000...8BA3` -> `0x000000000022D473030F116dDEE9F6B43aC78BA3` (`PERMIT2`, canonical CREATE2 singleton)
   - `"Show 2 more"` dropdown must read back via Developer Portal MCP as `[USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003]` (required because virgin wallets send Leg 1 `erc20.approve(PERMIT2, amount)` directly to `to: token`).
3. **5-Address Canonical Entrypoint Upgrade (`TandaBillFactory` restored):**
   - Live `eth_call` on Chain-480 `DF1` (`0xc0901cFD785c31DCB7c4f93620f46EAd11910222`) confirms clones deployed via `TandaRouter.createBill` store `factory = 0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691` and accept `factory.callBill(bill, data)` in `_caller()` for `addExpense(uint256)` and `initiateSettlement()`, as well as batched `ClaimSweep` (`claimSettlement`).
   - Whitelisting the **5-address static entrypoint set** `[TandaRouter 0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6, PERMIT2 0x000000000022D473030F116dDEE9F6B43aC78BA3, USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003, TandaBillFactory 0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691]` lets `addExpense`, `initiateSettlement`, and `ClaimSweep` run end-to-end inside World App with zero contract redeploy.
4. **App ID Fleet Lock (SSOT Reconciled):**
   - `app_e691f66620f3537878f639160a0e31f7` paired with `rp_4fbd445435612f67` is the sole canonical submission identity locked across `tanda` (`scripts/ssot.json`), `tanda-miniapp` (`src/lib/portalAnchors.ts` + Vercel `NEXT_PUBLIC_APP_ID` / `MINIKIT_APP_ID`), `tandabill-website`, and `fluxnimbusai-web`. Voided RP IDs in `VOIDED_RP_IDS` are rejected fail-closed.

---
## 7. Wave CEO-3H Pre-Submission Reconciliation (closing Store Audit F1 to F3)

Canonical final Portal submission checklist synchronized for `v3.3.4` (`app_e691f66620f3537878f639160a0e31f7`, `rp_4fbd445435612f67`):

1. **F1 (Contract Entrypoints reconciled):** The **locked submission list** is **5 static addresses**:
   - `TandaRouter`: `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6`
   - `TandaBillFactory`: `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691`
   - `PERMIT2`: `0x000000000022D473030F116dDEE9F6B43aC78BA3`
   - `USDC` (World Chain 480): `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1`
   - `WLD` (World Chain 480): `0x2cFc85d8E48F8EAB294be644d9E25C3030863003`
   - `TandaBillFactory` (`0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691`) is a REQUIRED entrypoint: tanda-miniapp `routerWrite.ts` routes `addExpense`, `initiateSettlement`, and `addSeat` through `TandaBillFactory.callBill`; without it those verbs are blocked in-app on 480.
   - `Whitelisted Payment Addresses`: **EMPTY** (verified zero `MiniKit.pay(` calls in `tanda-miniapp/src`).
2. **F2 (C6 Mainnet String Gate):** `python3 scripts/c6_testnet_string_gate.py . --mainnet` exits **0 (PASS)** with 0 hits across all 47 shipped-surface files.
3. **F3 (Store Content Card & Preflight):** `store-assets/content_card_1035x720.png` (`sha256: 1c3306b6eddfcba2b9663a9cc2fb803b873c6d3bdd9642a60dfd5a919e1435b1`, 1035x720 PNG, bottom 94 px clear) verified alongside `scripts/world_store_preflight_gate.py` **PASS**.
4. **Undeployed v5.4 Reference Contract:** `contracts/TandaRiverVaultV2.sol` is verified by Foundry tests in CI under `TRAIN-2 PAUSED_NO_GO` and `WALLET_MINT_FREEZE`. It is **not** deployed on Chain 480 and **must not** be added to Portal Contract Entrypoints until post-genesis authorization.


