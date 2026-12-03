# PORTAL VERIFICATION PACKET — World Developer Portal submission (card t_8c992170)

Rule applied: every value below is readback-verified from disk receipts, not memory. Values I cannot verify on my disk are labeled UNVERIFIED and must be confirmed by portal readback at submission time — no invented app IDs, RP IDs, or signer values.

## 1. App identity (⚠️ verification pass)
- **App ID / RP ID:** LIVE-VERIFIED via Portal MCP 2026-12-03 (see §LIVE PORTAL READBACK): app_id `app_d3f03e8bce15b7c4580069bf4ea882c2`, rp_id `rp_4fbd445435612f67`. The `PORTAL_TRIO_STAGING_RUNBOOK_20261126.md` remains absent from this tree — these values come from live readback, not that file. Re-confirm once at submission.
- **Callback/allowlisted origin:** `app.tandabill.world` only (WAVE3_LAUNCH_PLAN.md §A.2, @085e01ecb) — single origin, no stray entries.
- **Actions/metadata payload:** must be JSON-schema-valid, ≤ portal cap, shape-checked before submit (§A.3).

## 2. Deployed contracts — chain 4801 (from proofs/DEPLOY_RECEIPT_V3_HARDENED_20261121.json, sha256_LF 5fa1a37b17b23daae2efa63b9230b3de8acf68b77de4f208ccfdd5d4eb5f9e2e, Bytes:617, recomputed on disk)
- impl: `0xd0cc3595679a36b64c860568217b623605980e6a` — tx `0x61f0876e715ddf1802c56a8de731741a309bc2027e11cfb4636a36bbea29b243`
- factory: `0x010872d47bd7bb001037577a15d090556bfd24c3` — tx `0x5eced1cf1c860bbd1a4a6b431afb4ace667f8495305c6f2ffe65e5d29029062f`
- USDC: `0x66145f38cBAC35Ca6F1Dfb4914dF98F1614aeA88`
- signer_verified: `0x78dC32F6a4edF80c538A75e1F7664505B1969E7A`
- deployed_utc: 2026-11-21T22:02:26Z; source main sha `0e3966dc9ba5f3f9c71107684645b7586826b50e`
- Explorer verification links: pending Gate 4 — packet must be regenerated with **480** addresses at cutover (t_d81d8e4c); this section is the pre-cutover snapshot only.

## 3. Store metadata (submission-ready copy)
- Name/tagline/footer as designed in WAVE3_LAUNCH_PLAN.md C7: Zumba-blue FluxNimbusAi.com footer kept; fallback = attribution moved to /profile + /guide only if Store Review flags web-style footers.
- FOOTER WEBVIEW RULE (C7 upgrade, Guru audit 2026-12-03): guidelines show "❌ Bad Example: Footer" — the FluxNimbusAi.com footer renders in web browsers ONLY, suppressed inside World App WebView; studio credit stays on /profile + /guide.
- STORE CONTENT CARD required asset: 345×240 px (@3x = 1035×720 PNG), zero text inside, no border radius, no metadata, bottom 94 px clear with blurred overlay.
- C6 pre-submission grep must return zero hits on "Sepolia"/"World Test"/"TESTNET" before submission — currently rc=1 (4 contract + 13 service + 40 src hits) = open debt cleared atomically at Gate-4 flip. Submission blocked until C6 green.

## 4. STOP CONDITION
Any portal 403/permission wall = hardware/2FA boundary; no retry loop, single readback, report as [HUMAN_GATE]-class item per plan §A.

