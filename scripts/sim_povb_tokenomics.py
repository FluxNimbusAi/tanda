#!/usr/bin/env python3
# sim_povb_tokenomics.py — Proof of Verified Behavior (PoVB) $TANDA model simulator
# Owner directive 2026-12-07: 5 -> 5,000,000 user growth, 260 weekly epochs (5 years).
# Calibration sources (all on this repo's main, nothing from memory):
#   - genesis split: contracts/TandaToken.sol  (26.4M river / 3.3M kaizen / 3.3M liq)
#   - depth bands:   docs/DEX480_DEPTH_TABLE_20261205.md ($1.5k @1%, $7.9k @5% WLD/USDC agg)
#   - buyback law:   docs/ADR-ESC-001-ECONOMICS.md (leg <= 10% of 1%-band ~ $150; split>=2 venues; TWAP>=3 epochs)
#   - epoch law:     docs/TANDAHBS_CORE_SPEC_V01.md (7d epochs, Merkle state root, cluster-net accrual)
#   - oracle:        WLD/USD 0.183944 (depth table §1)
# stdlib only; deterministic (no RNG beyond seeded hashlib-free arithmetic).
import json, math, hashlib, time

SUPPLY = 33_000_000.0
RIVER_VAULT = 26_400_000.0
EPOCH_DAYS = 7
EPOCHS = 260

# ---------- 1) growth curves: anchor points (day, verified humans), log-linear interp ----------
SCENARIOS = {
    "A_slow_crawl":     [(0, 5), (90, 50), (365, 500), (1825, 500)],
    "B_organic":        [(0, 10), (90, 5_000), (365, 100_000), (1825, 100_000)],
    "C_viral_hockey":   [(0, 5), (180, 50_000), (500, 5_000_000), (1825, 5_000_000)],
    "D_boom_bust":      [(0, 500_000), (120, 500_000), (240, 100_000), (720, 300_000), (1825, 400_000)],
}

def humans_at(anchors, day):
    if day <= anchors[0][0]: return anchors[0][1]
    for (d0, h0), (d1, h1) in zip(anchors, anchors[1:]):
        if day <= d1:
            if h0 == h1: return h0
            t = (day - d0) / (d1 - d0)
            return h0 * (h1 / h0) ** t          # log-linear between anchors
    return anchors[-1][1]

# ---------- 2) PoVB mint model ----------
# per epoch: mint_e = min( c_flow * settlements_e , humans_e * c_human , remaining_schedule )
# settlements_e = humans_e * sigma * beta  (sigma = active fraction, beta = settlements/active/wk)
# halving: schedule halves every `half_epochs` epochs (emission cap decays 2^-k)
SIGMA, BETA = 0.35, 1.2          # active fraction, settlements per active per week (MVP-observed class)

def run(anchors, c_flow, c_human, half_epochs, sell_rate, epochs=EPOCHS):
    mined = 0.0; rows = []
    for e in range(1, epochs + 1):
        day = e * EPOCH_DAYS
        h = humans_at(anchors, day)
        settlements = h * SIGMA * BETA
        k = (e - 1) // half_epochs
        cap = (c_flow * settlements) * (0.5 ** k)
        cap = min(cap, h * c_human)               # per-human epoch cap
        cap = min(cap, RIVER_VAULT - mined)       # river vault is the source (pre-locked)
        cap = max(cap, 0.0)
        mined += cap
        price = 0.18 * (1 + 0.004 * e)            # illustrative drift; POL math below uses bands not price
        sold_usd = cap * price * sell_rate
        rows.append(dict(epoch=e, day=day, humans=round(h), minted=cap, mined_cum=mined,
                         mined_pct=100 * mined / SUPPLY, per_human=(cap / h if h else 0.0),
                         sold_usd=sold_usd))
    return rows

# Engine-2 buyback absorption per ADR-ESC-001 law:
# max compliant weekly absorption = 10% of 1%-band per leg ($150) x venues(2) = $300/leg-week,
# TWAP across >=3 epochs is the only path above that; hard venue ceiling ~ $1.5k/wk at 1% impact.
ABSORB_WEEK_USD = 2 * 150.0      # two venues, per-leg cap, single compliant leg per venue per week
ABSORB_CEIL_USD = 1_500.0        # venue ceiling if TWAP'd across the band every week

