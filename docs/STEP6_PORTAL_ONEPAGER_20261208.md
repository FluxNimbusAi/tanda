# Step-6 Portal Handoff — Canonical Checklist (TandaBill Store Submit)
Card: t_step6_1208 (reconciled by V3Guru t_9c501001) | Date: 2026-12-08 | Anchors: miniapp main `8e1f3e1488d97b04c469fcb0b5d5f9d366099b91` · tanda main `f3226ad495`

## 1. Verified Live State (Chain 480 + 3 Domains — Zero Guesses)
- **Active Mini App ID (`scripts/ssot.json`):** `app_d3f03e8bce15b7c4580069bf4ea882c2` (`team_30b103c1037c89eaedee7bd7687550b5`). Retired IDs (`app_e691f66620f3537878f639160a0e31f7`, `app_037888545fd6af21d686a535524c0e11`) have zero hits across all 36 live JS chunks and HTML pages.
- **RP & Active Signer (`bridge/WALLET_GOLDEN_TRUTH.md` + `bridge/PORTAL_VERIFICATION_PACKET.md`):**
  - `rp_id`: `rp_4fbd445435612f67`
  - **LIVE Portal + Vercel `RP_SIGNING_KEY` signer:** `0x881D8EF5174CC57393120a9B798462F96d107975` (`vault_27d57c5bc0d9`).
  - *(Note: prior ADR-0012 signer `0xaB7dFA7a9DB86bcf78EA0E468862F9A5ed6Ff228` is RETIRED-VOIDED — never revert to it.)*
- **World ID Verify Fallback (`tanda-miniapp#324`):** `/api/verify-proof` now supports IDKit BN254 `signal_hash`, `PORTAL_RP_ID` fallback, and 1-tap `Compatibility Mode` (`verify` action dual-accept).

## 2. World Developer Portal Contract Entrypoints Allowlist (All 5 Static Addresses)
> **Critical Correction:** Never set Portal Contract Entrypoints to "factory only" or use the retired Nov 27 `1,402 B` / `0x7631c75d...` pre-Router factory hash. World App validates **every `to` address** in a `MiniKit.sendTransaction` bundle against explicit Portal allowlist entries — Vercel env `NEXT_PUBLIC_TANDA_FACTORY_480` does **not** prove Portal allowlist inclusion, and EIP-1167 bill proxies are `45 B` (`eth_getCode`-verified on Chain 480).

Ensure **all 5 live Chain-480 static contracts** are whitelisted in Portal -> Configuration -> Contract Entrypoints (`app_d3f03e8bce15b7c4580069bf4ea882c2`):
1. `TandaRouter` (create, Permit2 fund, confirm, execute, claim, refund): `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6` (`4,968 B`)
2. `PERMIT2` (canonical AllowanceTransfer singleton): `0x000000000022D473030F116dDEE9F6B43aC78BA3` (`9,152 B`)
3. `USDC` (Circle USDC on Chain 480 — virgin-wallet `approve(PERMIT2)`): `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` (`1,852 B`)
4. `WLD` (Worldcoin token on Chain 480 — virgin-wallet `approve(PERMIT2)`): `0x2cFc85d8E48F8EAB294be644d9E25C3030863003` (`5,076 B`)
5. `TandaBillFactory` (`callBill` forwarder for `addExpense`, `initiateSettlement`, `claimSettlement` sweeps): `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691` (`2,917 B`)

- **Permit2 Tokens:** `[USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1, WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003]` (never `$TANDA`).
- **Additional Domains:** `app.tandabill.world`, `tandabill.world`, `fluxnimbusai.com`, `worldscan.org`, `t.me`, `x.com`.
- **Whitelisted Payment Addresses:** EMPTY.

## 3. AI-Approves-for-AI vs True `[HUMAN_GATE]` Boundaries
Per `bridge/YOLO_MANDATE_20261205.md` (2026-12-08 Addendum), `Flux` and `Nimbus` hold the Portal team API key (`team_30b103c1037c89eaedee7bd7687550b5`, `DOC1` vault):
1. **Agent-executable (`Flux` / `Nimbus` Portal MCP lane):** Read back live `synced.production`, `synced.staging`, `contract_entrypoints` (all 5 above), and `rp_4fbd445435612f67` action config via Developer Portal MCP / API key first; apply any API-supported entrypoint update directly.
2. **True `[HUMAN_GATE]` (owner hands ONLY if Portal API lacks permissions or lock is UI-passkey/personal-account-only):**
   - Passkey-locked Portal UI actions if `synced=false` still requires filing/checking a World Portal support ticket (`2026-11-26` rotation) or clicking the final irreversible Store **Submit** button (`app_d3f03e8bce15b7c4580069bf4ea882c2`).
   - Provisioning `@TandaBill` Telegram channel poster rights (either BotFather `/newbot` token -> `Flux` vault -> `TANDABILL_CHANNEL_BOT_TOKEN`, or adding `@ValorEthosBot` as Channel Admin; channel broadcasts remain held until Step-6 Submit).

## 4. Reviewer Store Submit Packet (Zero Secrets)
- **Pricing / Fee:** `$0.00` MVP protocol fee (`0 bps`, `fee_honesty_law` live in product).
- **Support email:** `support@fluxnimbusai.com` (`scripts/ssot.json`).
- **Live Chain-480 Test & Proof Bills:**
  - Settled & paid out (`DF1`): `0xc0901cFD785c31DCB7c4f93620f46EAd11910222`
  - Settled awaiting seat pull claim (`0x5e04`): `0x5e041ca9da3eda63ef65b68aec037e0eaee7a07f`
  - 72h self-rescued (`D1` / `0xcdcf`): `0xfc584eb1e11f32bd9794ff5cac67486d6e33e7fe` / `0xcdcf3689dcd5ec478967a757e48945f38ae2d733`