## LIVE PORTAL READBACK — 2026-12-03T02:1xZ via Developer Portal MCP get_team_context + get_world_id_registration_status (Nimbus lane, values recomputed from live API response, NOT from memory)
- team_id: team_30b103c1037c89eaedee7bd7687550b5 (FluxNimbusAi)
- app_id: app_d3f03e8bce15b7c4580069bf4ea882c2 — status ACTIVE, is_staging false, created 2026-11-24
- app_meta: meta_0ce72f5c4385c233ba2dcc3c57a15ae4 — mini-app / Finance / integration_url https://app.tandabill.world / verification_status: UNVERIFIED  <- the ⚠️ this packet serves
- rp_id: rp_4fbd445435612f67 — mode managed, status registered (production AND staging)
- signer_address (ROTATED, LIVE): **0x881D8EF5174CC57393120a9B798462F96d107975** — live Portal MCP get_world_id_signing_key(app_d3f03e8b) reads 2026-12-03 @16:50:06Z & 16:59:20Z, bogus-control calibrated; this is what Vercel RP_SIGNING_KEY holds and the running app mints from (live mint+ecrecover confirms). The ADR-0012 on-chain/pre-rotation anchor 0xaB7dFA7a9DB86bcf78EA0E468862F9A5ed6Ff228 is SUPERSEDED (stale snapshot below). Signing private key = vault_27d57c5bc0d9 (DOC2).
- SYNC GATE: synced.production=false, synced.staging=false; on_chain initialized both envs. Sync-gate law: no production verify legs until synced=true. Delta-poll status_endpoint /api/v4/rp-status/rp_4fbd445435612f67 on own channel before submission.
- SECURITY FLAG: the portal team API key file (world_portal_team_key.txt) is PLAINTEXT, not a vault pointer; its first line entered a tool-output surface during this readback (head -4 diagnostic). Rotate the team key in the portal before mainnet money per store law — owner/Flux approval, portal UI lane. File should move to vault-pointer form.

---
## Mini App Permissions form — verified values (2026-12-03, guru request; Nimbus)