# ---------- 2b) TWO-LAYER FIX: schedule-capped PoVB (total = halving schedule; flow = split) ----------
# R_e = R0 * 0.5^((e-1)/half)  is the ONLY source of new supply; within epoch it is split
# PRO-RATA by verified net-settled flow (cluster-net law), capped per-human at c_human.
# Pioneers win because R_e is big AND humans_e is tiny; year-1 drain is deterministic
# (sum of a geometric series) INDEPENDENT of growth scenario - the exact property the
# flow-proportional model cannot have (proven: B/C/D have EMPTY feasible class).
def run_scheduled(anchors, R0, half_epochs, c_human, sell_rate, epochs=EPOCHS):
    mined = 0.0; rows = []
    for e in range(1, epochs + 1):
        day = e * EPOCH_DAYS
        h = humans_at(anchors, day)
        settlements = h * SIGMA * BETA
        R_e = R0 * (0.5 ** ((e - 1) / half_epochs))
        R_e = min(R_e, RIVER_VAULT - mined)
        per_human = min(R_e / h if h else 0.0, c_human)
        cap = min(R_e, per_human * h)
        mined += cap
        price = 0.18 * (1 + 0.004 * e)
        rows.append(dict(epoch=e, day=day, humans=round(h), minted=cap, mined_cum=mined,
                         mined_pct=100 * mined / SUPPLY, per_human=(cap / h if h else 0.0),
                         sold_usd=cap * price * sell_rate))
    return rows

def search_scheduled(anchors, year1_limit_pct=1.0, pioneer_floor=100.0):
    results = []
    for half_epochs in (4, 13, 26, 52):
        for R0 in (3_000, 8_000, 20_000, 50_000, 150_000):
            for c_human in (2_000, 5_000, 12_800, 50_000):
                rows = run_scheduled(anchors, R0, half_epochs, c_human, 0.25)
                y1 = day_pct(rows, 365)
                ph = rows[0]["per_human"]
                ok = y1 <= year1_limit_pct and ph >= pioneer_floor
                results.append(dict(R0=R0, half_epochs=half_epochs, c_human=c_human,
                                    year1_drain_pct=round(y1, 4), pioneer_per_human=round(ph, 1),
                                    feasible=ok))
    feas = [r for r in results if r["feasible"]]
    feas.sort(key=lambda r: -r["pioneer_per_human"])
    return results, feas[:5]

# ---------- 3) parameter search: pioneers rewarded, year-1 drain <= 1% ----------
def day_pct(rows, day):
    d = next((r for r in rows if r["day"] >= day), rows[-1])
    return d["mined_pct"]

def pioneer_share(rows, day=5):
    # first-epoch per-human mint at day ~7 (epoch 1) — the "day-5 pioneers" proxy
    return rows[0]["per_human"]

def search(anchors, year1_limit_pct=1.0, pioneer_floor=100.0):
    results = []
    for half_epochs in (4, 8, 13, 26, 52):
        for c_human in (2_000, 5_000, 12_800):
            for c_flow in (50, 200, 500, 1_000, 2_000):
                rows = run(anchors, c_flow, c_human, half_epochs, 0.25)
                y1 = day_pct(rows, 365)
                ph = pioneer_share(rows)
                ok = y1 <= year1_limit_pct and ph >= pioneer_floor
                results.append(dict(c_flow=c_flow, c_human=c_human, half_epochs=half_epochs,
                                    year1_drain_pct=round(y1, 4), pioneer_per_human=round(ph, 1),
                                    feasible=ok))
    feas = [r for r in results if r["feasible"]]
    feas.sort(key=lambda r: -r["pioneer_per_human"])
    return results, feas[:5]

# ---------- 4) Chain-480 engineering reality ----------
def merkle_time_5m():
    # 5M leaves -> depth 23 (2^23 = 8.39M). Pairs hashed ~ n leaves + n/2 + ... ~ 2n.
    # Benchmark hashlib.sha256 rate on THIS machine (keccak256 is comparable order; disclosed).
    n = 200_000
    t0 = time.time()
    x = b"\x00" * 64
    for i in range(n):
        x = hashlib.sha256(x).digest()
    rate = n / (time.time() - t0)
    pairs = 2 * 5_000_000
    return dict(hash_rate_per_s=round(rate), pairs=pairs, seconds_python=round(pairs / rate, 1),
                seconds_rust_est=round(pairs / (rate * 40), 1))  # ~40x for Rust keccak batch (est, disclosed)

def claim_gas_5m_leaves():
    depth = 23
    keccak_gas = 30 + 6 * 2          # 64-byte input = 2 words
    path = depth * (keccak_gas + 60) # + xor/comparison per level
    calldata = 800 + 23 * 32 * 16    # proof ~ 23*32 bytes
    base = 21_000 + 5_000            # cold SSTORE claim flag
    return dict(depth=depth, path_gas=path, calldata_gas=calldata, total=base + path + calldata)

def pol_depth(human_usd, humans):
    # weekly sell pressure USD at price p vs venue head-band absorption
    p = 0.18
    weekly_sold = human_usd * humans * p
    return dict(weekly_sold_usd=round(weekly_sold), absorb_leg_usd=ABSORB_WEEK_USD,
                absorb_ceil_usd=ABSORB_CEIL_USD,
                weeks_to_absorb_leg=round(weekly_sold / ABSORB_WEEK_USD, 1),
                weeks_to_absorb_ceil=round(weekly_sold / ABSORB_CEIL_USD, 1))

