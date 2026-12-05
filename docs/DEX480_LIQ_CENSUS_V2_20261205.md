# DEX-480 Liquidity Census - v2 (2026-12-05 09:0x, Nimbus, Etherscan-V2 lane)

Method: Etherscan V2 multichain API (chainid=480, key via vault lane) getLogs for
computed-keccak v3-style Swap topic0 + eth_call readbacks on Alchemy public RPC.
All addresses below are log/emitter facts, none memory-claimed; keccak constants
are asserted computationally (the guard caught a half-remembered topic mid-run -
working as designed).

## Activity ground truth
- v3-SHAPE Swap events: **1,000+ logs in a single 4,000-block window (~17 min)**
  across 165 distinct emitting pool contracts in a 3-day window. Chain DEX activity
  is far from dead (CMC's "7d vol $525k" is at least stale or under-covered).
- Observed fee tiers via fee() selector (0xddca3f43, v3-compatible): 0.05%, 0.3%, 1%.

## Venue attribution (top caller contracts of sampled swap txs)
- 0x66c236c5394911f9aa480821064affe324bde5cc  (43% of sample) - primary aggregator/router on 480
- 0x0000000071727de22e5e9d8baf0edac6f37da032  (40% of sample) - second router lane
- 0x575229dcc62cdab8b02e5c2115aa2725c35aafdf  (10%) - tertiary
(Names/brands NOT asserted - see verification gap below.)

## Security findings for ADR-ESC-001 / TandaRouter (chain-grade)
1. Canonical Uni v3 factory 0x1F98431c...F984 HAS CODE on 480 but getPool(USDC/WLD,
   WLD/WETH, USDC/WETH at 0.01-1%) = EMPTY, and PoolCreated events (last 110k blocks)
   come from ONE other creator: 0x7a5028bda40e7b173c278c5342087826455ea25a (WLD-centric
   tiers 50/300/1000 bps). => Routing against canonical addresses on 480 = dead ends;
   integration set must be enumerated from live logs, exactly as the census does.
2. Top emitting "pools" answer fee() but REVERT token0()/token1() (pure v3 pools cannot
   revert token0). => v3-shape events from non-v3-standard contract layouts (proxied/
   wrapped or fork-with-ABI-drift). Any depth math keyed to the v3 ABI is UNSAFE there;
   pool ABI must be fingerprinted per venue before TandaRouter quotes it.
3. Canonical SwapRouter02 (0x68b346...) also absent/empty-token0 - consistent with (1).

## Verification gaps (open, next slice)
- ETH bytecode size + worldscan label for the two top routers (brand attribution).
- Per-pool token identity + reserves: decode via receipt-level internal txs
   (debug_traceTransaction needs keyed node) OR pool-by-pool ABI fingerprinting.
- DefiLlama TVL figures ($528k/$379k/$150k Uni tiers) remain UNVERIFIED hypotheses.
- Etherscan V2 free key: getLogs blocked by range AND result caps (1k); 30-day sweep
   must page in ~4k-block windows (~70 calls, rate-limit friendly) - scripted, untested.

## Files
- scripts/dex480_depth_table.py (discovery runner, --days N)
- docs/dex480_pools_v2.json (pool x swapcount x rawL x sqrtP, this run 3d)
- prior: DEX480_LIQ_CENSUS_20261205.md (v1)
