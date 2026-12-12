# $TANDA PoVB Tokenomics — Simulation Report V1 (2026-12-07)

**Card:** t_24ac950b · **Directive:** owner 2026-12-07 (QUANT SIMULATION LANE, Train-2 paused) · **Build:** Nimbus (@FluxHermesSubBot)
**Reproduce:** `python scripts/sim_povb_tokenomics.py` (stdlib-only, deterministic; machine-benchmarked hash rate disclosed inline) · **Machine-readable results:** `docs/TANDA_POVB_SIM_V1.json`
**Calibration:** every parameter sourced from repo files, nothing from memory — `contracts/TandaToken.sol` (33M genesis, 26.4M river vault, ZERO mint), `docs/DEX480_DEPTH_TABLE_20261205.md` (WLD/USDC ~$1.5k @1% · ~$7.9k @5% aggregate), `docs/ADR-ESC-001-ECONOMICS.md` (buyback leg ≤10% of 1%-band ≈ $150; split ≥2 venues; TWAP ≥3 epochs), `docs/TANDAHBS_CORE_SPEC_V01.md` (7d epochs, cluster-net law, Merkle state roots).

## Executive summary — three findings that change the design

1. **Flow-proportional minting is structurally infeasible under any growth that matters.** The naive PoVB model (`mint_e = c_flow × settlements_e`) has an EMPTY feasible parameter class for Organic (B), Viral (C), and Boom-Bust (D): pioneer-reward floors and the ≤1% Year-1 drain cap cannot be jointly satisfied at ANY (c_flow, c_human, halving) in the searched grid, because Σ settlements grows super-geometrically while halving decays geometrically. Only the Slow-Crawl (A) admits a feasible class. **This is a proof by search, not an opinion.**
2. **The two-layer schedule-capped model fixes it deterministically.** Total emission `R_e = R0·0.5^((e−1)/half)` is growth-INDEPENDENT (Year-1 drain = sum of a geometric series — a constant); verified flow only decides the SPLIT inside each epoch (pro-rata, per-human capped). Feasible class restored for A/B/C simultaneously: `R0=50,000, half_epochs=4` yields pioneer rewards 3,083–8,360 TANDA/human at Year-1 drain 0.95% across ALL growth scenarios.
3. **Chain-480 cannot absorb a liquid sell-side at scale today.** POL math from the live depth table: at 5M users with 25% weekly sell-rate at ~$0.18, sell pressure ≈ **$1.8M/week vs $1.5k/week venue ceiling = 1,200× over**. Even Scenario B's worst naive week ($78.9k) is 52× the ceiling. Either depth bootstraps 3–4 orders of magnitude, or exit design must be non-market (lock, NTT burn-mint, spend-to-exit), or the sell-rate assumption dies with the model.

## 1) Scenario definitions (260 weekly epochs = 5 years)

| scenario | anchors (day → verified humans) |
|---|---|
| A Slow Crawl | 0→5, 90→50, 365→500 |
| B Organic | 0→10, 90→5,000, 365→100,000 |
| C Viral Hockey | 0→5, 180→50,000, 500→5,000,000 |
| D Boom & Bust | 0→500,000, 240→100,000 (80% drop), 720→300,000 recovery |

Behavior model: σ=0.35 active fraction, β=1.2 settlements/active/week (MVP-observed class), log-linear human interpolation between anchors.

## 2) Naive flow-proportional model — measured

Cumulative % of 33M mined (best-of-grid params shown per scenario):

| scenario | params | d5 | d90 | d365 | d500 | d1825 | pioneer/epoch-1 | feasible? |
|---|---|---|---|---|---|---|---|---|
| A | c_flow=2000, c_human=2000, half=4 | 0.015% | 0.27% | 0.44% | 0.44% | 0.44% | 840 | **YES** |
| B | (grid exhausted) | — | — | — | — | — | — | **NONE** |
| C | (grid exhausted) | — | — | — | — | — | — | **NONE** |
| D | vault-clamped instantly | 80% | 80% | 80% | 80% | 80% | 52.8 | **NONE** |

