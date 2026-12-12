#!/usr/bin/env python3
# mc_povb_inequality.py V2 — RFC-TANDA-POVB-V1 gate O1 (Nimbus lane)
# Monte Carlo: 5 -> 5,000,000 users (viral stress curve), sybils at 10% of orbs,
# +-80% weekly volume shocks, AND the RFC's eligibility gate: "band gates eligibility
# never size" (A1-A5) modeled as sybil band-clear rate p_clear (searched).
# Targets (Flux §5): Gini <= 0.35 all snapshots; sybil extraction < 2% of minted;
# river exhaustion >= year 7. stdlib-only, deterministic seeds.
# Analytic theorems this build verifies empirically (see docs/MC_POVB_O1_REPORT_V1.md):
#   T1: extraction under raw pro-rata is INDEPENDENT of (R0, half, cap_ph, flow_unit) -
#       at 10% sybil share the floor is 10% even with honest-behaving sybils (fake=1).
#   T2: <2% extraction requires band-gate sybil clear-rate p < 0.1837.
import json, random

SUPPLY = 33_000_000.0; RIVER = 26_400_000.0; EPOCHS = 260; SIGMA, BETA = 0.35, 1.2
SYBIL_SHARE = 0.10; SHOCK = 0.80; N_BINS = 100; ALPHA = 1.6
ANCHORS = [(0, 5), (180, 50_000), (500, 5_000_000), (1825, 5_000_000)]

def humans_at(day):
    if day <= ANCHORS[0][0]: return ANCHORS[0][1]
    for (d0, h0), (d1, h1) in zip(ANCHORS, ANCHORS[1:]):
        if day <= d1:
            if h0 == h1: return h0
            return h0 * (h1 / h0) ** ((day - d0) / (d1 - d0))
    return ANCHORS[-1][1]

def honest_bins(h_honest):
    def q(p): return (1 - min(p, 0.999999)) ** (-1.0 / ALPHA)
    bins = []; tot = 0.0
    for i in range(N_BINS):
        lo, hi = i / N_BINS, (i + 1) / N_BINS
        bins.append([h_honest / N_BINS, (q(lo) + q(hi)) / 2.0])
        tot += h_honest / N_BINS * bins[-1][1]
    norm = tot / h_honest if h_honest else 1.0
    for b in bins: b[1] /= norm
    return bins

def gini_grouped(bins):
    n = sum(c for c, _ in bins); tot = sum(c * v for c, v in bins)
    if n <= 0 or tot <= 0: return 0.0
    cum_c = cum_x = area = 0.0
    for c, v in sorted(bins, key=lambda b: b[1]):
        x = c * v
        area += (cum_c / n) * x + (c / n) * cum_x
        cum_c += c; cum_x += x
    return max(0.0, min(1.0, 1.0 - area / tot))

def run_once(seed, R0, half, cap_ph, flow_unit, sybil_fake, p_clear):
    """E1 = min(R0*0.5^((e-1)/half), cap_ph*A(e), flow_unit*V(e)).
       Split: honest bins pro-rata by verified flow; sybil class participates at weight
       fake ONLY for the p_clear fraction that clears the HBS band gate (eligibility,
       not size); the (1-p_clear) remainder holds ~0 and is counted in the Gini base."""
    rng = random.Random(seed)
    minted = sybil_mint = 0.0
    cum_bins = [0.0] * N_BINS
    cum_syb_ok = 0.0; n_syb_ok = 0.0
    worst_g = 0.0; max_sp = 0.0; snapshots = []
    for e in range(1, EPOCHS + 1):
        h = humans_at(e * 7)
        h_syb = h * SYBIL_SHARE; h_hon = h - h_syb
        V = h * SIGMA * BETA * (1.0 + rng.uniform(-SHOCK, SHOCK))
        A = h * SIGMA
        E_e = max(0.0, min(R0 * (0.5 ** ((e - 1) / half)), cap_ph * A, flow_unit * V))
        E_e = min(E_e, RIVER - minted)
        minted += E_e
        bins = honest_bins(h_hon)
        w_hon = sum(c * v for c, v in bins)
        # band gate: sybil clear-rate with per-seed binomial noise
        p_hat = max(0.0, min(1.0, rng.gauss(p_clear, p_clear * 0.15 + 1e-6)))
        n_ok = h_syb * p_hat
        w_ok = n_ok * sybil_fake
        denom = w_hon + w_ok
        E_ok = E_e * w_ok / denom if denom > 0 else 0.0
        sybil_mint += E_ok
        for i, (c, v) in enumerate(bins):
            cum_bins[i] += E_e * (c * v / denom) if denom > 0 else 0.0
        cum_syb_ok += E_ok; n_syb_ok = n_ok
        if e % 13 == 0 or e == 1 or e == EPOCHS:
            hold = [(c, cum_bins[i] / c if c > 0 else 0.0) for i, (c, _) in enumerate(bins)]
            if n_syb_ok > 0: hold.append((n_syb_ok, cum_syb_ok / n_syb_ok))
            n_zero = h_syb - n_syb_ok
            if n_zero > 0: hold.append((n_zero, 0.0))
            g = gini_grouped(hold)
            worst_g = max(worst_g, g)
            sp = 100 * sybil_mint / minted if minted else 0.0
            max_sp = max(max_sp, sp)
            snapshots.append([e, round(g, 4), round(sp, 3), round(RIVER - minted, 0)])
    avg = minted / EPOCHS
    return dict(worst_gini=round(worst_g, 4), sybil_extract_pct_max=round(max_sp, 3),
                mined_pct=round(100 * minted / SUPPLY, 3),
                river_years=round(min(RIVER / (avg * 52), 999.0) if avg > 0 else 999.0, 1),
                snapshots=snapshots)

