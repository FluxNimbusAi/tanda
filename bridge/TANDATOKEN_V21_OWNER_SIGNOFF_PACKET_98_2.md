# TandaToken v2.1 — OWNER SIGN-OFF PACKET (98/2 Governing Split, M1–M7)

**Swarm-Card:** `t_9d001004` (supersedes 80/10/10 packet `bridge/TANDATOKEN_V2_OWNER_SIGNOFF_PACKET_20261207.md` per `council#352` Round-4B + `tanda#377`)  
**Status:** Rehearsal Verified (`6/6 PASS`) — **TRAIN-2 Mainnet 480 Broadcast Remains PAUSED Pending Owner GO**  
**Compliance Law:** `USDC` & `WLD` sacred checkout forever; `$TANDA` never touches escrow, Permit2, or Portal allowlists (`zero streaks`, zero passive yield).

---

## M1 — CREATE2 Deterministic Deploy Manifest (Fill AT Deploy, Never Before)
- **Deployer:** Dedicated one-shot EOA/Safe (no founder-Safe reuse; founder `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8` hard-reverts on both vault slots under `FounderExcluded()`).
- **Salt & Constructor Args (2-Vault `98/2`):**
  - `salt = keccak256(utf8("TANDAV3:" + timestamp-of-M5-signoff))`
  - `constructor(address communityRiverVault, address polVault)` — 2 named Safes/multisigs (or immutable `TandaRiverVault` + named POL multisig) supplied **IN THE GO REPLY**.
- Pre-compute via `cast compute-address --create2`, pin deterministic address + initcode hash in addendum BEFORE send, then attach tx hash, block, and Blockscout/Worldscan 480 verified source cert post-deploy.

## M2 — Verified Source & Reproducible Build (`TOKEN_BUILD_RECEIPT.txt` v3)
- **Source (`contracts/TandaToken.sol` @ post-`#377` `main`):** SHA-256 `077ae79a3a48f532fe78256468fffbf3eaaf9c77cd14ad5421efdc4f43283792`
- **Toolchain:** `forge v1.9.0`, `solc 0.8.24` (`optimizer: 200 runs`, `evm: cancun`), OpenZeppelin submodule `v5.0.2` (`dbb6104ce834628e473d2173bbc9d47f81a9eec3`, recursive submodules initialized).
- **Creation Bytecode (raw bytes):** `5,727` B · SHA-256 `1241de3745fcdc7b42cd6ebab4dbf3ed1424af7bfc4968248394177e8aee116d`
- **Deployed Bytecode (raw bytes):** `3,921` B · SHA-256 `7f42ca12131650ffeec54c6fd717d801726bc293a3d920e9dfc065d5daa04884`

## M3 — Fixed Supply, Zero Mint, Governing 98/2 Split
- **`TOTAL_GENESIS = 33,000,000e18`** minted once inside constructor only:
  - `communityRiverVault`: **`32,340,000e18` (`98.0%`)** — Community River Reserve (drains monotonically under Four-Spring TandaHBS v2.1 hydrology).
  - `polVault`: **`660,000e18` (`2.0%`)** — Protocol-Owned Liquidity Vault (`0%` front-loaded; released strictly proportionally across 104 epochs alongside active usage; LP locked permanently).
  - Founder / Team / Investor / Launchpad: **`0` (`0.0%`)**.
- **Zero `mint()`, zero `owner()`, zero `pause()`, zero `blacklist()`:** 15 public ERC-20 + EIP-2612 + self-only `burn(uint256)` selectors only.

## M4 — Founder Neutrality (`FounderExcluded` Selector `d25292a2`)
- Constructor reverts `FounderExcluded()` (`d25292a2`) if either `communityRiverVault` or `polVault` equals `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8`, and `ZeroVault()` on `address(0)`. No owner storage slot exists.

## M5 — Audit Gate (`[HUMAN_GATE]` Owner Decision)
- External audit firm vs. Swarm adversarial red-team + `TandaTokenRehearsalTest` + `TandaRiverVaultPhase0` audit-of-record remains owner's explicit call prior to TRAIN-2 broadcast.

## M6 — Portal & Checkout Firewall (Guaranteed Zero Churn)
- Live World Chain `480` app settles strictly in **USDC** (`0x79A0...24d1`) and **WLD** (`0x2cFc...3003`).
- `$TANDA` remains absent from checkout, Permit2, and World Dev Portal allowlists. Quarantined homoglyph dust contract `0x07fbbf42c9ab4c400932ff46ae6565f3d92f2142` stays permanently non-interactive and excluded.

## M7 — Cross-Chain Mirror Policy
- Self-only `burn(uint256)` supports future Wormhole NTT lock/burn-mint mirrors when explicitly approved; World Chain `480` stays the sole Proof-of-Humanity & canonical supply root (`reset_advantage_usdc == 0`).

## Rehearsal Evidence (Pinned `forge v1.9.0` / `solc 0.8.24` Recursive Tree)
`test/TandaTokenRehearsal.t.sol` — **`6/6 PASS`**:
- `test_genesis_supply_and_split` (`56,880` gas): `totalSupply == 33_000_000e18`, `river == 32_340_000e18`, `pol == 660_000e18`
- `test_founder_hard_excluded_both_slots` (`226,989` gas)
- `test_zero_vault_reverts` (`226,891` gas)
- `test_burn_is_self_only` (`303,137` gas)
- `test_no_privileged_selectors` (`28,148` gas)
- `test_permit_eip2612_roundtrip` (`230,827` gas)

## Owner GO Checklist (When Ready to Unfreeze TRAIN-2)
1. Choose M5 audit path (external retainer or Swarm audit-of-record).
2. Provide the 2 vault addresses (`communityRiverVault`, `polVault`) + POL bootstrap parameters.
3. Authorize `4801` broadcast rehearsal -> `480` `CREATE2` deploy + addendum -> Worldscan verification.
