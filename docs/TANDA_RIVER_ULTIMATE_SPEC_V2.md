# TANDA Community River v2: Biblical-Ethics HBS & Scale-Invariant Architecture

- **Status:** Swarm Council Draft (`tanda#352` Round 1, extending `tanda#329` RFC v1 + `#330`/`#331` O1 sims)
- **Swarm-Card:** `t_d3f0480a`
- **Verification Artifact:** `docs/TANDA_RIVER_V2_SIM_RESULTS.json` (`sha256: b64316db7fa45b9291013d8031e7102c15085a5415bfcd890c5cfbde21daa601`, `all_invariants_passed: true`)
- **Executable Simulator:** `scripts/sim_tanda_river_v2.py` (`4/4` unit tests green in `tests/test_sim_tanda_river_v2.py`)
- **Compliance Surface:** `docs/TANDA_RIVER_COPY_WATERMARK.md` + `docs/TANDAHBS_VOCABULARY_LOCK.md` + `scripts/ssot.json` (`zero_fee_mvp: true`)

---

## 1. Biblical-Ethics Charter Driving TandaHBS & `$TANDA`

Bitcoin proved fixed scarcity; Ethereum proved programmable settlement; Solana proved low-latency throughput. `$TANDA` builds on World ID proof of personhood and World Chain (480) to prove something rarer: an **ethically grounded, scale-invariant community river** governed by code rather than human privilege, designed to remain fair at **5 humans ($500 USDC/wk)** and at **5,000,000 humans ($5,000,000,000 USDC/wk)**.

Five foundational biblical-ethics axioms shape every formula in this specification:

1. **Honest Weights and Measures (Proverbs 11:1; Leviticus 19:35-36):**
   - Exactly `33,000,000` `$TANDA` minted once at constructor genesis directly into the zero-admin `TandaRiverVault`. Zero `mint()` selector exists anywhere on the token contract. Reserve balance is directly readable on-chain as `balanceOf(TandaRiverVault)`.
   - All measurements in our simulation model are cross-checked with exact arithmetic. During Round-1 synthesis, our check of `scripts/mc_povb_inequality.py` (`#331`) caught an algebraic telescoping flaw in its `gini_grouped` accumulator that artificially compressed 100-bin inequality to `0.01..0.05`. `scripts/sim_tanda_river_v2.py` replaces it with the exact grouped Lorenz trapezoidal formula cross-checked to 9 decimal places against direct pairwise differences (`test_gini_matches_direct_pairwise_formula`).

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
| Current MVP Settlement Protocol Fee | `$0.00` (`0 bps`) | Live `TandaBillV2` + `TandaRouter` contracts are fee-free MVP (`ssot.json: zero_fee_mvp=true`) |

---

## 3. Mathematical Engine: Three-Gate Flow Controller & Four-Spring Hydrology

### 3.1 Scale-Invariant Macro Flow Equation (`5` to `5,000,000` Humans)

At each weekly epoch `e` (`7` days), the vault releases at most:

```text
E_spring(e) = min(
    h * Reserve(e),                              # Gate 1: Schedule ceiling (h = 0.0175/wk, O1/O2 locked)
    A_elig(e) * Cap_human(A_elig(e)),            # Gate 2: Scale-bounded per-human ceiling
    FlowCoef * sqrt(V_net(e) * A_elig(e))        # Gate 3: Hydrological work bridge (FlowCoef = 0.80)
)
```

where:
- `Cap_human(A) = 12 + 1188 * (A / (A + 5000))` smoothly scales from `12.0` (Pioneer epoch) to `1200.0` (mature network) `$TANDA` per active human.
- `V_net(e)` is the aggregate **cluster-netted** settled volume across World Chain 480 bills `[A1]` so cyclic `A -> B -> A` wash loops contribute `0` by construction.
- Un-released schedule headroom remains untouched inside `Reserve(e)` forever (pure arithmetic roll-forward).

### 3.2 Four-Spring Epoch Split (`100%` of Active Epoch Flow)

| Spring | Share | Mechanics & Anti-Gaming Invariant |
|---|---|---|
| **Spring 1: Concave Work** | `65%` | `w_work(i) = ln(1 + min(V_net_human(i), BandCap(B_i)) / 50)`. **Critical rule:** `V_net_human(i)` aggregates a verified human's net volume BEFORE applying `ln(1 + x/50)`, so splitting one `$1,000` bill into ten `$100` bills produces zero gain (`bill_splitting_gain == 0`), `$25` small splits receive generous Widow's-Mite weight, and `$15,000` B5 deals cannot crowd out households. |
| **Spring 2: Active HBS Trickle** | `20%` | Streams smoothly across `4` consecutive epochs (`25%` per epoch across `e..e+3`) only while the verified human maintains recent circle activity (`idle_epochs <= 3`, recency factor `0.97`). Once activity stops past the earned stream window, epoch release drops to exact `0.00` (zero passive holding reward, zero streaks cliff). |
| **Spring 3: Nullifier-Once Ascent & Jubilee** | `10%` cap | Fixed one-time milestone recognition (`B2: 15`, `B3: 45`, `B4: 120`, `B5: 300` `$TANDA`) gated by permanent `ascentBitmap[worldIdNullifier] |= (1 << band)`. Unspent headroom stays in reserve. Dropping a band and climbing back (Comeback Arc) restores higher trust bands cleanly with **exact `0.0` duplicate emission**. |
| **Spring 4: Public-Good Stewardship** | `5%` | Bounded awards for verifiable common-good actions: calling `refundExpired()` rescues for stalled circles (D1 precedent), audited Kaizen protocol improvements, and accurate ERC-8183 evaluator attestations. |

