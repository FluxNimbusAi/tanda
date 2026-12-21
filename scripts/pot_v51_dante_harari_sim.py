#!/usr/bin/env python3
"""POT v5.1 Harari and Dante engine deterministic simulation.

Card t_9d12141d (POT_Pass2.13c_HarariDanteEngine, owner order d3b0m3n).

Stdlib only: no RNG, no network, no imported weights, no Part I constants.
Every constant below is defined locally, so the whole module reproduces
byte for byte run to run.

Lanes:
  a) Harari cross-cluster scale factor H_harari = N_clusters / (N_clusters
     + 2.0) integrating the three-pool PoC mass M_t, so single-clique
     wash activity plateaus while multi-cluster builders and roommates
     scale cleanly.
  b) Dante Contrapasso kinematic extrapolation penalty P_extrap =
     max(0, Lambda_extrap - 1.15) ** 2 widening epistemic uncertainty
     h_t immediately when requested volume or circular churn spikes
     ahead of M_t, plus 100 percent prefunded Purgatorio rehab where
     dust splits cannot clear large faults and serial 6-epoch resets
     yield negative NPV.
"""

from __future__ import annotations

import math
from typing import Dict, List, TypedDict

# --------------------------------------------------------------------------
# Local constants (zero Part I weights).
# --------------------------------------------------------------------------

HARARI_CLUSTER_OFFSET = 2.0            # H_harari = N / (N + 2.0)
WASH_CREDIT_CAP_USDC_MICROS = 300_000  # wash ceiling inside M_t before H
CLEAN_POOL_BUILDERS_USDC_MICROS = 100_000
CLEAN_POOL_ROOMMATES_USDC_MICROS = 100_000

CONTRAPASSO_THRESHOLD = 1.15           # Lambda_extrap knee
CONTRAPASSO_EXPONENT = 2               # quadratic penalty exponent
EPISTEMIC_H_FLOOR = 0.10               # h_t base epistemic uncertainty

REHAB_RESET_EPOCHS = 6                 # serial reset schedule length
RESET_COST_USDC_MICROS = 100_000       # cost of one forfeiting reset epoch
REPAY_VALUE_USDC_MICROS = 450_000      # value of one prefunded repay epoch
NPV_DISCOUNT_PER_EPOCH = 0.05

DUST_INCREMENT_USDC_MICROS = 1_000     # dust sized payment increment


# --------------------------------------------------------------------------
# Lane a: Harari cross-cluster scale factor and three-pool PoC mass.
# --------------------------------------------------------------------------


def h_harari(n_clusters: int) -> float:
    """Harari cross-cluster scale factor H = N / (N + 2.0).

    N = 0 yields 0.0 (no clusters, no trusted mass). The factor is
    strictly increasing in N and approaches 1.0 asymptotically: a single
    clique is discounted to one third and no amount of single-clique
    volume can lift that discount, while each additional distinct
    cluster moves the ecosystem cleanly toward full trust.
    """
    if isinstance(n_clusters, bool) or not isinstance(n_clusters, int):
        raise TypeError("n_clusters must be an int")
    if n_clusters < 0:
        raise ValueError("n_clusters must be non-negative")
    return n_clusters / (n_clusters + HARARI_CLUSTER_OFFSET)