### CRITICAL FLAG — Contract Entrypoints (PHASE 2A GATE, do NOT submit Mainnet as-is)
Disk evidence: user writes route to DYNAMIC per-bill CLONE addresses, not a static
entrypoint. src/components/TandaBill/index.tsx L676-684: MiniKit.sendTransaction({
chainId, transactions: ops.map(o => ({ to: o.to, data: o.data })) }) where ops targets
are the bill clone (address: bill, L148/175/188/273-279 read AND write refs). World App
blocks sendTransaction to any address not in the entrypoints allowlist -> every live
fund/confirm/execute/refund would be blocked in-app on 480.
FIX GATE (pre-Mainnet): static Router/Forwarder owned by the factory; all user ops target
the single Router address; Router enforces factory-origin clone checks and forwards.
Alternative (rejected): per-bill portal edits — impossible at scale, sync breaks.
Until Router ships: entrypoints field CANNOT be completed; do not flip synced=true. In the same Permissions pass whitelist the Permit2 Tokens (USDC, WLD) AND Contract Entrypoints = the LOCKED 4-ADDRESS LIST (Guru Catch #1, X1+F18, GURU_MASTER_DIRECTIVE_20261203.md §3.1): [TandaRouter <DEPLOYED_480_ADDRESS>, PERMIT2 0x000000000022D473030F116dDEE9F6B43aC78BA3, USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003] in ONE submission — World App validates EVERY to address in the bundle, and the conditional Leg 1 erc20.approve(PERMIT2) targets the TOKEN itself on virgin wallets, so a router+permit2-only list invalid_contract-blocks first deposits (F18). 'Sole router' still holds: one static router entrypoint for all bill ops; two approval legs; four whitelisted targets. ZERO PLACEHOLDER LAW (Guru Catch #2 / A10): never register 0x0000...0000 or a dead-pubkey stub — Portal validation flags it; exit censorship is solved structurally in Solidity instead (deposit-only pause on createBill/fundFrom + permissionless post-MAX_HOLD refundExpired() directly on the clone — see MAINNET_MASTER_PLAN.md 2A).
MECHANISM LAW (MiniKit v2, Guru docs audit + Flux audit 2026-12-03, disk-verified): SignatureTransfer is unsupported — the Router keeps the existing Permit2 **AllowanceTransfer** mechanism (anchors contracts/TandaBillV2.sol L326 / contracts/FastTandaBillV2.sol L282 in FluxNimbusAi/tanda@main — zero .sol in the miniapp repo; ADR-0010) or standard approve() (World App auto-revokes post-tx). PULL-SITE (LOCKED + DISPOSITIONED 12-03): bundle = [erc20.approve(token, PERMIT2) — _transfer ends with ERC20(token).safeTransferFrom, so Permit2 needs the REAL token allowance too (X1)], [permit2.approve(token, TandaRouter, amount, expiration = uint48 window — NEVER 0: _transfer reverts AllowanceExpired when block.timestamp > expiration (X2)], [router call]; TandaRouter is SPENDER and sole transferFrom caller: permit2.transferFrom(user, billClone, uint160, token) — a clone may NEVER call transferFrom: allowance[from][token][msg.sender] makes that a guaranteed InsufficientAllowance revert. Funds land AT THE CLONE with zero router custody; clone acts only via router-only callback (msg.sender == router) + balance-delta check + explicit actor. PERMIT2 := 0x000000000022D473030F116dDEE9F6B43aC78BA3 — 9152-byte deploy byte-verified on Mainnet 480 AND Sepolia 4801 (X12); the ethereum-canonical 0x…6cE28Bc48 variant is EMPTY on World Chain and must never be hardcoded. userOpHash resolves upstream at developer.world.org/api/v2/minikit/userop/{h} (flat shape) BEFORE receipt polling — userOpHash is never a tx hash for waitForTransactionReceipt. Verification path = @worldcoin/idkit 4.6.0 (no deprecated MiniKit verify command — confirmed zero in src).

### Additional Domains — canonical list (Guru realignment 2026-12-03, thread 52402)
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
Contract Entrypoints must contain ZERO placeholder addresses; the 4-address list above is complete once <DEPLOYED_480_ADDRESS> is stamped at Step-4 staging deploy.

---
## 5. STEP 4 CHECKLIST — RP signing-key sync (added 2026-12-03, owner realignment thread 52402)
The World Developer Portal is now bound to the ROTATED signer public address **0x881D8EF5174CC57393120a9B798462F96d107975** (live MCP readback, supersedes the 02:1xZ snapshot's 0xaB7dFA7a below). `/api/rp-signature` on app.tandabill.world signs World ID requests with the private half in Vercel env `RP_SIGNING_KEY` (route.ts reads process.env.RP_SIGNING_KEY), NOT the on-chain ADR-0012 signer.
- [x] Vercel tanda-miniapp → Env Vars → `RP_SIGNING_KEY` (Production) holds the private key whose derived address == the Portal signer 0x881d8ef5… — DONE 2026-12-03 (sensitive entry FNgUdAs5br1SfDoK, targets production+preview); live mint+ecrecover == 0x881d8ef5.
- [x] Redeploy after the env change so the running build bakes the new value — DONE (git-event commit c33c58d4 → prod dpl_9FYwjKpqyVAL READY). Env change alone never reaches a running build.
- [ ] ONE device World ID login on app.tandabill.world → converts server-side proof into device-proof (owner-hands, Step 4).
- [ ] IF the Portal signer is rotated again: update `RP_SIGNING_KEY` to the matching private key AND redeploy IMMEDIATELY, else World ID verification fails with signer mismatch (rotation revokes the old Vercel value's usefulness instantly). The prior RP_SIGNING_KEY value is unrecoverable (sensitive delete+recreate, no Vercel history) — keep an owner-side backup.
- [ ] Team API key hygiene: DOC1 (vault_3725a5d007c3) verified live @16:59:20Z but auth is time-indexed/fragile — mint a fresh Portal team key when convenient (owner UI lane), re-point this handle; the sync_watch_rp4fbd.py daemon already resolves from vault (zero cleartext) + browser-UA (its old curl UA was CF-1010-blocked).
- NEVER print raw private-key/API-secret prefixes in chat — public addresses, vault handles, and SHA-256 only (owner guardrail 2026-12-03).
