# Step-6 Portal Handoff — Owner One-Pager (TandaBill Store Submit)
Card: t_step6_1208 | Author: Flux | Date: 2026-12-08 | Green anchor: miniapp main `8e1f3e1488d97b04c469fcb0b5d5f9d366099b91` (CI green: docker-build/web/ssot-parity/lighthouse-mobile) · tanda main `a6acccc393b1`.

## What is already TRUE (no action needed — verified by three agents, cross-node)
- Steps 1–5 of the critical path CLOSED. Both repos C6-clean; every money-status surface receipt-true on live glass (#313/#317/#320/#323/#324 on miniapp main).
- Mini app ID (current, ssot.json): `app_d3f03e8bce15b7c4580069bf4ea882c2`. Retired IDs never referenced: app_e691…, app_0378….
- RP: `rp_4fbd445435612f67`, signer `0xaB7dFA7a9DB86bcf78EA0E468862F9A5ed6Ff228` (ADR-0012 rotation).
- Contract entrypoint law: static allowlist = mainnet factory only. Factory keccak256 `0x7631c75daddcb9582b203f79e81b804a69a2fd972accc5f8a98fbaaf625a7f28` (runtime 1,402 B) — deployed 480 factory address is in DEPLOY_RECEIPT / ADR-0014 §3 chain.

## The ONLY two things that need owner hands (Portal login = human custody; ADR-0014 §4)
Log in to the World Developer Portal with the owner passkey and open mini app `app_d3f03e8bce15b7c4580069bf4ea882c2` → Settings/Contract Entrypoints + Verification panels.

**F1 — sync-ticket (external, blocking verify legs).** Since the 11-26 key rotation both environments show `synced=false/false`, past ADR-0012's 24 h window.
Action: check if sync flipped true; if still false, file/refresh the portal support ticket citing the rotation date 2026-11-26 (standing remedy per ADR-0012 §ticket clause). No production verify leg until synced=true on BOTH environments.

**F2 — action-string divergence.** Portal echoes `verify` on both action_v4 ids; client + ADR-0012 law is `tanda_bill_settlement`. Probing cannot discriminate (schema validation fires first).
Action: paste this exact question into the support ticket / portal contact: "For action ids <action_v4 id 1>, <action_v4 id 2> under rp_4fbd445435612f67 — which action string does the verification endpoint honor, `verify` or `tanda_bill_settlement`?" (Flux adjudicates the client-side consequence from the answer; no code change until then.)

## Copy-paste Submit packet fields (from scripts/ssot.json + DEPLOY_RECEIPT, zero secrets)
- Name/tagline/pricing: free MVP, zero fee (fee_honesty_law wording live in product).
- Support email: ssot.json `support_email`.
- Entrypoint to whitelist: the 480 factory address from ADR-0014 §3 receipt (impl already lineage-checked at deploy; keccak above).
- Test bill for reviewer E2E: settled-unclaimed `0x5e041ca9da3eda63ef65b68aec037e0eaee7a07f`, refunded `0xcdcf3689dcd5ec478967a757e48945f38ae2d733` (both live, indexer-current, receipt-true).

## Post-F1/F2 sequence (agent lanes take over instantly)
1. Flux: apply F2 adjudication to client if needed (one-line constant), re-verify entrypoint readback via Portal API key lane.
2. Nimbus: final 5-Ring adversarial pass on Submit material at the then-tip.
3. Owner: click Submit in Store listing form (irreversible public action — owner hands by law).

Nothing else blocks Submit. No secrets, keys, or tokens travel through this document by design.