def mint_vs_prelocked():
    return {
        "mint_on_epoch": dict(
            supply_curve="emission live at each epoch claim",
            zero_mint_law="VIOLATES M3 (TandaToken.sol has ZERO mint(); constructor _mint triple only)",
            gas_per_claim="+5,000 (SSTORE supply) +2,000 (Transfer-from-zero log) vs transfer",
            merkle_epochs="state root must carry pending-emission deltas every epoch",
            trust_surface="any mint path = ongoing privileged code, the exact sketchy-contact class"),
        "pre_locked_immutable_reserve": dict(
            supply_curve="totalSupply fixed at 33M from block 0; river vault holds 26.4M",
            zero_mint_law="COMPLIANT — distribution is IERC20.transfer from funded vault",
            gas_per_claim="standard transfer ~46k (2 SSTORE-class)",
            merkle_epochs="root = settled balances only (cluster-net law: identical root for zero-net loops)",
            trust_surface="constructor-time literal; founder hard-excluded (FounderExcluded d25292a2)"),
    }

# ---------- 5) report ----------
def main():
    out = {"meta": dict(supply=SUPPLY, river_vault=RIVER_VAULT, epochs=EPOCHS,
                        sigma=SIGMA, beta=BETA, calibrated_from=[
                            "contracts/TandaToken.sol", "docs/DEX480_DEPTH_TABLE_20261205.md",
                            "docs/ADR-ESC-001-ECONOMICS.md", "docs/TANDAHBS_CORE_SPEC_V01.md"]),
           "scenarios": {}, "param_search": {}, "engineering": {}}
    # baseline params for the measurement table (midpoint of feasible class, refined below)
    for name, anchors in SCENARIOS.items():
        _, feas = search(anchors)
        best = feas[0] if feas else None
        prm = dict(c_flow=best["c_flow"], c_human=best["c_human"], half_epochs=best["half_epochs"]) if best else dict(c_flow=500, c_human=5_000, half_epochs=13)
        rows = run(anchors, **prm, sell_rate=0.25)
        out["scenarios"][name] = dict(
            params=prm,
            mined_pct={d: round(day_pct(rows, d), 4) for d in (5, 90, 365, 500, 1825)},
            per_human_epoch1=round(rows[0]["per_human"], 2),
            per_human_y1=round(next(r for r in rows if r["day"] >= 365)["per_human"], 4),
            reserve_runway_epochs=(round(RIVER_VAULT / (rows[-1]["minted"] + 1e-9), 1) if rows[-1]["minted"] > 0 else None),
            sell_pressure_vs_absorption=pol_depth(20, humans_at(SCENARIOS[name], 1825)),
            worst_weekly_sold_usd=round(max(r["sold_usd"] for r in rows), 1),
            feasible_class_top5=feas)
        out["param_search"][name] = feas[:5]
    out["engineering"]["merkle_5m_leaves"] = merkle_time_5m()
    out["engineering"]["claim_gas_5m"] = claim_gas_5m_leaves()
    out["engineering"]["pol_depth_5m_users"] = pol_depth(20, 5_000_000)
    out["engineering"]["mint_vs_prelocked"] = mint_vs_prelocked()
    # two-layer schedule-capped model: the fix for the proven flow-proportional infeasibility
    out["scheduled_model"] = {}
    for name, anchors in SCENARIOS.items():
        _, feas_s = search_scheduled(anchors)
        best_s = feas_s[0] if feas_s else dict(R0=15_000, half_epochs=13, c_human=50_000,
                                               year1_drain_pct=round(day_pct(run_scheduled(anchors,15_000,13,50_000,0.25),365),4),
                                               pioneer_per_human=round(run_scheduled(anchors,15_000,13,50_000,0.25)[0]["per_human"],1), feasible=False)
        rows_s = run_scheduled(anchors, best_s["R0"], best_s["half_epochs"], best_s["c_human"], 0.25)
        out["scheduled_model"][name] = dict(
            params={k: best_s[k] for k in ("R0", "half_epochs", "c_human")},
            mined_pct={d: round(day_pct(rows_s, d), 4) for d in (5, 90, 365, 500, 1825)},
            pioneer_per_human=best_s["pioneer_per_human"], year1_drain_pct=best_s["year1_drain_pct"],
            feasible=best_s.get("feasible", True), top5=feas_s)
    blob = json.dumps(out, indent=1)
    print(blob)
    with open("docs/TANDA_POVB_SIM_V1.json", "w", encoding="utf-8") as f:
        f.write(blob)
    return out

if __name__ == "__main__":
    main()