SEEDS = (11, 22, 33, 44, 55, 66, 77, 88)

# ---- O2 P0-1 recalibration: continuous weekly decay h (RFC form), tail law check ----
def tail_and_series(h, epochs=EPOCHS):
    """E_e = C*h*(1-h)^(e-1) normalized so lifetime sum = C. Tail un-emitted at epoch e:
       (1-h)^e. Harley P0-1: h=0.008 -> tail(260)=0.992^260 ~ 12.4% > 2% target.
       Minimum h for tail < 2% at yr5: 1 - 0.02^(1/260)."""
    tail = (1 - h) ** epochs
    emitted = 1 - tail
    return round(100 * tail, 3), round(100 * emitted, 3)

H_MIN = 1 - 0.02 ** (1.0 / EPOCHS)

def run_cont(seed, C, h, cap_ph, flow_unit, sybil_fake, p_clear):
    """Same E1 min() structure with continuous schedule leg C*h*(1-h)^(e-1)."""
    rng = random.Random(seed)
    minted = sybil_mint = 0.0
    cum_bins = [0.0] * N_BINS; cum_syb_ok = 0.0; n_syb_ok = 0.0
    worst_g = 0.0; max_sp = 0.0
    for e in range(1, EPOCHS + 1):
        hh = humans_at(e * 7)
        h_syb = hh * SYBIL_SHARE; h_hon = hh - h_syb
        V = hh * SIGMA * BETA * (1.0 + rng.uniform(-SHOCK, SHOCK))
        A = hh * SIGMA
        sched = C * h * ((1 - h) ** (e - 1))
        E_e = max(0.0, min(sched, cap_ph * A, flow_unit * V))
        E_e = min(E_e, RIVER - minted)
        minted += E_e
        bins = honest_bins(h_hon)
        w_hon = sum(c * v for c, v in bins)
        p_hat = max(0.0, min(1.0, rng.gauss(p_clear, p_clear * 0.15 + 1e-6)))
        n_ok = h_syb * p_hat
        w_ok = n_ok * sybil_fake
        denom = w_hon + w_ok
        E_ok = E_e * w_ok / denom if denom > 0 else 0.0
        sybil_mint += E_ok
        for i, (c, v) in enumerate(bins):
            cum_bins[i] += E_e * (c * v / denom) if denom > 0 else 0.0
        cum_syb_ok += E_ok; n_syb_ok = n_ok
        if e % 13 == 0 or e == 1 or e == EPOCHS:
            hold = [(c, cum_bins[i] / c if c > 0 else 0.0) for i, (c, _) in enumerate(bins)]
            if n_syb_ok > 0: hold.append((n_syb_ok, cum_syb_ok / n_syb_ok))
            n_zero = h_syb - n_syb_ok
            if n_zero > 0: hold.append((n_zero, 0.0))
            worst_g = max(worst_g, gini_grouped(hold))
            sp = 100 * sybil_mint / minted if minted else 0.0
            max_sp = max(max_sp, sp)
    return dict(worst_gini=round(worst_g, 4), sybil_extract_pct_max=round(max_sp, 3),
                mined_pct=round(100 * minted / SUPPLY, 4),
                tail_pct=round(100 * (1 - minted / C), 2) if C else None)

