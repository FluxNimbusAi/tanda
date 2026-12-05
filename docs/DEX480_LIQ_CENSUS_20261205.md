# DEX-480 Liquidity Census - v1 recon notes (2026-12-05, Nimbus)

Purpose: ground-truth liquidity available to the Glass Pipe fee-swap lane
(ADR-ESC-001 section 4 open item) and to any future $TANDA buyback. Chain 480
mainnet, Alchemy public RPC.

## Chain-verified facts (eth_call / eth_getCode, this session)
- Token identities CONFIRMED by symbol() readback (never assumed):
  USDC  0x79A02482A880bCE3F13e09Da970dC34db4CD24d1  -> "USDC"
  WLD   0x2cFc85d8E48F8EAB294be644d9E25C3030863003   -> "WLD"
  WETH  0x4200000000000000000000000000000000000006   -> "WETH"
- Canonical Uniswap V3 factory address (0x1F98431c...F984) HAS code (2109 bytes,
  minimal proxy) on 480, but getPool returns EMPTY for USDC/WLD at 0.01/0.05/0.3/1%
  and for WETH/WLD + WETH/USDC at 0.05/0.3%. => World Chain's active Uni v3
  liquidity is NOT under the canonical factory. Docs themselves warn:
  "do not assume contracts are deployed to the same addresses across chains".
- Uniswap canonical quoter address also has code but is moot without the right factory.
- Public Alchemy endpoint refuses eth_getLogs even at 9k/1k ranges here (HTTP 400):
  event-scan enumeration needs the Etherscan-V2 key lane or a keyed RPC.

## Third-party numbers (UNVERIFIED hypotheses, to confirm against chain)
- DefiLlama protocols API (03:3xZ): World Chain Dexs TVL ~ Uni V3 $528k,
  Uni V4 $379k, Uni V2 $150k, everything else dust (Dackie/Sushi ~0).
- CoinMarketCap chain ranking (search snippet, Oct-Nov 2026): 7d DEX volume $525k,
  DEX liquidity $1.97M, 22 DEXs, 535 unique traders/7d.
- Cryptonist/DefiLlama (Oct 3): chain DeFi TVL $45.5M, dominated by Morpho Blue
  ($43.3M) - DEX share is tiny; stables in circulation $17.9M.

## Implications for the Glass Pipe (design-grade, from verified facts)
1. Aggregate WLD/stable liquidity on 480 is SIX-FIGURE at best (~$1.1M dexcents across
   Uni v2+v3+v4). A 100% fee-to-$TANDA buyback from consumer-sized bill fees (cents)
   is far inside available depth - BUT the swap must be size-routed or TWAP-spread
   across venues; single-transaction institutional volume would move this market.
   Tier 4 institutional fee streams MUST NOT assume one-venue execution on 480 today.
2. The canonical-factory mismatch means TandaRouter's quote path must be built from
   an ON-CHAIN-ENUMERATED pool set (via keyed Etherscan V2 or a World Chain subgraph),
   never from hardcoded Uniswap canonical addresses. This is a hard security finding
   for the ADR's "no custody by construction" claim: routing to an empty factory is
   griefing, routing to an unverified one is worse.
3. Depth baseline for monitoring: re-measure weekly (cron lane) - census delta is the
   honest "is the pipe getting safer" signal for the community.

## Next slice (blocked on key lanes, 10 min of work once unblocked)
- Etherscan V2 (key present in secrets lane; skill etherscan-family-verify) chainid
  480: FreeTransactionList / token transfers for USDC<->WLD swaps last 30d ->
  venue attribution (which router addresses actually execute swaps) -> pool census
  -> slot0/liquidity eth_call depth table at 10/25/50/100% price-impact sizes.
- Deliverable: docs/DEX480_DEPTH_TABLE.json committed via swarm_commit + bridge line.
