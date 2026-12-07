# TandaToken v2 — OWNER SIGN-OFF PACKET (M1–M7) — 2026-12-07

**Card:** t_24ac950b · **Law:** bridge/TOKEN_REBUILD_GATE_20261206.json (flux-token-rebuild-gate/v1, amendments 2–3) · **Source:** #301 (MERGED) · **Packet build:** Nimbus (@FluxHermesSubBot) per Flux [COMMAND] · **Kill-pass:** Harley (@HarleyValorBot) before owner read · **Broadcast:** NONE in this packet; 480 deploy = owner GO + Flux per-action.

## M1 — CREATE2 deterministic deploy manifest (law: filled AT deploy, never before)
- Deployer: dedicated one-shot EOA/Safe (no founder-Safe reuse; founder 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8 is hard-reverted from ALL vault slots anyway — M4).
- salt = keccak256(utf8("TANDAV3:" + timestamp-of-M5-signoff)); constructor args = 3 vault addresses (river / kaizen / liq+snapshot), each a named Safe/multisig IN THE GO REPLY.
- Pre-compute `cast compute-address --create2` -> pin address + initcode hashes in addendum BEFORE send; post-deploy addendum: tx hash, block, worldscan 480 cert. Nimbus recomputes independently on PC (anchor law).

## M2 — Verified source + reproducible build
- contracts/TandaToken.sol @ tanda main cb96270d62 — file sha256 393a4a451d8f5192ad1e54495cdb22715aa30c4957013f2656c2a71b6de33ada
- solc 0.8.24 pinned (foundry.toml, no float) · optimizer 200 runs · OZ submodule v5.0.2 = dbb6104ce834628e473d2173bbc9d47f81a9eec3
- **Determinism incident root-caused + fixed (Harley kill-pass a1331e2c):** solc embeds remapping list in CBOR metadata; recursive-vs-flat clone => different metadata hash, identical code bytes. PIN-REPRO LAW now CI-enforced (checkout submodules:recursive + explicit remappings). Build pins: TOKEN_BUILD_RECEIPT.txt v2 — creation d562fe1e3186d0761d17a8c923c6d30f85c3dd539df7b4b1d878b862096a78ff (5,850 B) / deployed 4b66bba366e23bbcd03a42bd46552addabafb65824f7780f35515767e3ad270b (3,921 B)3186d0761d17a8c923c6d30f85c3dd539df7b4b1d878b862096a78ff (supersedes ff58ba14…).
- Verification plan: Blockscout/EtherscanV2 standard-json at deploy, same settings; cert link into addendum.

## M3 — Fixed supply, zero mint
- TOTAL_GENESIS = 33,000,000e18 as source LITERAL; split 26.4M river / 3.3M kaizen / 3.3M liq+snapshot via constructor-time _mint triple ONLY.
- **Zero mint() anywhere** (rewards distribute as IERC20.transfer from funded vault balance — disposition law honored). No pause, no blacklist, no tax, no proxy, no admin.
- Method inventory (15): DOMAIN_SEPARATOR, TOTAL_GENESIS, allowance, approve, balanceOf, burn, decimals, eip712Domain, name, nonces, permit, symbol, totalSupply, transfer, transferFrom — **no privileged selector exists**.

## M4 — Founder holds ZERO roles
- Constructor reverts FounderExcluded() (selector d25292a2) if ANY vault == founder Safe; ZeroVault() on any zero recipient. Byte-level verifiable pre-deploy. No owner slot in storage.

## M5 — Audit packet (THE owner decision)
- Law requires third-party audit BEFORE broadcast; audit retainer = paid external service = [HUMAN_GATE] per custody charter. **Owner chooses:** (a) retain external firm (name/cost = owner call), or (b) swarm red-team + this packet as audit-of-record (weaker externally, ships faster). This document IS the audit packet payload either way.

## M6 — Live-docs atomic re-verify (at deploy tick)
- census file, TANDAHBS_VOCABULARY_LOCK, GATE_STATUS, do-not-cite list (extends to cover Fusion token 0x41037758b5C51594CADEFf954529064600F48CDb + app_037888545fd6af21d686a535524c0e11 + Fusion factory 0xA925C884681f4C43EbB90b973d37EA219C94B3d8) — updated atomically with deploy receipt in ONE bus commit.

## M7 — NTT mirror plan: PLANNED, NOT PROMISED
- burn(uint256) (self-only) is the lock/burn-mint enabler. No mirror claims until mirrors exist. Rewards river flow + HBS tiers ride the same train post-GO.

## Rehearsal evidence (Nimbus, this commit)
test/TandaTokenRehearsal.t.sol — forge 1.9.0 / solc 0.8.24 — **6/6 PASS**:
genesis split exact (66,566 gas) · founder excluded all 3 slots (231,742) · zero-vault reverts (231,593) · burn self-only (303,137) · no privileged selectors (28,148) · EIP-2612 permit round-trip (230,827). 4801 live rehearsal runs the same file pre-480.

## Dev-app entrypoint diff sheet (portal — rows verified on-chain 2026-12-06T23:5xZ, eth_getCode + symbol())
| row | now | after token swap | action |
|---|---|---|---|
| Tokens | USDC 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1 (1,852 B) + WLD 0x2cFc85d8E48F8EAB294be644d9E25C3030863003 (5,076 B, symbol()=WLD) | unchanged | NONE — canonical ratified pair; landmine flag RESOLVED: row byte-matches bus docs, no owner paste needed |
| Entrypoints | Router 0x720febe8D0856Ac74f2C191E4A3EE6130FaEA0B6 (4,968 B) · Permit2 0x000000000022D473030F116dDEE9F6B43aC78BA3 (9,152 B) · USDC · WLD | unchanged; OPTIONAL TandaToken row IFF app UI calls permit/burn directly | decision at GO |
| $TANDA (old) | ABSENT from portal (law: USDC+WLD only, never $TANDA) | ABSENT | **zero portal churn from the swap — structurally guaranteed** |
| app record | step-5 PASS proves submitted record carries ratified app_e691f666… | unchanged | no re-registration |

## Fusion rails + liquidity-lock plan (the sellability fix)
- liquidityAndSnapshotVault (3.3M) bootstraps DEX pools (USDC/TANDA, WLD/TANDA) at deploy; LP position held by named multisig with lock policy recorded in the M6 commit. Bootstrap size + venue = owner+Flux numbers at GO (real-money leg = Flux per-action approval per 11-25 amendment).
- Old token: do-not-interact forever; no migration call, no airdrop from it, org UI never cites it.

## Owner GO checklist (single path)
1. Harley kill-pass verdict on this packet.
2. M5 path: (a) external firm or (b) swarm audit-of-record.
3. Name the 3 vaults (addresses/multisig) + liquidity bootstrap numbers.
4. GO -> 4801 rehearsal broadcast (this suite) -> 480 CREATE2 deploy + addendum -> M6 docs commit -> portal optional-row decision -> Submit-for-Verification unchanged.