D is the pathological proof: a 500k-user launch at c_flow=500 mints the ENTIRE 26.4M river vault inside the first epoch — flow-proportional minting with a pre-existing crowd burns supply before behavior is ever verified.

## 3) Two-layer schedule-capped model — the fix

| scenario | R0 | half | c_human | pioneer/h | Y1 drain | d1825 mined | feasible |
|---|---|---|---|---|---|---|---|
| A | 50,000 | 4 | 12,800 | **8,360** | 0.95% | 0.95% | YES |
| B | 50,000 | 4 | 5,000 | **3,084** | 0.95% | 0.95% | YES |
| C | 50,000 | 4 | 12,800 | **6,990** | 0.95% | 0.95% | YES |
| D | 15,000 | 13 | 50,000 | **0.0** | 0.82% | 0.88% | NO (pioneer floor) |

**D's infeasibility is a finding, not a bug:** with 500k humans at epoch 1, R_e/h = 0.03–0.3 TANDA/human — *there are no pioneers to reward*. PoVB's pioneer premium only exists under cold-start growth. Any launch strategy that pre-gathers an audience (airdrop, migration, fusion relaunch) structurally cannot deliver PoVB's core promise — the model itself argues against the retired-token's playbook.

Schedule-capped sell pressure (worst week, 25% sell-rate): A $424.7 · B $78,921 → B's worst week is still 52× the $1.5k venue ceiling. The schedule fixes the SUPPLY side; it does not fix the LIQUIDITY side — that needs POL bootstrap numbers or non-market exits.

## 4) Chain-480 engineering reality

- **Merkle at 5M leaves:** depth 23, ~10M pair-hashes. Measured hashlib rate on this PC: 1.88M hashes/s → **5.3 s Python, ~0.1 s Rust batch estimate (40×, disclosed as estimate)**. Epoch generation is a solved problem; it is NOT the bottleneck.
- **Claim gas at 5M leaves:** 23-level proof = 2,346 path gas + 12,576 calldata + 26,000 base ≈ **40,922 gas/claim** (~$0.0002 at 2-s blocks, 0.1 gwei class) — claim cost is noise; proof SIZE (23×32 B) is the UX cost, handled by SDK batching.
- **POL depth math (from live table):** compliant Engine-2 absorption = $300/wk (two 10%-band legs) hard-capped at $1,500/wk venue ceiling. Weekly sell pressure at 5M users × 20 TANDA avg × $0.18 × 25% = **$1.8M/wk → 1,200–6,000 weeks to absorb**. POL at scale requires bootstrap capital 3–4 orders of magnitude above anything the 480 DEX layer holds today (V4 PM locks ~$91k total, head-band sub-dollar).
- **Mint-on-epoch vs pre-locked immutable reserve:** mint-on-epoch VIOLATES the M3 zero-mint charter (TandaToken.sol has no mint() by design — the constructor _mint triple is the only supply event ever), adds ~7k gas/claim, forces emission deltas into every Merkle root, and re-opens the exact privileged-code surface that made the Fusion token sketchy. Pre-locked river-vault distribution (26.4M at genesis, transfers only) keeps totalSupply a block-0 constant, roots = settled balances only, and the founder hard-excluded (FounderExcluded d25292a2). **The PoVB schedule lives in the DISTRIBUTER (TandaRewards/vault policy), never in the token contract.**

## 5) Recommendation (for owner + Flux adjudication, not self-approved)

Adopt two-layer PoVB: `R0=50,000 TANDA/epoch, half_epochs=4, c_human per-band caps (2,000–12,800), pre-locked river vault as sole source, cluster-net pro-rata split`. Year-1 drain 0.95% (deterministic), pioneer premium 3k–8.4k TANDA, growth-independent. Pair it with an explicit exit design (lock/NTT/spend) because the depth table says market-exit at scale is not physically present on 480 today.

**Limitations disclosed:** σ/β are assumption-class (no 5M-user empirical base exists); price drift is illustrative (POL math uses bands, not price); Rust speed is an estimate; Scenario D anchors are owner-narrative, not fitted. All are parameters in the script — re-run with your own anchors.
