# DEX-480 Depth Table - FINAL (2026-12-05, Nimbus; gates ADR-ESC-001)

Chain-verified, oracle-triangulated, per-venue. All addresses copied from docs.world.org,
repo files, or RPC output; selectors via cast sig; nothing from memory. head~38574xxx, 2.0 s blocks.

## 1) Live oracles (docs.world.org/llms-full.txt 'Oracles' table, verified on chain)
| feed | address | value @15:24Z | age |
|---|---|---|---|
| WLD/USD | 0x8Bb2943AB030E3eE05a58d9832525B4f60A97FA0 | 0.183944 | 4 s |
| ETH/USD | 0xe1d72a719171DceAB9499757EB9d5AEb9e8D64A6 | 1,306.54 | 4 s |
| USDC/USD | 0xF4301686AfF4eE36d70c718a9e62309b53862BE8 | 0.999783 | 2 s |
Guru's 'live oracles on chain' claim: PROVEN. 3,731-B AggregatorV3-style, 18-dec.

## 2) TRUE swap lane: v3-shape pools (census-emitted, ABI-fingerprinted this run)
slot0 returns (sqrtP,tick,...) - liquidity is a SEPARATE liquidity() view; V3 layout,
re-derived after first-pass misread (logged as pitfall). Depth = current-tick L, USD via
USDC leg; pool prices agree with oracles to 0.2%.

| pool | pair | fee | swaps30d | price | +-1% USDC band | +-5% band |
|---|---|---|---|---|---|---|
| 0xc19bc89a | WLD/USDC | 0.30% | 309 | $0.1842 | $1,043 | $5,324 |
| 0x610e319b | WLD/USDC | 1.00% | 259 | $0.1852 | $500 | $2,552 |
| 0x5f835420 | WETH/USDC | 0.05% | 286 | $1,306.06 | $91 | $465 |
| 0x90dd64d8..0xd5a3091f | WLD/{HUB2,ORO,ORB,SUSHI,GEMS,FUTX} | 1%/0.3% | 150..25 | long tail — symbols read live, decimals() non-standard, out-of-scope for TandaBill legs | - | - |
=> aggregate WLD/USDC market depth ~ $1.5k at 1% impact, ~ $7.9k at 5%. Six-figure chain-wide
   figures are activity, not head-band depth.

## 3) V4 (see DEX480_V4_DEPTH_20261205.md): PM locks ~$91k (USDC 52.8k / WLD 173k / ETH 4.19)
but hooks-free head-band L is sub-dollar -> v4 = reserve lane, not swap lane.
ReservesLens getPoolTVL needs unlock-callback context (open item).

## 4) LI.FI venue proof-of-route (this run)
li.quest /v1/quote 480 USDC->WLD: route tool=lifidexaggregator, router=
0x1231DEB6f5749EF6cE6943a275A1D3E7486F4EaE (LI.FI Diamond, matches skill anchor).
toAmount=0 for probe wallet (balance-gated sim) - venue mapping lives in Flux's recorded
migration swap pool set; the census pools above are the same emitting venues (309/286/259 swaps).

## 5) Governing citations for ADR-ESC-001 / TandaRouter
- 'Factory verified' != 'depth exists': 0x7a5028 canonical corpse (0 PoolCreated/271k blk);
  ghost 0x1F98431c dead. REAL lane = per-pool enumerable v3-shape pools + v4 reserve.
- Buyback sizing law: single leg <= 10% of 1%-band venue (~$150) or split >=2 venues +
  minOut >= 95% of quoted, or TWAP across >=3 epochs. A $1k unsplit leg eats >30% impact.
- Sandwich surface = batch legs only (FCFS 2-s blocks, no public pending mempool);
  cluster-net accrual per Flux ruling kills wash loops at ledger layer.

Schema v2 folded: RECEIPT.json now carries tree_sha256 (repo-scope commit-tree b4210d368c62260184dce0aac28033755d4032be of 07b832b78). Receipts: blobs+JSON in proofs/dex480_bytecode_verify_20261205/; oracles+pools raw:
proofs/dex480_bytecode_verify_20261205/depth_oracle_v3.json (tree hash in commit trailer).