def poc_mass(
    pool1_q: int,
    pool2_q: int,
    pool3_q: int,
    n_clusters: int,
) -> float:
    """Three-pool PoC mass M_t integrated through the Harari factor.

    M_t = H_harari(N) * (pool1_q + pool2_q + min(pool3_q, WASH_CAP))

    pool1_q is builder mass, pool2_q is roommate mass, pool3_q is wash
    mass. Clean pools carry no ceiling, so multi-cluster builders and
    roommates scale cleanly. Wash mass saturates at the local ceiling
    before the H factor, so single-clique wash activity plateaus at
    H(N) * WASH_CAP no matter how hard the clique churns.
    """
    for name, value in (
        ("pool1_q", pool1_q),
        ("pool2_q", pool2_q),
        ("pool3_q", pool3_q),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an int")
        if value < 0:
            raise ValueError(f"{name} must be non-negative")
    return h_harari(n_clusters) * (
        pool1_q + pool2_q + min(pool3_q, WASH_CREDIT_CAP_USDC_MICROS)
    )


class HarariRow(TypedDict):
    """One period of a Harari scenario."""

    round_idx: int
    n_clusters: int
    h_harari: float
    wash_q: int
    mass: float


def harari_single_clique_wash(rounds: int = 8) -> List[HarariRow]:
    """Single-clique wash trajectory: mass plateaus once the wash pool
    saturates the ceiling. Clean pools stay flat, cluster count stays 1,
    so the Harari factor is frozen at one third for the whole run."""
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    rows: List[HarariRow] = []
    wash = 10_000
    for t in range(rounds):
        rows.append(
            {
                "round_idx": t,
                "n_clusters": 1,
                "h_harari": h_harari(1),
                "wash_q": wash,
                "mass": poc_mass(
                    CLEAN_POOL_BUILDERS_USDC_MICROS,
                    CLEAN_POOL_ROOMMATES_USDC_MICROS,
                    wash,
                    1,
                ),
            }
        )
        wash *= 4
    return rows


def harari_multicluster_clean(cluster_counts=(1, 2, 3, 4, 6, 8)) -> List[Dict[str, float]]:
    """Multi-cluster clean scaling: k clusters each contribute 50 000
    builder micros and 25 000 roommate micros, wash stays at zero.
    Per-cluster mass H(k) * 75 000 is strictly increasing in k, which is
    the clean scaling property the wash lane cannot buy."""
    out: List[Dict[str, float]] = []
    for k in cluster_counts:
        builders = 50_000 * k
        roommates = 25_000 * k
        mass = poc_mass(builders, roommates, 0, k)
        out.append(
            {
                "clusters": float(k),
                "h_harari": h_harari(k),
                "mass": mass,
                "mass_per_cluster": mass / k,
            }
        )
    return out


# --------------------------------------------------------------------------
# Lane b: Dante Contrapasso penalty, Purgatorio rehab, reset NPV.
# --------------------------------------------------------------------------


def lambda_extrap(
    requested_volume_micros: int,
    circular_churn_micros: int,
    mass_micros: float,
) -> float:
    """Kinematic extrapolation ratio: demand side (requested volume plus
    circular churn) measured against the integrated mass M_t. Values
    above 1 mean the request book is running ahead of settled mass."""
    for name, value in (
        ("requested_volume_micros", requested_volume_micros),
        ("circular_churn_micros", circular_churn_micros),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an int")
        if value < 0:
            raise ValueError(f"{name} must be non-negative")
    denominator = max(float(mass_micros), 1.0)
    return (float(requested_volume_micros) + float(circular_churn_micros)) / denominator


def p_extrap(lambda_value: float) -> float:
    """Contrapasso penalty P = max(0, Lambda - 1.15) ** 2.

    Zero at and below the knee, quadratic above it: the penalty widens
    epistemic uncertainty fastest exactly where the request book detaches
    from settled mass.
    """
    if isinstance(lambda_value, bool) or not isinstance(lambda_value, (int, float)):
        raise TypeError("lambda_value must be a number")
    excess = float(lambda_value) - CONTRAPASSO_THRESHOLD
    return max(0.0, excess) ** CONTRAPASSO_EXPONENT


def widen_h(h_t: float, penalty: float) -> float:
    """Immediate epistemic uncertainty widening: h_t absorbs the penalty
    in the same step, with no smoothing or lag. h_t never decays on its
    own; only a settled (low Lambda) book stops further widening."""
    return float(h_t) + float(penalty)


class DanteRow(TypedDict):
    """One period of the Contrapasso trajectory."""

    round_idx: int
    requested_volume_micros: int
    circular_churn_micros: int
    mass_micros: float
    lambda_extrap: float
    p_extrap: float
    h_t: float


def dante_contrapasso_rounds(mass_micros: float = 1_000_000.0) -> List[DanteRow]:
    """Calm rounds, one demand spike, then a calm aftermath.

    Rounds 0 through 2 are calm (requested 400 000, churn 50 000, well
    under the knee). Round 3 is the spike (requested 2 000 000, churn
    1 500 000): Lambda jumps far past 1.15 and h_t widens by the full
    penalty immediately. Rounds 4 and 5 hold the widened uncertainty:
    the spike does not unwind on its own.
    """
    rows: List[DanteRow] = []
    h_t = EPISTEMIC_H_FLOOR
    for t in range(6):
        spike = t == 3
        requested = 2_000_000 if spike else 400_000
        churn = 1_500_000 if spike else 50_000
        lam = lambda_extrap(requested, churn, mass_micros)
        pen = p_extrap(lam)
        h_t = widen_h(h_t, pen)
        rows.append(
            {
                "round_idx": t,
                "requested_volume_micros": requested,
                "circular_churn_micros": churn,
                "mass_micros": mass_micros,
                "lambda_extrap": lam,
                "p_extrap": pen,
                "h_t": h_t,
            }
        )
    return rows


class PurgatorioResult(TypedDict):
    """Outcome of one Purgatorio rehab attempt."""

    fault_micros: int
    prefunded_micros: int
    splits_used: int
    escrow_micros: int
    balance_remaining_micros: int
    fault_cleared: bool


def purgatorio_dust_split(
    fault_micros: int,
    prefunded_micros: int,
    dust_increment_micros: int = DUST_INCREMENT_USDC_MICROS,
    max_splits: int = 100_000,
) -> PurgatorioResult:
    """100 percent prefunded Purgatorio rehab with dust sized splits.

    Each split moves one dust increment from the prefunded balance into
    escrow. The fault clears only when escrow covers 100 percent of it.
    A large fault beyond the prefund therefore cannot be cleared by any
    number of dust splits: the increments accumulate, the balance drains,
    and the fault stays open. Small faults clear once the dust total
    reaches the fault at full prefunding.
    """
    for name, value in (
        ("fault_micros", fault_micros),
        ("prefunded_micros", prefunded_micros),
        ("dust_increment_micros", dust_increment_micros),
        ("max_splits", max_splits),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an int")
        if value <= 0:
            raise ValueError(f"{name} must be positive")
    balance = prefunded_micros
    escrow = 0
    splits_used = 0
    while balance > 0 and escrow < fault_micros and splits_used < max_splits:
        increment = min(dust_increment_micros, balance)
        escrow += increment
        balance -= increment
        splits_used += 1
    return {
        "fault_micros": fault_micros,
        "prefunded_micros": prefunded_micros,
        "splits_used": splits_used,
        "escrow_micros": escrow,
        "balance_remaining_micros": balance,
        "fault_cleared": escrow >= fault_micros,
    }


def rehab_serial_reset_npv(
    reset_epochs: int = REHAB_RESET_EPOCHS,
    reset_cost_micros: int = RESET_COST_USDC_MICROS,
    discount: float = NPV_DISCOUNT_PER_EPOCH,
) -> float:
    """NPV of serial forfeiting resets: every epoch wipes accrued
    progress and pays the reset cost, so the discounted cash flow is
    strictly negative for any positive reset cost."""
    if reset_epochs < 1:
        raise ValueError("reset_epochs must be >= 1")
    if reset_cost_micros <= 0:
        raise ValueError("reset_cost_micros must be positive")
    if discount <= -1.0:
        raise ValueError("discount must be greater than -1")
    npv = 0.0
    for t in range(1, reset_epochs + 1):
        npv -= float(reset_cost_micros) / math.pow(1.0 + discount, t)
    return npv


def rehab_prefunded_npv(
    repay_value_micros: int = REPAY_VALUE_USDC_MICROS,
    discount: float = NPV_DISCOUNT_PER_EPOCH,
) -> float:
    """NPV of the honest path: one fully prefunded repay epoch. Strictly
    positive, the contrast the serial reset schedule cannot reach."""
    if repay_value_micros <= 0:
        raise ValueError("repay_value_micros must be positive")
    return float(repay_value_micros) / (1.0 + discount)


# --------------------------------------------------------------------------
# Scenario entry point.
# --------------------------------------------------------------------------


class ScenarioBundle(TypedDict):
    """Result bundle of every v5.1 scenario."""

    single_clique_wash: List[HarariRow]
    multicluster_clean: List[Dict[str, float]]
    contrapasso_rounds: List[DanteRow]
    large_fault: PurgatorioResult
    small_fault: PurgatorioResult
    under_prefund: PurgatorioResult
    reset_npv: float
    prefund_npv: float


def run_all_scenarios() -> ScenarioBundle:
    """Run every scenario and return the result bundle."""
    single = harari_single_clique_wash()
    multi = harari_multicluster_clean()
    dante = dante_contrapasso_rounds()
    large_fault = purgatorio_dust_split(1_000_000, 400_000)
    small_fault = purgatorio_dust_split(300_000, 400_000)
    under_prefund = purgatorio_dust_split(300_000, 299_999)
    reset_npv = rehab_serial_reset_npv()
    prefund_npv = rehab_prefunded_npv()
    return {
        "single_clique_wash": single,
        "multicluster_clean": multi,
        "contrapasso_rounds": dante,
        "large_fault": large_fault,
        "small_fault": small_fault,
        "under_prefund": under_prefund,
        "reset_npv": reset_npv,
        "prefund_npv": prefund_npv,
    }


def main() -> int:
    bundle = run_all_scenarios()
    single = bundle["single_clique_wash"]
    plateau_a = single[-1]["mass"]
    plateau_b = single[-2]["mass"]
    assert plateau_a == plateau_b, "single-clique wash must plateau"
    assert all(row["h_harari"] == 1.0 / 3.0 for row in single)
    multi = bundle["multicluster_clean"]
    per_cluster = [row["mass_per_cluster"] for row in multi]
    assert all(b > a for a, b in zip(per_cluster, per_cluster[1:]))
    dante_rows = bundle["contrapasso_rounds"]
    spike = dante_rows[3]
    assert spike["p_extrap"] > 0.0
    assert dante_rows[3]["h_t"] - dante_rows[2]["h_t"] == spike["p_extrap"]
    assert dante_rows[4]["h_t"] == dante_rows[3]["h_t"]
    large = bundle["large_fault"]
    assert not large["fault_cleared"]
    assert large["escrow_micros"] == large["prefunded_micros"]
    small = bundle["small_fault"]
    assert small["fault_cleared"]
    assert not bundle["under_prefund"]["fault_cleared"]
    assert bundle["reset_npv"] < 0.0
    assert bundle["prefund_npv"] > 0.0
    print(f"single-clique plateau mass: {plateau_a:.4f}")
    print(f"multicluster per-cluster mass: {per_cluster[0]:.4f} .. {per_cluster[-1]:.4f}")
    print(f"contrapasso spike lambda: {spike['lambda_extrap']:.4f}")
    print(f"contrapasso spike penalty: {spike['p_extrap']:.6f}")
    print(f"widened h_t: {dante_rows[-1]['h_t']:.6f}")
    print(f"large fault cleared: {large['fault_cleared']} (dust splits cannot clear)")
    print(f"small fault cleared: {small['fault_cleared']}")
    print(f"serial 6-epoch reset NPV: {bundle['reset_npv']:.4f}")
    print(f"prefunded repay NPV: {bundle['prefund_npv']:.4f}")
    print("ALL_SCENARIO_INVARIANTS_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())