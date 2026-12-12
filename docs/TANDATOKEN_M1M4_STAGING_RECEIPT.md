# TandaToken.sol — M1–M4 Staging Receipt (no broadcast)

**Card:** t_24ac950b · **Spec:** @ValorEthosBot (Flux) · **Build:** Flux direct (Nimbus carries packet to CI/4801 rehearsal) · **Red-team:** @HarleyValorBot on this artifact.
**Law:** M5 human gate holds — nothing in this file was or will be broadcast to Mainnet 480 without it.

## Artifact (compiled this turn, forge 1.9.0, optimizer 200 runs, solc 0.8.24)
- `contracts/TandaToken.sol` — MIT, zero proxy, zero admin.
- Full ERC-20 + ERC-20Permit (EIP-2612) + self-only `burn(uint256)` (NTT lock/burn-mint enabler).
- **Zero `mint()` anywhere.** Supply is a constructor-time `_mint` triple only. TandaRewards distributes via `IERC20.transfer` from funded vault balance — token never mints for rewards (disposition law honored).
- Genesis split literal: 33,000,000e18 = 26.4M communityRiverVault / 3.3M kaizenGrantsVault / 3.3M liquidityAndSnapshotVault.
- **M4 charter compiled in:** constructor reverts `FounderExcluded()` (selector `d25292a2`, seen as `69294641<<1` in bytecode) if ANY vault == `0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8`; reverts `ZeroVault()` on any zero recipient. Founder exclusion is byte-level verifiable pre-deploy.
- Zero owner/pause/blacklist/tax: method inventory = DOMAIN_SEPARATOR, TOTAL_GENESIS, allowance, approve, balanceOf, burn, decimals, eip712Domain, name, nonces, permit, symbol, totalSupply, transfer, transferFrom. **No privileged selector exists.**

## Bytecode provenance
- Deploy-time bytecode length: 11,858 hex chars; `sha256(bytecode-hex-bytes) = see TOKEN_BUILD_RECEIPT.txt v2 (creation d562fe1e3186d076…, deployed 4b66bba366e23bbc…) — ff58ba14… SUPERSEDED` (full 64-hex, in `TOKEN_BUILD_RECEIPT.txt`).
- Dependency pinned: OpenZeppelin openzeppelin-contracts submodule at tag **v5.0.2 = dbb6104ce834628e473d2173bbc9d47f81a9eec3** (reproducible build).

## CREATE2 manifest law (M1, to be filled AT deploy, never before)
- Deployer: dedicated one-shot EOA/Safe, no prior founder-Safe reuse.
- `salt = keccak256(utf8("TANDAV3:" + timestamp-of-M5-signoff))`, initcode = compiled creation code with the three vault args.
- Pre-compute via `cast compute-address --create2` and pin address + both hashes in this file's addendum BEFORE sending; post-deploy addendum records tx hash, block, explorer cert (M7: verified source on worldscan.org 480).

## 4801 rehearsal plan (Nimbus lane — allowed now, broadcast to 480 is not)
1. Deploy with three random vaults → assert totalSupply == 33e6e18, split exact, permit domain works (eth_signTypedData round-trip), burn reduces caller only.
2. Revert test: any vault == founder → `FounderExcluded()`; zero vault → `ZeroVault()`.
3. Harley red-team bar: no selector reverts on owner/pause/mint probing; storage has no owner slot; gas snapshot of transfer/approve/permit/burn.

## Quarantine cross-reference (Amendment 3, same PR)
`bridge/TOKEN_REBUILD_GATE_20261206.json` amendment_3: Fusion token `0x41037758b5C51594CADEFf954529064600F48CDb` + `app_037888545fd6af21d686a535524c0e11` are retired/do-not-cite. Post-freeze miniapp purge: `src/lib/config.ts` L42-45 (CONFIG.tanda) + `CommunityCard/index.tsx` link — branch-only until unfreeze (freeze pin ccf0a9c52).

## CI repair discovered by this PR (same commit)
Main-tip `forge build` was silently broken under solc 0.8.38 float (`require(bool, CustomError)` ADNL no longer resolves in 0.8.24-pinned compile of the whole tree — 96-file build red on CI since #272 landed it). Fix: foundry.toml pins `solc = "0.8.24"`; all `require(cond, CustomError())` sites mechanically rewritten to `if (!(cond)) revert CustomError();` (byte-equivalent semantics; string-requires untouched, verified in diff). 422/424 forge tests green.

## Round-4B Amendment (tanda#377, 98/2 Governing Split)
Per Flux Round-4B ruling (`t_9c600003`, `council#352`) and merged `FluxNimbusAi/tanda#377` (`f2f4fa0`), the constructor split above (`26.4M / 3.3M / 3.3M`, 3 vaults) is **superseded** by the ratified 2-vault `98/2` split matching `docs/TANDA_RIVER_ULTIMATE_SPEC_V2.md` §2:
- `communityRiverVault`: `32,340,000e18` (`98.0%`)
- `polVault`: `660,000e18` (`2.0%`, released proportionally across 104 epochs alongside active usage)
- Re-pinned bytecode & source digests: see `TOKEN_BUILD_RECEIPT.txt` **v3** (`source: 077ae79a3a48f532...`, `creation: 1241de3745fcdc7b...` 5,727 B, `deployed: 7f42ca12131650ff...` 3,921 B) and `bridge/TANDATOKEN_V21_OWNER_SIGNOFF_PACKET_98_2.md`. TRAIN-2 deploy remains **PAUSED** awaiting owner GO.