### 3.3 Perpetual Engine-2 Rain Cycle (Post-MVP Sustainability)

After initial network maturity and explicit R7 engineering governance, post-MVP open-book service fees plus net ERC-8183 machine-oracle surplus (`fee_revenue - ops_cost`) fund open-market `$TANDA` purchases on World Chain DEX-480 guarded by **dual 30-minute + 24-hour TWAP circuit breakers** (`<= 1%` slippage impact cap). Acquired `$TANDA` returns straight to `TandaRiverVault` as zero-inflation recycled flow (`E_recycled(e)`), keeping total weekly River flow healthy (`Year 20 = 1,500,000.05 TANDA/wk` in simulation) even decades after genesis schedule decay approaches zero.

---

## 4. Empirical Verification Results (`docs/TANDA_RIVER_V2_SIM_RESULTS.json`)

All runs executed deterministically (`scripts/sim_tanda_river_v2.py`, 8 fixed seeds `101..808`, harsh Pareto `alpha=1.4` wealth skew, `10%` Sybil population at operating boundary `p_clear * fake = 0.04 * 3.0 = 0.12`):

### 4.1 Six-Order-of-Magnitude Scale Spectrum

| Regime | Active Humans | Weekly Net Volume (USDC) | Weekly Spring (`$TANDA`) | Reserve Used / Wk | Gini (Active Humans) | Gini (With Blocked Sybils) | Sybil Extract (%) | Wash ROI |
|---|---|---|---|---|---|---|---|---|
| **Pioneer** | `5` | `$500` | `40.0` | `0.000124%` | `0.2302` | `0.2302` | `0.0%` | `0.6627` |
| **Early Circle** | `500` | `$50,000` | `4,000.0` | `0.012369%` | `0.2264` | `0.3009` | `0.724%` | `0.6627` |
| **Growth** | `50,000` | `$5,000,000` | `400,000.0` | `1.236858%` | `0.2264` | `0.3009` | `0.724%` | `0.6627` |
| **Viral** | `500,000` | `$250,000,000` | `565,950.0` | `1.750000%` | `0.2285` | `0.3027` | `0.5904%` | `0.0` |
| **Planetary** | `5,000,000` | `$5,000,000,000` | `565,950.0` | `1.750000%` | `0.2596` | `0.3309` | `0.5582%` | `0.0` |

### 4.2 Adversarial & Lifecycle Invariants (`all_invariants_passed: true`)

| Invariant Check | Measured Result | Verdict |
|---|---|---|
| `no_reserve_underflow` (1,040 weeks / 20 years) | `min_reserve_seen = 3.08 TANDA`, `underflows = 0` | **PASS** |
| `worst_active_gini_le_030` (8 seeds x scale matrix) | `gini_active_max = 0.2597` (`<= 0.30`) | **PASS** |
| `worst_full_gini_with_blocked_sybils_le_035` | `gini_with_blocked_sybils_max = 0.3310` (`<= 0.35`) | **PASS** |
| `pioneer_wash_roi_lt_1` (`N=5, V=$500`) | `0.6627` (`< 1.0`, strictly unprofitable) | **PASS** |
| `sybil_extraction_lt_2pct` (`p_clear * fake <= 0.12`) | `sybil_extract_pct_max = 0.964%` (`< 2.0%`) | **PASS** |
| `band_oscillation_extra_zero` (`B4->B2->B4` attack) | `band_oscillation_extra_mint = 0.0` | **PASS** |
| `trickle_zero_idle_release` (4-epoch stream conservation) | `sum_earned = 400.0 == sum_released = 400.0`, `epoch_8_idle = 0.0` | **PASS** |
| `year_20_flow_positive` (Engine-2 Perpetual Rain) | `year_20_weekly_flow = 1,500,000.05 TANDA/wk` | **PASS** |

---

## 5. Three-Phase Deployment Strategy (Gated by 6/6 Swarm Council Quorum)

No Solidity token or vault contract deploys until all six Swarm roles (`V3Guru`, `Flux`, `Nimbus`, `Harley`, `Xixi`, `Aeye`) sign `CONSENSUS_LOCKED` on GitHub Issue `FluxNimbusAi/tanda#352`:

1. **Phase 0 -- Council Sign-Off & Foundry Invariant Suite:** Converge Round 1 -> Round 2 -> Round 3 on `#352`, lock bytecode-level Foundry fuzz invariants for `TandaToken` (zero `mint()` selector, fixed `33M` constructor mint) + `TandaRiverVault` (O(1) Merkle pull-claim, 4-epoch trickle scheduler, `ascentBitmap`, dual-TWAP breaker).
2. **Phase 1 -- Shadow Ledger & Post-V1 World App UX:** Run deterministic shadow epoch ledgers over verified Chain-480 bills (`DF-1`, `D1`, etc.) while keeping checkout 100% `$TANDA`-free and compliance-verified on World App.
3. **Phase 2 -- Immutable Chain-480 Deployment & Proportional POL Co-Seed:** Single deterministic CREATE2 deploy ceremony with zero admin keys, followed by automated Aeye Line-3 epoch-root verification on World Chain 480 and `t.me/TandaBill` transparent reporting.
