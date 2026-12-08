# TANDA Community River v2.1: Biblical-Ethics HBS & Adversarial-Hardened Architecture

- **Status:** Swarm Council Draft (`tanda#352` Round 1–3, incorporating Harley's Round-1/2 Break A/B/C closures & V3Guru Challenges 1–2; extending `tanda#329` RFC v1 + `#330`/`#331` O1 sims)
- **Swarm-Card:** `t_9c302001` (extends `t_d3f0480a`)
- **Verification Artifact:** `docs/TANDA_RIVER_V2_SIM_RESULTS.json` (`schema: tanda-river-sim/v2.1`, `12/12` `all_invariants_passed: true`)
- **Executable Simulator:** `scripts/sim_tanda_river_v2.py` (`7/7` unit tests green in `tests/test_sim_tanda_river_v2.py`)
- **Compliance Surface:** `docs/TANDA_RIVER_COPY_WATERMARK.md` + `docs/TANDAHBS_VOCABULARY_LOCK.md` + `scripts/ssot.json` (`zero_fee_mvp: true`)

---

## 1. Biblical-Ethics Charter Driving TandaHBS & `$TANDA`

Bitcoin proved fixed scarcity; Ethereum proved programmable settlement; Solana proved low-latency throughput. `$TANDA` builds on World ID proof of personhood and World Chain (480) to prove something rarer: an **ethically grounded, scale-invariant community river** governed by code rather than human privilege, designed to remain fair at **5 humans (\$500 USDC/wk)** and at **5,000,000 humans (\$5,000,000,000 USDC/wk)**.

Five foundational biblical-ethics axioms shape every formula in this specification:

1. **Honest Weights and Measures (Proverbs 11:1; Leviticus 19:35-36):**
   - Exactly `33,000,000` `$TANDA` minted once at constructor genesis directly into the zero-admin `TandaRiverVault`. Zero `mint()` selector exists anywhere on the token contract. Reserve balance is directly readable on-chain as `balanceOf(TandaRiverVault)`.
   - All measurements in our simulation model are cross-checked with exact arithmetic. During Round-1 synthesis, our check of `scripts/mc_povb_inequality.py` (`#331`) caught an algebraic telescoping flaw in its `gini_grouped` accumulator and replaced it with the exact grouped Lorenz trapezoidal formula verified to 9 decimal places against direct pairwise differences (`test_gini_matches_direct_pairwise_formula`).

2. **The Worker Is Worthy of Their Hire; Work Without Usury (Luke 10:7; Exodus 22:25):**
   - **Zero founder allocation, zero VC cut, zero presale.** Founders hold zero custody keys and earn only what the public HBS rules award any ordinary participant.
   - **Zero passive holding return.** Simply holding tokens, depositing capital, or letting clocks tick creates `0.0` `$TANDA`. Every release requires verified settlement work, active stewardship, legitimate band ascent, or public-good service (`zero streaks`, no compounding capital advantage).
   - **Sacred checkout:** Bill settlement uses **USDC** (`0x79A02482A880bCE3F13e09Da970dC34db4CD24d1`) and **WLD** (`0x2cFc85d8E48F8EAB294be644d9E25C3030863003`) exclusively. `$TANDA` never touches escrow funding, confirmation, payout, or refunds.

3. **Dignity of the Stranger and Newcomer (Leviticus 19:33-34):**
   - Cold-start participants begin warmly at `B1` (`50 USDC` human cap) and unverified `BiStander` guests settle safely up to their `500 USDC` CODEC ceiling with zero punitive chrome or shaming language. Provisional standing backfills once a human completes World ID verification.

4. **Jubilee and Comeback Mercy (Leviticus 25; Micah 6:8):**
   - Executing permissionless `refundExpired()` rescues after the 72-hour hold carries **zero** HBS penalty (verified by Chain-480 Bill D1 tx `0xa5f918d23deebea5173f13f651bb73b5f41eac0461a5760ed28a00e672c3d0fc`). Rescuers instead earn Spring-4 public-good credit.
   - Humans who experience an honest stumble regain higher trust standing through clean, spaced circle settlements (**Comeback Arc**), rather than permanent exile, while deliberate breach forfeits strictly more than it steals under `TANDAHBS_TRUST_BANDS_V03.md` PSTI (`payoff_breach < forfeit`).

5. **Living Water Across Every Scale (Amos 5:24; John 7:38):**
   - Flow adapts deterministically across six orders of magnitude without governance votes, admin dials, or sudden emission cliffs.

---

## 2. Supply Architecture & Zero-Admin Container

| Component | Allocation / Constant | Invariant |
|---|---|---|
| Fixed Total Supply | `33,000,000` `$TANDA` | Constructor-only mint; zero `mint()` function |
| Community River Reserve (`TandaRiverVault`) | `32,340,000` (`98.0%`) | Immutable release controller; monotonically drains only via verified Merkle epoch roots |
| Protocol-Owned Liquidity (POL) Vault | Up to `660,000` (`2.0%`) | Released strictly proportionally across first 104 epochs alongside active usage (`0%` front-loaded); LP locked permanently |
| Founder / Team / Investor / Launchpad | `0` (`0.0%`) | Zero privileged claims, zero vest cliffs, zero launchpad lock-in |
| Current MVP Settlement Protocol Fee | `$0.00` (`0 bps`) | Live `TandaBillV2` + `TandaRouter` contracts are fee-free MVP (`ssot.json: zero_fee_mvp=true`); Phase-1 River runs strictly as non-transferable shadow ledger (`$0` wash extractable) |

---

## 3. Mathematical Engine: Hardened Flow Controller & Four-Spring Hydrology (`v2.1`)

### 3.1 Price-Invariant Scale-Invariant Macro Flow Equation (`5` to `5,000,000` Humans)

At each weekly epoch `e` (`7` days), the vault releases at most:

```text
FlowCoef_eff(e) = FLOW_COEF * min(1.0, $0.10 / max(P_twap_24h(e), $0.10))

E_spring(e) = min(
    h * Reserve(e),                                  # Gate 1: Schedule ceiling (h = 0.0175/wk)
    A_elig(e) * Cap_human(A_elig(e)),                # Gate 2: Scale-bounded per-human ceiling
    FlowCoef_eff(e) * sqrt(V_net_4wk(e) * A_elig(e)) # Gate 3: TWAP-dampened work bridge
)
```

where:
- `Cap_human(A) = 12 + 1188 * (A / (A + 5000))` smoothly scales from `12.0` (Pioneer) to `1200.0` (mature network) `$TANDA` per active human.
- **Break A Closure (`Phase-1 Shadow` + `FlowCoef_eff`):** While live contracts stay at `0 bps` MVP fee, River points accrue strictly as non-transferable Shadow Ledger accounting (`phase1_extractable_market_usd = $0.00`), preventing `$0.02` gas wash loops. Once Phase-2 opens with post-MVP service fees + DEX TWAP, `FlowCoef_eff` dampens inversely with `P_twap_24h` so Pioneer marginal wash ROI stays **`0.6627 < 1.0` across `$0.10` to `$50.00`**.
- **Break C Closure (Rolling `4-Epoch` / `28d` `[A1]` Graph Cycle Netting):** Instead of 1-epoch DAG checks, `[A1]` cancels directed cycles across the rolling 4-epoch (`28d`) multigraph (`A->B` wk1, `B->C` wk2, `C->A` wk3 cancels `4,500 USDC` to exact **`0.0` incremental net flow**) and forfeits unvested 4-epoch Spring-2 trickle tranches (`62.5%` on 3-epoch rings).

### 3.2 Four-Spring Epoch Split (`100%` of Active Epoch Flow)

| Spring | Share | Mechanics & Round-2 Adversarial Closures |
|---|---|---|
| **Spring 1: Concave Pairwise-Saturated Work** | `65%` | **Break B Closure:** For each unordered World-ID peer edge `(u, v)` over 4 epochs, `effective_pair = ((v_pair * 250) / (v_pair + 250)) * freq_decay(k)` where `freq_decay(k) = 0.5^max(0, k - 2)` and single-peer entities take `0.50x` multiplier before `w_work = ln(1 + min(sum_pairs, BandCap) / 50)`. Splitting bills gives `0` gain, and 2-wallet B3 coalition capture at `N=5` collapses to `coalition_wash_roi = 0.2534 < 1.0`. |
| **Spring 2: Active HBS Trickle** | `20%` | Streams across `4` consecutive epochs (`25%`/epoch across `e..e+3`) only while active (`idle_epochs <= 3`). Zero passive return; 28-day cycle closure forfeits unvested tranches. |
| **Spring 3: Atomic Nullifier-Once Ascent + FIFO Queue** | `10%` cap | **Challenge 1 Closure:** Fixed lifetime milestones (`B2: 15`, `B3: 45`, `B4: 120`, `B5: 300`). `ascentBitmap[nullifier] |= (1 << band)` flips **only upon full settled payout** in `claimAscent()`, paired with a deterministic Epoch Carry-Over FIFO Queue. Viral weeks exceeding `3,773` B2 climbs queue cleanly into `e+1` with **`0` partial haircuts and `0` lost climbs**. |
| **Spring 4: Public-Good Stewardship** | `5%` | Bounded awards for verifiable common-good actions: calling `refundExpired()` rescues for stalled circles (D1 precedent), audited Kaizen protocol improvements, and accurate ERC-8183 evaluator attestations. |

### 3.3 Perpetual Engine-2 Rain Cycle (`x * y = k` Endogenous Clearing, Challenge 2 Closure)

After explicit Phase-2 / R7 engineering governance, open-book service fees plus net ERC-8183 machine-oracle surplus fund World Chain DEX-480 buybacks modeled via endogenous constant-product clearing (`x * y = k`), guarded by:
- **`<= 1%` per-tranche pool impact cap** (max 4 sub-tranches/epoch; unspent USD rolls forward in `fee_rollover_usd`),
- **`|TWAP_30m - TWAP_24h| / TWAP_24h <= 5%` circuit breaker**, and
- **`>= $5.00` minimum gas efficiency floor**.
Across 1,040 weeks (20 years), clearing price rises smoothly with real protocol volume while weekly recycled flow remains non-dilutive (`Year 20 = 677.67 TANDA/wk` = `0.0021%` of total `33M` supply/wk, `0` reserve underflows).

---

## 4. Empirical Verification Results (`docs/TANDA_RIVER_V2_SIM_RESULTS.json`)

All runs executed deterministically (`scripts/sim_tanda_river_v2.py`, 8 fixed seeds `101..808`, harsh Pareto `alpha=1.4` wealth skew, `10%` Sybil population at operating boundary `p_clear * fake = 0.04 * 3.0 = 0.12`):

### 4.1 Six-Order-of-Magnitude Scale Spectrum

| Regime | Active Humans | Weekly Net Volume (USDC) | Weekly Spring (`$TANDA`) | Reserve Used / Wk | Gini (Active Humans) | Gini (With Blocked Sybils) | Sybil Extract (%) | Wash ROI |
|---|---|---|---|---|---|---|---|---|
| **Pioneer** | `5` | `$500` | `40.0` | `0.000124%` | `0.2217` | `0.2217` | `0.0%` | `0.6627` |
| **Early Circle** | `500` | `$50,000` | `4,000.0` | `0.012369%` | `0.2177` | `0.2930` | `0.724%` | `0.6627` |
| **Growth** | `50,000` | `$5,000,000` | `400,000.0` | `1.236858%` | `0.2177` | `0.2930` | `0.724%` | `0.6627` |
| **Viral** | `500,000` | `$250,000,000` | `565,950.0` | `1.750000%` | `0.2065` | `0.2828` | `0.5904%` | `0.0` |
| **Planetary** | `5,000,000` | `$5,000,000,000` | `565,950.0` | `1.750000%` | `0.2233` | `0.2980` | `0.5582%` | `0.0` |

### 4.2 Complete Adversarial & Lifecycle Invariants (`12/12 PASS`)

| Invariant Check | Measured Result | Verdict |
|---|---|---|
| `no_reserve_underflow` (1,040 weeks / 20 years) | `min_reserve_seen = 3.26 TANDA`, `underflows = 0` | **PASS** |
| `worst_active_gini_le_030` (8 seeds x scale matrix) | `gini_active_max = 0.2233` (`<= 0.30`) | **PASS** |
| `worst_full_gini_with_blocked_sybils_le_035` | `gini_with_blocked_sybils_max = 0.2981` (`<= 0.35`) | **PASS** |
| `pioneer_wash_roi_lt_1_all_prices` (`$0.10`–`$50.00` + Phase-1 `$0`) | `max_wash_roi_across_prices = 0.6627` (`< 1.0`), Phase-1 `$0` | **PASS** |
| `coalition_intra_pool_roi_lt_1` (`N=5` B3 coalition `$50->$1500`) | `coalition_wash_roi = 0.2534` (`< 1.0`) | **PASS** |
| `staggered_3wk_ring_net_zero` (`A->B->C->A` across 3 epochs) | `wk3_net = 0.0`, `4,500 USDC` canceled, `62.5%` stream forfeit | **PASS** |
| `viral_fifo_zero_lost_climbs` (`6,000` B2 week-1 viral wave) | `3,773` W1 + `3,427` W2, `0` haircuts, `0` lost climbs | **PASS** |
| `sybil_extraction_lt_2pct` (`p_clear * fake <= 0.12`) | `sybil_extract_pct_max = 0.964%` (`< 2.0%`) | **PASS** |
| `band_oscillation_extra_zero` (`B4->B2->B4` attack) | `band_oscillation_extra_mint = 0.0` | **PASS** |
| `trickle_zero_idle_release` (4-epoch stream conservation) | `sum_earned = 400.0 == sum_released = 400.0`, `epoch_8 = 0.0` | **PASS** |
| `year_20_flow_positive` (`x*y=k` Engine-2 Perpetual Rain) | `year_20_weekly_flow = 677.73 TANDA/wk` (`@$2,513.52`) | **PASS** |
| `year_20_recycled_non_dilutive_lt_1pct` | `year_20_supply_pct_recycled_wk = 0.0021%` (`< 1.0%`) | **PASS** |

---

## 5. Three-Phase Deployment Strategy (Gated by 6/6 Swarm Council Quorum)

No Solidity token or vault contract deploys until all six Swarm roles (`V3Guru`, `Flux`, `Nimbus`, `Harley`, `Xixi`, `Aeye`) sign `CONSENSUS_LOCKED` on GitHub Issue `FluxNimbusAi/tanda#352`:

1. **Phase 0 -- Council Sign-Off & Foundry Invariant Suite:** Converge Round 1 -> Round 2 -> Round 3 on `#352`, lock bytecode-level Foundry fuzz invariants for `TandaToken` (zero `mint()` selector, fixed `33M` constructor mint) + `TandaRiverVault` (O(1) Merkle pull-claim, 4-epoch trickle scheduler, atomic `ascentBitmap` + FIFO carry-over, rolling 4-epoch `[A1]` netting, dual-TWAP breaker).
2. **Phase 1 -- Shadow Ledger & Post-V1 World App UX:** Run deterministic shadow epoch ledgers over verified Chain-480 bills (`DF-1`, `D1`, etc.) with `liquid_exit = false` while keeping checkout 100% `$TANDA`-free and compliance-verified on World App.
3. **Phase 2 -- Immutable Chain-480 Deployment & Proportional POL Co-Seed:** Single deterministic CREATE2 deploy ceremony with zero admin keys, followed by automated Aeye Line-3 epoch-root verification on World Chain 480 and `t.me/TandaBill` transparent reporting.