def recalibrate_h():
    C = 800_000.0  # lifetime PoVB cap class (RFC 2%-ish Y1 semantics, disclosed constant)
    rows = []
    for h in (0.008, 0.015, 0.02, 0.027, 0.053, 0.165):
        tail, emitted = tail_and_series(h)
        for p_clear, fake in ((0.05, 10), (0.018, 10), (0.10, 1), (0.20, 1), (0.05, 3)):
            rs = [run_cont(s, C, h, 500, 2, fake, p_clear) for s in SEEDS]
            rows.append(dict(h=h, tail_pct_5yr=tail, p_clear=p_clear, sybil_fake=fake,
                             worst_gini=max(r["worst_gini"] for r in rs),
                             sybil_extract_pct_max=max(r["sybil_extract_pct_max"] for r in rs),
                             mined_pct=rs[0]["mined_pct"],
                             tail_ok=tail < 2.0, sybil_ok=max(r["sybil_extract_pct_max"] for r in rs) < 2.0,
                             gini_ok=max(r["worst_gini"] for r in rs) <= 0.35))
    return rows

def calibrate():
    grid = []
    for half in (4, 8, 13, 26):
        for cap_ph in (100, 500, 2_000):
            for flow_unit in (2, 8):
                for p_clear in (0.0, 0.05, 0.10, 0.18, 0.30, 1.0):
                    for fake in (1, 3, 10):
                        R0 = 150_000  # schedule level does not affect the shares (T1); fixed
                        rs = [run_once(s, R0, half, cap_ph, flow_unit, fake, p_clear) for s in SEEDS]
                        wg = max(r["worst_gini"] for r in rs)
                        se = max(r["sybil_extract_pct_max"] for r in rs)
                        ry = min(r["river_years"] for r in rs)
                        ok = wg <= 0.35 and se < 2.0 and ry >= 7.0
                        grid.append(dict(half=half, cap_ph=cap_ph, flow_unit=flow_unit,
                                         p_clear=p_clear, sybil_fake=fake,
                                         worst_gini=round(wg, 4), sybil_extract_pct_max=round(se, 3),
                                         river_years=round(ry, 1), feasible=ok))
    feas = [g for g in grid if g["feasible"]]
    return grid, feas

if __name__ == "__main__":
    grid, feas = calibrate()
    h_rows = recalibrate_h()
    # T1 empirical check: extraction identical across (half, cap, flow) at fixed (p_clear, fake)
    probe = [g for g in grid if g["p_clear"] == 0.10 and g["sybil_fake"] == 3]
    t1 = len(set(x["sybil_extract_pct_max"] for x in probe))
    out = dict(meta=dict(formula="E1 = min(ScheduleDecay, PerHumanCap*A, FlowRate*V) + band-gate eligibility",
                         sybil_share=SYBIL_SHARE, shock="+-80%", alpha=ALPHA, seeds=list(SEEDS),
                         disclosures=["100-Pareto-quantile binned honest population",
                                      "sybil clear-rate sampled gaussian around p (min 8 seeds)",
                                      "non-clearing sybils counted at zero holdings in Gini",
                                      "R0 fixed at 150k: T1 proves shares are schedule-independent"]),
               targets=dict(gini_max=0.35, sybil_extract_pct_max=2.0, river_years_min=7.0),
               grid_size=len(grid), feasible_count=len(feas),
               theorem_T1_distinct_extractions_p10_fake3=t1,
               binding_stats=dict(fail_gini=len([g for g in grid if g["worst_gini"] > 0.35]),
                                  fail_sybil=len([g for g in grid if g["sybil_extract_pct_max"] >= 2.0]),
                                  fail_river=len([g for g in grid if g["river_years"] < 7.0])),
               feasible_sample=feas[:10],
               p_clear_boundary=[g for g in grid if g["half"] == 8 and g["cap_ph"] == 500 and g["flow_unit"] == 2 and g["sybil_fake"] == 10],
               o2_p0_1_recalibration=dict(
                   h_min_for_tail_2pct=round(100 * H_MIN, 3),
                   rows=h_rows,
                   all_rows=[{"h": r["h"], "tail": r["tail_pct_5yr"], "tail_ok": r["tail_ok"],
                              "p": r["p_clear"], "fake": r["sybil_fake"],
                              "extract": r["sybil_extract_pct_max"], "sybil_ok": r["sybil_ok"],
                              "gini": r["worst_gini"]} for r in h_rows]))
    print(json.dumps(out, indent=1))
    with open("docs/MC_POVB_O1_V1.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=1))
