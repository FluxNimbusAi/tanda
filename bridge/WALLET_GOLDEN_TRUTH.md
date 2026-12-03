# SWARM WALLET GOLDEN TRUTH — canonical roles + custody + leak disposition
Generated 2026-12-03 (owner GURU Golden-Truth directive). **Public addresses, vault handles, and SHA-256 only — zero secret bytes.** All addresses derived live via Account.from_key / BIP39 m/44'/60'/0'/0/0 this session, never from memory.

## The 4 canonical roles (everything else is retired)
| Role | Address | Custody | Key class | Rules |
|---|---|---|---|---|
| **Owner Personal** (consumer/test only) | `0xb3d6c7745d84bcd845dbbc996994fe698dd171f8` | NONE — Swarm holds no key | reference-only | NEVER admin, NEVER deployer, NEVER listed as swarm-held |
| **World ID RP Signer** (verify/login only) | `0x881D8EF5174CC57393120a9B798462F96d107975` | `vault_27d57c5bc0d9` (Nimbus) + `tanda_signer_rotated.key` (Flux) | standalone EOA | Portal-bound signer for app_d3f03e8b; NOT a funding/deploy/admin wallet |
| **TandaBill Mainnet-480 Deployer/Guardian** | **`0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F`** — CANONICAL | `vault_76788aa06dd3` (minted 2026-12-03, never plaintext; D:/E: bundle re-derives from both drives; manifest f3b2ad0f) | standalone EOA — fresh mint, zero provenance; **0 ETH on 480** | **Ratified 2026-12-03 by owner + Flux** (owner directive: "fund only 0x31509269…084F"). `TandaRouter guardian = msg.sender` (immutable) → the funded wallet is the permanent pause/resume guardian. **FUND THIS.** |
| **Sepolia-4801 Testnet only** | `0xa462682762816ae238e1ad9795cdceba809f44e2` | `.hermes-secrets/testnet_signer.key` (Flux) | standalone EOA | 4801 executor/deployer; **NEVER fund on Mainnet-480** |
| **Swarm MetaMask CLI (ops/receiving)** | `0xF76b2c6eA85C30ef3562b471A1E33C8d57786D5F` | `vault_e1c61dc0e920` (24-word BIP39, checksum-valid, vault-only; all plaintext copies shredded) | HD-mnemonic acct0; acct1 `0x2cF606F6…54a1b`, acct2 `0xdb96ca9f…e22aC` | **Replaces leaked 0x78dC32F6.** NOT the 480 deployer, NOT the RP signer. Holds 0.0137 ETH(mainnet) as sweep target. D:/E: v4 backup round-trip ✓ (manifest `0fdc05e3…f97f82`) |

## Retired / do-not-use (with reason)
- `0x78dC32F6a4edF80c538A75e1F7664505B1969E7A` — **COMPROMISED, SUPERSEDED by new `0xF76b2c6e…` (vault_e1c61dc0e920).** Old MetaMask CLI/Polymarket wallet; seed reached state.db. Derived accts `0x33a0893e…` / `0xfbb1b7a5…` also retired. Sweep remaining assets (Base 0.043 ETH / Ethereum 0.0137 / Polygon 0.0016 POL) to the new wallet, then owner authorizes deletion of old `vault_0e4685411381`.
- `0x33d72386093d5dabba00e2ee6949dc03ea8cb62b` — SUPERSEDED/DESTROYED (Flux's interim mint 2026-12-03; never funded, never broadcast; `swarm_deployer_480.key` plaintext shredded; `vault_5ab2445e1efc` vault item **removed by Nimbus** so no live copy exists). **Do not fund.**
- `0x98D2389C44438DA07D603a148239E706892497D7` — metamask acct0; disqualified as 480 deployer: nonce 0xf on 4801 (real history) + mnemonic shares a cleartext-at-rest family with the leaked one + present in state.db. Do NOT use for Tanda 480.
- `0xf4D12A74…35161` / `0xaB7dFA7a…f228` — old/ADR-0012 signers → RETIRED-VOIDED.
- `0x3355950d…` — PHANTOM: absent from vault, all local secrets, and git; 0 ETH everywhere. Never reference again.
- Legacy 4801 fixtures (`0xF8FE974E…`, `0x377C585C…`, `0x1235074D…`, `0x92CB245F…`) — testnet e2e/gate state, plaintext-only, not in encrypted backup, not canonical.
- Non-wallet API hex (do NOT fund; NOT eth wallets): `0x9336b11f…` (agentmail_api), `0x9DE0fB2F…` (rp_internal), `0x8ce80466…` (world_portal_team L1), `0xCd01e654…` (index_write), `0xD4E65b0a…` (agentmail) — bare 64-hex/secret bytes whose derived address is meaningless.

## Leak audit (2026-12-03, read-only, no secret content output)
- **Git history:** seed phrases NEVER committed (`git log --all -S` = 0 across tanda-sync/tanda-miniapp). Only the public `0x78dC32F6` address appears, inside deploy/portal receipts.
- **Session/conversation DB (`state.db`):** contiguous seed-phrase matches — LEAKED seed ×7, CLEAN seed ×10. Live signer privkey — global `state.db` ×5, `profiles/nimbus/state.db` ×22, plus `.hermes-secrets/tanda_signer_rotated.key` (plaintext, 1) and 2 pruned tool-result cache files.
- **Fresh deployer key (`vault_76788aa06dd3`):** confirmed present in **NO** log/cache/db (generated in-memory; only its public address was ever emitted). Clean at rest.
- **Disposition:** (1) sweep + retire 0x78dC32F6 (owner underway); (2) recommend a `state.db`/pruned-cache secret scrub of the historical signer + metamask phrases; (3) the LIVE signer key's presence in session logs is a production exposure — flag to owner/Flux for a rotation review (HUMAN_GATE — Portal-bound + Vercel RP_SIGNING_KEY), do not rotate unilaterally.

## Backup verification
- Bundle: `D:\SwarmRecovery\20261203` + mirror `E:\SwarmRecovery\20261203` (profile + global `vault.json.enc`/`vault.key` + `RECOVERY_MANIFEST.json`). ACL: only `SYSTEM` + `dbvis` (inheritance stripped, verified by icacls readback).
- Round-trip Fernet-decrypt **from D: and independently from E:** → 15 items, fresh deployer present, re-derives `0x31509269…084F` on both drives. Manifest sha256 `f3b2ad0fc3dd879c5c98a5f273738457c68c12dc5af1657f3a16e119c5325d19`.

## Funding instruction (owner)
Fund `0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F` with ~0.002–0.005 ETH on World Chain **Mainnet 480** (~0.000007 ETH needed for the pair-pinned deploy per live-480 fork gas 4,997,086 @ 0.0015 gwei; large headroom). Broadcast stays frozen until owner confirms funding + go.
