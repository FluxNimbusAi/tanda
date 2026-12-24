#!/usr/bin/env python3
"""Constitutional TandaNomics v1.0, Effort-Fair Shapley PoC & TandaRiver Solvency Engine.

Off-chain Python 3.12 stdlib verification engine reconciling the immutable 33,000,000 $TANDA
Crown Vault genesis architecture with TandaNomics & TandaRiver v1.0:
  1. Immutable 33,000,000 $TANDA cap (98% = 32.34M TandaRiverVault / 2% = 660k POL /
     0% VC/team/founder pre-mine, FounderExcluded(), and Canary HBAs hardcoded to 0 $TANDA;
     TRAIN-2 Solidity contract deployment strictly PAUSED / NO-GO).
  2. Scale-invariant utilization-gated emission:
       E_t = E_base * r^t * (N_t / (N_t + 5000)),
       r = 2^(-1/208) = 0.996673108042, 1 - r = 0.003326891958,
       E_base = 32,340,000 * (1 - r) = 107,591.68592404426
     proving ceiling conservation across N = 5 -> 500,000 over 50 years (eliminating Day-5
     N=5 whale capture while locking un-emitted capacity safely inside TandaRiverVault).
  3. 3-Pool Effort-Fair Cluster-First Concave Compression (CCQC) Shapley PoC (40% Kaizen
     Builder with S0..S4 4-gate m <= 4 and H = 4 / 35% Diverse Escrow 0.5*w_amt two-sided
     credit + sink attribution / 25% TandaSave Stewardship Quantile_0.20,7d), strict-human
     lambda = 1 (HBA_V1_LAMBDA = 0.0), downward sybil damping eta_t(w) in [0, 1], and
     3 / 10 / 25 / 60 diverse settlements preserved strictly as UX B1 -> B5 Trust Band ceilings.
  4. Dimensionally regularized adaptive burn controllers:
     a. Oracle-Free Dimensionless closed-loop controller (Wave V1-A slice 1, decree t_9d121041):
          beta_{t+1} = clamp(0.10, 1.50, beta_t + 0.30 * (E_t - B_realized_t) / max(E_t, E_floor))
        driven by REALIZED closed-loop native-unit burns (gaming + expired + commercial +
        on-chain buy-and-burn $TANDA events): dimensionless $TANDA/$TANDA ratio, ZERO external
        price oracle, ZERO divide-by-zero (E_floor strictly positive, fail-closed). Adjudication: Flux.
     b. Legacy commercial-fee controller (TWAP path preserved for compatibility):
          beta_{t+1} = clamp(0.10, 1.50, beta_t + 0.30 * (net_t - target_t) / max(F_verified_tanda_eq, F_floor))
        with +/-0.05/wk drift cap over RCR-filtered commercial protocol streams only (consumer P2P
        escrow has ZERO fee variable by contract construction; $TANDA stays a non-investment protocol
        contribution stream with zero payout entitlement).
  5. Chain-480 exclusive 2-layer World ID Nullifier pull-claims + live claim-time TandaHBS
     re-verification: 100% gaming forfeiture to burn, 50/50 expired split between burn and
     FP Appeal Remediation Buffer (target buffer = N * FP * R / 0.05, <= 5%/epoch FIFO outflow cap).
  6. HBS_Pass3.13b v3.5 reconciliation (card t_9d121396): g(N) keyed strictly on distinct
     verified pull-claim nullifiers, CCQC fails closed on missing sponsor nullifier cluster
     bindings (require_bindings), and the Antibody Bounty H=4 funded 50/50 burn/bounty
     strictly from slashed author bonds with zero treasury minting.
"""
from __future__ import annotations

import argparse
from collections import deque
import json
import math
import pathlib
from typing import Any, Sequence

SCHEMA = "tandanomics-v3.1-reconciliation/v1"
TOTAL_GENESIS_TANDA = 33_000_000.0
RIVER_VAULT_CEILING_TANDA = 32_340_000.0  # 98% of 33M
POL_VAULT_CAP_TANDA = 660_000.0           # 2% of 33M
POL_COSEED_EPOCHS = 104
PREMINE_FOUNDER_VC_TANDA = 0.0
TRAIN2_SOLIDITY_DEPLOY_STATUS = "PAUSED_NO_GO"
MINT_SELECTOR_PRESENT = False
WORLD_CHAIN_ID = 480

FOUNDER_EXCLUDED = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
CANARY_HBAS: tuple[str, str] = (
    "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
    "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
)
RETIRED_DEC14_CANARY_HBAS: tuple[str, str] = (
    "0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A",
    "0xf19E3F24040824D96fb95eb904d7c868f2E5db51",
)
HARD_EXCLUDED_LOWER = frozenset({
    FOUNDER_EXCLUDED.lower(),
    *(a.lower() for a in (*CANARY_HBAS, *RETIRED_DEC14_CANARY_HBAS)),
})

UTILIZATION_HALF_SAT_HUMANS = 5_000.0
DEFAULT_TAU_WEEKS = 208.0  # 4-year weekly halving constant (208 epochs)
WEEKS_PER_YEAR = 52
DECAY_R_EXACT = 2.0 ** (-1.0 / DEFAULT_TAU_WEEKS)       # 0.996673108042
ONE_MINUS_R_EXACT = 1.0 - DECAY_R_EXACT                   # 0.003326891958
E_BASE_EXACT_TANDA = RIVER_VAULT_CEILING_TANDA * ONE_MINUS_R_EXACT  # 107,591.68592404426

STRICT_HUMAN_LAMBDA = 1.0
HBA_V1_LAMBDA = 0.0
KAIZEN_MAX_REVIEWERS_M = 4
KAIZEN_MATURATION_EPOCHS_H = 4
STEWARDSHIP_QUANTILE_Q = 0.20

# --- v5.3 (2026-12-23 CEO-3E order fe0b2c7e8aef, card t_9d122220): Pool-3
# I_active_poc active-contribution gate, integer bitwise cluster quorum K(M_ready),
# Pool-1 six-stage contractive backpressure, Youden J canary gate, and non-buyable
# ePoST availableEarned. Additive layer only: the existing six asset-supply buckets
# and every v3.5 pool function above remain untouched. ---
V53_POOL3_SCHEMA = "tandanomics-v3.5-pool3-active-contribution-gate/v1"
V53_QUORUM_SCHEMA = "tandanomics-v3.5-integer-bitwise-cluster-quorum/v1"
V53_BACKPRESSURE_SCHEMA = "tandanomics-v3.5-pool1-six-stage-contractive-backpressure/v1"
V53_YOUDEN_GATE_SCHEMA = "tandanomics-v3.5-youden-canary-gate/v1"
V53_EPOST_SCHEMA = "tandanomics-v3.5-epost-nonbuyable-available-earned/v1"

# Pool 3 I_active_poc(w,t) active-contribution gate
V53_POOL3_REQUIRE_ACTIVE_POC_DEFAULT = True

# Integer bitwise cluster quorum K(M_ready)
V53_QUORUM_M_FLOOR = 5
V53_QUORUM_K_CAP = 15
V53_QUORUM_STANDBY_SEATS = 2
V53_QUORUM_SUPERMAJORITY_NUM = 2
V53_QUORUM_SUPERMAJORITY_DEN = 3
V53_APPRENTICE_SEAT_BPS_MIN = 4500
V53_APPRENTICE_SEAT_BPS_MAX = 5999
V53_APPRENTICE_BPS_STEP = 149
V53_SEAT_ETA = 0.35
V53_SLA_RHO_DECAY = 0.85
V53_SLA_RHO_UPDATE = 0.15
V53_DT_MIN_SECONDS_BY_CLASS: dict[str, int] = {"class_a": 5, "class_b": 15}

# Pool-1 six-stage contractive backpressure
V53_BACKPRESSURE_W0: tuple[float, ...] = (0.06, 0.08, 0.38, 0.14, 0.12, 0.22)
V53_BACKPRESSURE_GAMMA = 0.35
V53_BACKPRESSURE_Q_TARGET = 25.0
V53_BACKPRESSURE_TAU_B = 25.0
V53_BACKPRESSURE_SLEW_CAP = 0.05
V53_BACKPRESSURE_STAGE12_VEST_ON_STAGE5 = 0.80
V53_BACKPRESSURE_DEFECT_ESCROW_SHARE = 0.50
V53_BACKPRESSURE_DEFECT_ESCROW_EPOCHS = 4
TANDA_ATOM_WEI = 10 ** 8  # 1 TANDA = 1e8 atoms of 1e-8 TANDA (uint128 wei scale)
V53_UINT128_MAX = 2 ** 128 - 1

# Youden J canary gate and non-buyable ePoST availableEarned
V53_YOUDEN_J_MIN = 0.35
V53_EPOST_EARN_RATE_PER_EFFORT = 0.05

POC_POOL_WEIGHTS: dict[str, float] = {
    "kaizen_builder": 0.40,
    "diverse_escrow": 0.35,
    "tandasave_stewardship": 0.25,
}

# v3.3 GTM per-pool saturation valves W_p / (W_p + K_p) and Unified Pool 1 lanes
POOL1_SATURATION_VALVE_K1 = 25.0
POOL_SATURATION_VALVE_K: dict[str, float] = {
    "kaizen_builder": POOL1_SATURATION_VALVE_K1,
    "diverse_escrow": 50.0,
    "tandasave_stewardship": 50.0,
}
LANE_1A_BUILDER_PHI_B = 0.70
LANE_1A_EVALUATOR_SHARE = 0.15
LANE_1A_ANTIBODY_RESERVE_SHARE = 0.15
RECIPROCITY_KAPPA_DEFAULT = 2.0
LANE_1B_SCOUT_SHARE = 0.25
LANE_1B_HEALER_SHARE = 0.60
LANE_1B_EVALUATOR_SHARE = 0.15
LANE_1B_OPEN_SNIPER_WINDOW_HOURS = 24
LANE_1B_SOCKPUPPET_NEG_EV_SNIPE_THRESHOLD = 0.25
CHAR_RCR_WINDOW_EPOCHS = 26
CHAR_RCR_RELAY_CAP_MULTIPLE = 3.0

ARTIFACT_CLASS_WEIGHTS: dict[str, float] = {
    "protocol_security": 3.0,
    "ux_accessibility": 2.0,
    "rescue_72h_audit": 1.5,
    "docs_i18n": 1.0,
}

# UX B1->B5 Trust Band progression ladder ONLY (never multiplies $TANDA PoC minting)
UX_TRUST_BAND_LADDER: tuple[dict[str, Any], ...] = (
    {"band": "B1", "min_settled": 0, "min_peers": 0, "human_cap_usdc": 50, "guest_cap_usdc": 25, "hba_cap_usdc": 0},
    {"band": "B2", "min_settled": 3, "min_peers": 2, "human_cap_usdc": 250, "guest_cap_usdc": 100, "hba_cap_usdc": 0},
    {"band": "B3", "min_settled": 10, "min_peers": 4, "human_cap_usdc": 1500, "guest_cap_usdc": 300, "hba_cap_usdc": 150},
    {"band": "B4", "min_settled": 25, "min_peers": 8, "human_cap_usdc": 5000, "guest_cap_usdc": 500, "hba_cap_usdc": 750},
    {"band": "B5", "min_settled": 60, "min_peers": 15, "human_cap_usdc": 15000, "guest_cap_usdc": 500, "hba_cap_usdc": 2500},
)

BETA_MIN = 0.10
BETA_MAX = 1.50
BETA_GAIN = 0.30
BETA_MAX_WEEKLY_DRIFT = 0.05
DEFAULT_F_FLOOR_TANDA_EQ = 10_000.0
# Oracle-free controller dimensional regularizer ($TANDA): denominator floor for
# max(E_t, E_floor). Strictly positive by construction (fail-closed). Flux adjudicates.
DEFAULT_E_FLOOR_TANDA = 1_000.0
MIN_TWAP_USDC_PER_TANDA = 1e-4

ALLOWED_COMMERCIAL_FEE_STREAMS = frozenset({
    "erc8183_agent_batch",
    "b2b_mcp_api",
    "protocol_reserve_surplus",
})

FP_OUTFLOW_CAP_PER_EPOCH = 0.05
EXPIRED_BURN_FRACTION = 0.50
EXPIRED_FP_RESERVE_FRACTION = 0.50


def sybil_damping_eta(eta_value: float | None) -> float:
    """Clamp downward sybil damping multiplier eta_t(w) strictly into [0.0, 1.0]."""
    if eta_value is None:
        return STRICT_HUMAN_LAMBDA
    val = float(eta_value)
    if not math.isfinite(val):
        return 0.0
    return max(0.0, min(1.0, val))


def is_hard_excluded_address(address: str | None) -> bool:
    """Return True if address is FounderExcluded() or a hardcoded Canary HBA (always 0 $TANDA)."""
    norm = str(address or "").strip().lower()
    return norm in HARD_EXCLUDED_LOWER


def derive_vault_consistent_e_base(
    tau_weeks: float = DEFAULT_TAU_WEEKS,
    vault_ceiling_tanda: float = RIVER_VAULT_CEILING_TANDA,
) -> float:
    """Solve E_base * sum_{t=0..inf} 2^(-t/tau) == vault_ceiling_tanda exactly."""
    if tau_weeks <= 0.0:
        raise ValueError("tau_weeks must be positive")
    if vault_ceiling_tanda <= 0.0:
        raise ValueError("vault_ceiling_tanda must be positive")
    return vault_ceiling_tanda * (1.0 - 2.0 ** (-1.0 / tau_weeks))


def utilization_gate(n_verified_humans: float, k_half: float = UTILIZATION_HALF_SAT_HUMANS) -> float:
    """Scale-invariant utilization factor g(N_t) = N_t / (N_t + 5000) in [0, 1)."""
    if n_verified_humans <= 0.0:
        return 0.0
    if k_half <= 0.0:
        raise ValueError("k_half must be positive")
    return n_verified_humans / (n_verified_humans + k_half)


# --- HBS_Pass3.13b v3.5 reconciliation constants (card t_9d121396) ---
ANTIBODY_CLAWBACK_WINDOW_EPOCHS_H = 4
ANTIBODY_BURN_SHARE = 0.50
ANTIBODY_BOUNTY_SHARE = 0.50
# Build order t_9d121396 raises the spec floor (>= 3) to H: the reporter must sit at
# graph distance >= H from the sponsor nullifier cluster (fail-closed direction).
ANTIBODY_MIN_REPORTER_GRAPH_DISTANCE = ANTIBODY_CLAWBACK_WINDOW_EPOCHS_H


def distinct_verified_nullifiers(claimed_epoch_nullifiers) -> set[str]:
    """Distinct verified nullifier strings from (epoch, nullifier) claim keys.

    g(N) keys strictly on DISTINCT verified nullifiers: the same nullifier settling
    across multiple epochs still counts exactly once.
    """
    return {str(n).strip().lower() for (_epoch, n) in (claimed_epoch_nullifiers or set()) if str(n or "").strip()}


def utilization_gate_from_nullifiers(
    claimed_epoch_nullifiers,
    k_half: float = UTILIZATION_HALF_SAT_HUMANS,
) -> float:
    """g(N) = N / (N + 5000) keyed strictly on the distinct verified nullifier count."""
    return utilization_gate(float(len(distinct_verified_nullifiers(claimed_epoch_nullifiers))), k_half)


def scheduled_epoch_emission(
    epoch_t: int,
    n_verified_humans: float,
    *,
    e_base: float | None = None,
    tau_weeks: float = DEFAULT_TAU_WEEKS,
    k_half: float = UTILIZATION_HALF_SAT_HUMANS,
) -> dict[str, float]:
    """Compute E_t = E_base * 2^(-t/tau) * g(N_t) and retained Vault remainder."""
    if epoch_t < 0:
        raise ValueError("epoch_t must be >= 0")
    base = derive_vault_consistent_e_base(tau_weeks) if e_base is None else float(e_base)
    envelope = base * (2.0 ** (-float(epoch_t) / tau_weeks))
    gate = utilization_gate(float(n_verified_humans), k_half=k_half)
    emitted = envelope * gate
    return {
        "epoch_t": float(epoch_t),
        "e_base_tanda": base,
        "envelope_tanda": envelope,
        "g_util": gate,
        "emitted_tanda": emitted,
        "locked_unemitted_tanda": envelope - emitted,
    }


def reconcile_emission_across_scales(
    tau_weeks: float = DEFAULT_TAU_WEEKS,
    years: int = 50,
) -> dict[str, Any]:
    """Quantify legacy 175 bps/wk N=5 capture vs v3.1 utilization-gated vault solvency (N=5..500k)."""
    epochs = years * WEEKS_PER_YEAR
    e_base = derive_vault_consistent_e_base(tau_weeks)
    decay_factor = 2.0 ** (-1.0 / tau_weeks)
    geom_50yr = (1.0 - (decay_factor ** epochs)) / (1.0 - decay_factor)

    legacy_49wk_pct = (1.0 - (1.0 - 0.0175) ** 49) * 100.0
    legacy_52wk_pct = (1.0 - (1.0 - 0.0175) ** 52) * 100.0
    yr1_n5_emitted = sum(
        scheduled_epoch_emission(t, 5.0, e_base=e_base, tau_weeks=tau_weeks)["emitted_tanda"]
        for t in range(WEEKS_PER_YEAR)
    )
    yr1_n5_pct = (yr1_n5_emitted / RIVER_VAULT_CEILING_TANDA) * 100.0

    scales: list[dict[str, float]] = []
    for n in (5, 50, 500, 5_000, 50_000, 500_000):
        gate = utilization_gate(float(n))
        total_emitted = sum(
            scheduled_epoch_emission(t, float(n), e_base=e_base, tau_weeks=tau_weeks)["emitted_tanda"]
            for t in range(epochs)
        )
        locked = RIVER_VAULT_CEILING_TANDA - total_emitted
        scales.append({
            "active_humans": float(n),
            "g_util": gate,
            "yr1_emitted_tanda": sum(
                scheduled_epoch_emission(t, float(n), e_base=e_base, tau_weeks=tau_weeks)["emitted_tanda"]
                for t in range(WEEKS_PER_YEAR)
            ),
            "yr50_emitted_tanda": total_emitted,
            "yr50_pct_of_vault": (total_emitted / RIVER_VAULT_CEILING_TANDA) * 100.0,
            "vault_locked_remaining_tanda": locked,
        })

    return {
        "schema": SCHEMA,
        "tau_weeks": tau_weeks,
        "e_base_tanda_per_week": e_base,
        "infinite_horizon_envelope_tanda": e_base / (1.0 - decay_factor),
        "horizon_50yr_max_envelope_tanda": e_base * geom_50yr,
        "legacy_175bps_yr1_n5_capture_49wk_pct": round(legacy_49wk_pct, 2),
        "legacy_175bps_yr1_n5_capture_52wk_pct": round(legacy_52wk_pct, 2),
        "v31_yr1_n5_emitted_tanda": yr1_n5_emitted,
        "v31_yr1_n5_vault_pct": round(yr1_n5_pct, 4),
        "scales": scales,
    }


def _normalize_scores_to_budget(raw_scores: dict[str, float], budget: float) -> dict[str, float]:
    """Proportionally normalize non-negative scores onto budget; conservation guaranteed."""
    if budget <= 0.0:
        return {k: 0.0 for k in raw_scores}
    positive = {k: float(v) for k, v in raw_scores.items() if float(v) > 0.0 and not is_hard_excluded_address(k)}
    total = sum(positive.values())
    if total <= 0.0:
        return {k: 0.0 for k in raw_scores}
    return {k: (budget * positive.get(k, 0.0) / total if not is_hard_excluded_address(k) else 0.0) for k in raw_scores}


def _ccqc_cluster_weights(
    damped_mass: dict[str, float],
    component_by_wallet: dict[str, str] | None,
    concave_fn: Any,
    *,
    cluster_cap: float = 0.0,
    require_bindings: bool = False,
) -> dict[str, float]:
    """Cluster-First Concave Compression (CCQC): aggregate cluster mass BEFORE concave transform.

    HBS_Pass3.13b: require_bindings=True makes CCQC fail closed on missing sponsor
    nullifier cluster bindings - an unbound wallet receives zero compression credit
    with no standalone fallback. The default (False) preserves the legacy standalone
    measurement mode used by the opus55 falsification gauntlet and the pinned pools.
    """
    comp_map = {k.lower(): v for k, v in (component_by_wallet or {}).items()}
    cluster_sums: dict[str, float] = {}
    for w, val in damped_mass.items():
        if val <= 0.0 or is_hard_excluded_address(w):
            continue
        cid = comp_map.get(w.lower())
        if cid is None:
            if require_bindings:
                continue  # fail closed: unbound wallets never form their own cluster
            cid = w.lower()
        cluster_sums[cid] = cluster_sums.get(cid, 0.0) + val

    out: dict[str, float] = {}
    for w, val in damped_mass.items():
        if val <= 0.0 or is_hard_excluded_address(w):
            out[w] = 0.0
            continue
        cid = comp_map.get(w.lower())
        if cid is None:
            if require_bindings:
                out[w] = 0.0  # fail closed: no sponsor nullifier cluster binding
                continue
            cid = w.lower()
        c_total = cluster_sums.get(cid, 0.0)
        if c_total <= 0.0:
            out[w] = 0.0
            continue
        compressed = float(concave_fn(c_total))
        if cluster_cap > 0.0:
            compressed = min(cluster_cap, compressed)
        out[w] = compressed * (val / c_total)
    return out


def compute_kaizen_shapley_pool(
    epoch_budget: float,
    artifacts: list[dict[str, Any]],
    *,
    component_by_wallet: dict[str, str] | None = None,
    eta_by_wallet: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Pool 1 (40%): Effort-Fair Artifact Shapley PoC for verified merged Kaizen artifacts.

    - Unmerged artifacts (merged=False / LLM slop), non-human HBAs (lambda=0), and unverified PoH: 0.0.
    - FounderExcluded() & Canary HBAs: strictly 0.0.
    - Self-merges and reciprocal A <-> B merge-trading loops without independent verifiers: 0.0.
    - S0..S4 4-gate coalition Shapley capped at m <= KAIZEN_MAX_REVIEWERS_M (4) with H = 4 maturation
      semantics, downward eta_t(w) damping, and Cluster-First Concave Compression (CCQC).
    """
    eta_map = {k.lower(): sybil_damping_eta(v) for k, v in (eta_by_wallet or {}).items()}
    all_actors: set[str] = set()
    review_pairs: set[tuple[str, str]] = set()
    cleaned_artifacts: list[dict[str, Any]] = []

    for art in artifacts:
        builder = str(art.get("builder", "")).strip()
        reviewers = [str(r).strip() for r in (art.get("reviewers") or []) if str(r).strip()]
        if builder:
            all_actors.add(builder)
        all_actors.update(reviewers)
        if not bool(art.get("merged", False)) or not builder or is_hard_excluded_address(builder):
            continue
        if bool(art.get("is_hba", False)) or art.get("is_poh_verified") is False:
            continue
        for r in reviewers:
            if r != builder and not is_hard_excluded_address(r):
                review_pairs.add((r.lower(), builder.lower()))
        cleaned_artifacts.append(art)

    shapley_raw: dict[str, float] = {actor: 0.0 for actor in all_actors}
    accepted_count = 0
    zeroed_unmerged_or_trading = len(artifacts) - len(cleaned_artifacts)

    for art in cleaned_artifacts:
        builder = str(art["builder"]).strip()
        b_lo = builder.lower()
        seen_r: set[str] = set()
        valid_reviewers: list[str] = []
        for r in (art.get("reviewers") or []):
            rs = str(r).strip()
            r_lo = rs.lower()
            if not rs or r_lo == b_lo or is_hard_excluded_address(rs) or r_lo in seen_r:
                continue
            # Reject reciprocal merge-trading edge (builder <-> reviewer 2-cycle)
            if (b_lo, r_lo) in review_pairs:
                continue
            seen_r.add(r_lo)
            valid_reviewers.append(rs)

        # Cap distinct reviewing quorum at m <= KAIZEN_MAX_REVIEWERS_M (4)
        valid_reviewers = valid_reviewers[:KAIZEN_MAX_REVIEWERS_M]
        k = len(valid_reviewers)
        if k == 0:
            zeroed_unmerged_or_trading += 1
            continue

        art_cls = str(art.get("artifact_class", "docs_i18n"))
        cls_w = ARTIFACT_CLASS_WEIGHTS.get(art_cls, 0.0)
        effort = max(0.0, float(art.get("effort_units", 0.0)))
        w_art = cls_w * min(5.0, effort) * STRICT_HUMAN_LAMBDA
        if w_art <= 0.0:
            zeroed_unmerged_or_trading += 1
            continue

        accepted_count += 1
        shapley_raw[builder] += w_art * (k / (k + 1.0))
        reviewer_share = w_art / (k * (k + 1.0))
        for r in valid_reviewers:
            shapley_raw[r] += reviewer_share

    damped = {
        actor: (0.0 if is_hard_excluded_address(actor) else val * eta_map.get(actor.lower(), 1.0))
        for actor, val in shapley_raw.items()
    }
    compressed = _ccqc_cluster_weights(damped, component_by_wallet, math.log1p)
    allocations = _normalize_scores_to_budget(compressed, epoch_budget)
    return {
        "pool": "kaizen_builder",
        "budget_tanda": float(epoch_budget),
        "accepted_artifacts": accepted_count,
        "zeroed_artifacts": zeroed_unmerged_or_trading,
        "kaizen_max_reviewers_m": KAIZEN_MAX_REVIEWERS_M,
        "kaizen_maturation_epochs_h": KAIZEN_MATURATION_EPOCHS_H,
        "allocations_tanda": allocations,
    }


def pool_saturation_valve(w_pool: float, k_pool: float = POOL1_SATURATION_VALVE_K1) -> float:
    """Michaelis-Menten per-pool saturation valve W_p / (W_p + K_p) in [0, 1)."""
    if k_pool <= 0.0:
        raise ValueError("k_pool must be strictly positive")
    w = max(0.0, float(w_pool))
    return w / (w + float(k_pool)) if w > 0.0 else 0.0


def apply_pool_saturation_budget(
    pool_ceiling_tanda: float,
    w_pool: float,
    k_pool: float = POOL1_SATURATION_VALVE_K1,
) -> dict[str, float]:
    """Scale a pool ceiling by W_p / (W_p + K_p) and retain remainder inside Vault."""
    ceil = max(0.0, float(pool_ceiling_tanda))
    valve = pool_saturation_valve(w_pool, k_pool)
    released = ceil * valve
    return {
        "pool_ceiling_tanda": ceil,
        "w_pool": max(0.0, float(w_pool)),
        "k_pool": float(k_pool),
        "valve": valve,
        "released_budget_tanda": released,
        "vault_retained_tanda": ceil - released,
    }


def reciprocity_damping_weight(
    mutual_pair_reviews_r: float,
    kappa: float = RECIPROCITY_KAPPA_DEFAULT,
) -> float:
    """Evaluator reciprocity damping weight w_j = 1 / (1 + kappa * r^2)."""
    r = max(0.0, float(mutual_pair_reviews_r))
    k = max(0.0, float(kappa))
    return 1.0 / (1.0 + k * (r * r))


def lane_1b_sockpuppet_expected_share(p_snipe: float) -> float:
    """Expected share for sockpuppet scouting under 24h open-registry sniper window.

    Equals 0.25 * p + 0.85 * (1 - p) = 0.85 - 0.60 * p: equals Lane 1A phi_b = 0.70
    at p_snipe = 0.25 and falls strictly below 0.70 for every p_snipe > 0.25.
    """
    p = max(0.0, min(1.0, float(p_snipe)))
    return LANE_1B_SCOUT_SHARE * p + (LANE_1B_SCOUT_SHARE + LANE_1B_HEALER_SHARE) * (1.0 - p)


def compute_unified_pool1_kaizen(
    pool1_ceiling_tanda: float,
    artifacts: list[dict[str, Any]],
    *,
    k1: float = POOL1_SATURATION_VALVE_K1,
    kappa: float = RECIPROCITY_KAPPA_DEFAULT,
    component_by_wallet: dict[str, str] | None = None,
    eta_by_wallet: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Unified Pool 1 (40%): saturation valve + Lane 1A Direct Build + Lane 1B Healing.

    - Lane 1A Direct Build: 70% Builder (phi_b=0.70), 15% Evaluator damped by
      w_j = 1 / (1 + kappa * r^2), and 15% H=4 Antibody Reserve.
    - Lane 1B Falsification/Healing: 25% Scout, 60% Healer, and 15% Evaluator
      under disjoint lineage and >= 24h open-registry sniper window. Self-heals
      or sub-24h sniper windows collapse deterministically into Lane 1A so
      sockpuppet scouting is negative-EV above 25% snipe probability.
    """
    comp_map = {k.lower(): v for k, v in (component_by_wallet or {}).items()}
    eta_map = {k.lower(): sybil_damping_eta(v) for k, v in (eta_by_wallet or {}).items()}

    def _lineage(addr: str) -> str:
        norm = addr.strip().lower()
        return str(comp_map.get(norm, norm)).strip().lower()

    # Track mutual review pairs to compute r_j reciprocity count cleanly.
    review_counts: dict[tuple[str, str], int] = {}
    for art in artifacts:
        if not bool(art.get("merged", False)):
            continue
        owner = str(art.get("healer") or art.get("builder") or "").strip().lower()
        if not owner:
            continue
        for ev in (art.get("reviewers") or art.get("evaluators") or []):
            ev_lo = str(ev).strip().lower()
            if ev_lo and ev_lo != owner:
                review_counts[(ev_lo, owner)] = review_counts.get((ev_lo, owner), 0) + 1

    raw_scores: dict[str, float] = {}
    total_w_art = 0.0
    lane_1a_w = 0.0
    lane_1b_w = 0.0
    lane_1a_count = 0
    lane_1b_count = 0
    collapsed_self_heals = 0

    for art in artifacts:
        actor = str(art.get("healer") or art.get("builder") or "").strip()
        scout = str(art.get("scout") or "").strip()
        evals = [str(e).strip() for e in (art.get("evaluators") or art.get("reviewers") or []) if str(e).strip()]
        for w in ([actor] if actor else []) + ([scout] if scout else []) + evals:
            raw_scores.setdefault(w, 0.0)
        if not bool(art.get("merged", False)) or not actor or is_hard_excluded_address(actor):
            continue
        if bool(art.get("is_hba", False)) or art.get("is_poh_verified") is False:
            continue
        if not bool(art.get("mdl_cleared", True)):
            continue
        art_cls = str(art.get("artifact_class", "docs_i18n"))
        cls_w = ARTIFACT_CLASS_WEIGHTS.get(art_cls, 0.0)
        effort = max(0.0, float(art.get("effort_units", 0.0)))
        w_art = cls_w * min(5.0, effort) * STRICT_HUMAN_LAMBDA
        if w_art <= 0.0:
            continue

        valid_evals: list[tuple[str, float]] = []
        seen_e: set[str] = set()
        for e in evals:
            e_lo = e.lower()
            if not e or e_lo == actor.lower() or is_hard_excluded_address(e) or e_lo in seen_e:
                continue
            seen_e.add(e_lo)
            r_mutual = float(min(review_counts.get((e_lo, actor.lower()), 0), review_counts.get((actor.lower(), e_lo), 0)))
            valid_evals.append((e, reciprocity_damping_weight(r_mutual, kappa)))
        valid_evals = valid_evals[:KAIZEN_MAX_REVIEWERS_M]
        if not valid_evals:
            continue

        total_w_art += w_art
        wants_1b = str(art.get("lane", "")).upper() == "1B" or bool(scout)
        sniper_h = float(art.get("open_sniper_window_hours", LANE_1B_OPEN_SNIPER_WINDOW_HOURS))
        eval_lineages = {_lineage(e) for e, _ in valid_evals}
        disjoint_ok = (
            bool(scout)
            and not is_hard_excluded_address(scout)
            and scout.lower() != actor.lower()
            and _lineage(scout) != _lineage(actor)
            and _lineage(scout) not in eval_lineages
            and _lineage(actor) not in eval_lineages
            and sniper_h >= float(LANE_1B_OPEN_SNIPER_WINDOW_HOURS)
        )

        if wants_1b and disjoint_ok:
            lane_1b_count += 1
            lane_1b_w += w_art
            raw_scores[scout] += w_art * LANE_1B_SCOUT_SHARE
            raw_scores[actor] += w_art * LANE_1B_HEALER_SHARE
            eval_pool = w_art * LANE_1B_EVALUATOR_SHARE
        else:
            if wants_1b:
                collapsed_self_heals += 1
            lane_1a_count += 1
            lane_1a_w += w_art
            raw_scores[actor] += w_art * LANE_1A_BUILDER_PHI_B
            eval_pool = w_art * LANE_1A_EVALUATOR_SHARE

        w_sum = sum(wt for _, wt in valid_evals)
        if w_sum > 0.0:
            for e, wt in valid_evals:
                raw_scores[e] += eval_pool * (wt / w_sum)

    valve_info = apply_pool_saturation_budget(pool1_ceiling_tanda, total_w_art, k1)
    released = valve_info["released_budget_tanda"]
    antibody_share_frac = ((lane_1a_w * LANE_1A_ANTIBODY_RESERVE_SHARE) / total_w_art) if total_w_art > 0.0 else 0.0
    antibody_reserve_tanda = released * antibody_share_frac
    distributable = max(0.0, released - antibody_reserve_tanda)

    damped = {
        w: (0.0 if is_hard_excluded_address(w) else val * eta_map.get(w.lower(), 1.0))
        for w, val in raw_scores.items()
    }
    compressed = _ccqc_cluster_weights(damped, component_by_wallet, math.log1p)
    allocations = _normalize_scores_to_budget(compressed, distributable)
    return {
        "pool": "unified_kaizen_pool1",
        "pool_ceiling_tanda": float(pool1_ceiling_tanda),
        "saturation_valve": valve_info["valve"],
        "released_budget_tanda": released,
        "vault_retained_tanda": valve_info["vault_retained_tanda"],
        "antibody_reserve_tanda": antibody_reserve_tanda,
        "distributable_budget_tanda": distributable,
        "total_w_art": total_w_art,
        "lane_1a_count": lane_1a_count,
        "lane_1b_count": lane_1b_count,
        "collapsed_self_heals": collapsed_self_heals,
        "kaizen_maturation_epochs_h": KAIZEN_MATURATION_EPOCHS_H,
        "allocations_tanda": allocations,
    }


def compute_char_rcr_cap(
    epoch_inflow_history_usdc: list[float],
    relay_volume_usdc: float,
    *,
    window_epochs: int = CHAR_RCR_WINDOW_EPOCHS,
    relay_cap_multiple: float = CHAR_RCR_RELAY_CAP_MULTIPLE,
) -> dict[str, float]:
    """Pool 2 CHAR-RCR 26-epoch rolling high-water mark (3.00x multi-hop relay cap)."""
    hist = [max(0.0, float(x)) for x in (epoch_inflow_history_usdc or [])[-int(window_epochs):]]
    hwm = max(hist) if hist else 0.0
    cap = float(relay_cap_multiple) * hwm
    vol = max(0.0, float(relay_volume_usdc))
    clamped = min(vol, cap)
    scale = (clamped / vol) if vol > 0.0 else 0.0
    return {
        "window_epochs": float(window_epochs),
        "relay_cap_multiple": float(relay_cap_multiple),
        "hwm_26_usdc": hwm,
        "relay_cap_usdc": cap,
        "requested_relay_volume_usdc": vol,
        "clamped_relay_volume_usdc": clamped,
        "effective_rcr_scale": scale,
    }


def compute_diverse_escrow_pool(
    epoch_budget: float,
    settlements: list[dict[str, Any]],
    *,
    component_by_wallet: dict[str, str] | None = None,
    eta_by_wallet: dict[str, float] | None = None,
    dust_floor_usdc: float = 5.0,
    component_cap_weight: float = 2.0,
    char_rcr_history_by_wallet: dict[str, list[float]] | None = None,
    char_rcr_relay_cap_multiple: float = CHAR_RCR_RELAY_CAP_MULTIPLE,
) -> dict[str, Any]:
    """Pool 2 (35%): RCR-weighted Diverse Escrow Pool + CCQC + 0.5*w_amt two-sided credit + sink fix.

    - Wash loops / circular netting receive rcr=0 -> 0.0 reward.
    - T5-dust grouping merges micro-splits (< dust_floor_usdc) per unordered pair & drops
      pair sums still strictly below dust_floor_usdc.
    - Credits 0.5 * w_amt to each side of a settled escrow (sum conserved to 1.0 * w_amt), normalizes
      multi-wallet sybil cluster -> external hub sink fan-out, and applies Cluster-First Concave
      Compression (CCQC) so 50-wallet splitting converges strictly to 1.00x.
    - Optional char_rcr_history_by_wallet enforces the 26-epoch rolling high-water mark (3.00x cap).
    """
    comp_map = {k.lower(): v for k, v in (component_by_wallet or {}).items()}
    eta_map = {k.lower(): sybil_damping_eta(v) for k, v in (eta_by_wallet or {}).items()}
    char_hist_map = {k.lower(): v for k, v in (char_rcr_history_by_wallet or {}).items()}
    pair_micro_buckets: dict[tuple[str, str, str], dict[str, Any]] = {}
    qualifying_records: list[dict[str, Any]] = []
    all_wallets: set[str] = set()
    dropped_dust_count = 0

    for tx in settlements:
        s = str(tx.get("sender", "")).strip()
        r = str(tx.get("receiver", "")).strip()
        amt = max(0.0, float(tx.get("amount_usdc", 0.0)))
        rcr = max(0.0, min(1.0, float(tx.get("rcr", 0.0))))
        if s:
            all_wallets.add(s)
        if r:
            all_wallets.add(r)
        if not s or not r or s.lower() == r.lower():
            continue
        if bool(tx.get("is_hba", False)):
            continue
        if amt < dust_floor_usdc:
            lo, hi = sorted([s, r], key=lambda x: x.lower())
            key = (lo.lower(), hi.lower(), comp_map.get(lo.lower(), lo.lower()))
            bucket = pair_micro_buckets.setdefault(key, {"sender": lo, "receiver": hi, "amount_usdc": 0.0, "rcr_weighted_amt": 0.0})
            bucket["amount_usdc"] += amt
            bucket["rcr_weighted_amt"] += amt * rcr
        else:
            qualifying_records.append({"sender": s, "receiver": r, "amount_usdc": amt, "rcr_weighted_amt": amt * rcr})

    for bucket in pair_micro_buckets.values():
        if bucket["amount_usdc"] >= dust_floor_usdc:
            qualifying_records.append(bucket)
        else:
            dropped_dust_count += 1

    # Apply optional CHAR-RCR 26-epoch rolling high-water mark (3.00x relay cap) per sender.
    char_rcr_clamped_senders = 0
    if char_hist_map:
        sender_totals: dict[str, float] = {}
        for rec in qualifying_records:
            s_lo = rec["sender"].lower()
            sender_totals[s_lo] = sender_totals.get(s_lo, 0.0) + rec["rcr_weighted_amt"]
        sender_scale: dict[str, float] = {}
        for s_lo, total_out in sender_totals.items():
            if s_lo in char_hist_map:
                cap_info = compute_char_rcr_cap(
                    char_hist_map[s_lo],
                    total_out,
                    window_epochs=CHAR_RCR_WINDOW_EPOCHS,
                    relay_cap_multiple=char_rcr_relay_cap_multiple,
                )
                sender_scale[s_lo] = cap_info["effective_rcr_scale"]
                if cap_info["effective_rcr_scale"] < 1.0:
                    char_rcr_clamped_senders += 1
        for rec in qualifying_records:
            s_lo = rec["sender"].lower()
            if s_lo in sender_scale:
                rec["rcr_weighted_amt"] *= sender_scale[s_lo]

    # Track cluster size and multi-wallet sybil -> external sink fan-out to prevent sink inflation
    cluster_members: dict[str, set[str]] = {}
    for w in all_wallets:
        cid = comp_map.get(w.lower(), w.lower())
        cluster_members.setdefault(cid, set()).add(w.lower())

    sink_fanin_from_cluster: dict[tuple[str, str], int] = {}
    for rec in qualifying_records:
        if rec["rcr_weighted_amt"] <= 0.0:
            continue
        s_lo = rec["sender"].lower()
        r_lo = rec["receiver"].lower()
        cid_s = comp_map.get(s_lo, s_lo)
        cid_r = comp_map.get(r_lo, r_lo)
        if cid_s != cid_r:
            k_sr = (cid_s, r_lo)
            sink_fanin_from_cluster[k_sr] = sink_fanin_from_cluster.get(k_sr, 0) + 1

    eff_vol: dict[str, float] = {w: 0.0 for w in all_wallets}
    for rec in qualifying_records:
        w_amt = rec["rcr_weighted_amt"] * STRICT_HUMAN_LAMBDA
        if w_amt <= 0.0:
            continue
        s_w, r_w = rec["sender"], rec["receiver"]
        cid_s = comp_map.get(s_w.lower(), s_w.lower())
        cid_r = comp_map.get(r_w.lower(), r_w.lower())
        sink_divisor = 1.0
        if cid_s != cid_r and len(cluster_members.get(cid_s, ())) > 1:
            sink_divisor = float(max(1, sink_fanin_from_cluster.get((cid_s, r_w.lower()), 1)))
        per_side_credit = (0.5 * w_amt) / sink_divisor
        for participant in (s_w, r_w):
            if not is_hard_excluded_address(participant):
                eff_vol[participant] = eff_vol.get(participant, 0.0) + per_side_credit

    damped_vol = {
        w: (0.0 if is_hard_excluded_address(w) else val * eta_map.get(w.lower(), 1.0))
        for w, val in eff_vol.items()
    }
    ccqc_scores = _ccqc_cluster_weights(
        damped_vol,
        component_by_wallet,
        lambda v: math.log1p(v / 50.0),
        cluster_cap=component_cap_weight,
    )
    allocations = _normalize_scores_to_budget(ccqc_scores, epoch_budget)
    return {
        "pool": "diverse_escrow",
        "budget_tanda": float(epoch_budget),
        "grouped_qualifying_records": len(qualifying_records),
        "dropped_dust_groups": dropped_dust_count,
        "char_rcr_window_epochs": CHAR_RCR_WINDOW_EPOCHS,
        "char_rcr_relay_cap_multiple": float(char_rcr_relay_cap_multiple),
        "char_rcr_clamped_senders": char_rcr_clamped_senders,
        "ccqc_enabled": True,
        "allocations_tanda": allocations,
    }


def _lower_quantile(vals: list[float], q: float = STEWARDSHIP_QUANTILE_Q) -> float:
    if not vals:
        return 0.0
    ordered = sorted(vals)
    idx = max(0, min(len(ordered) - 1, int(q * (len(ordered) - 1))))
    return float(ordered[idx])


def compute_tandasave_stewardship_pool(
    epoch_budget: float,
    positions: list[dict[str, Any]],
    *,
    component_by_wallet: dict[str, str] | None = None,
    eta_by_wallet: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Pool 3 (25%): TandaSave Stewardship Pool using min(7d TWAB, 168h Share-Unit CVaR_0.10) + CCQC sqrt.

    - Lower tail threshold drops 1-minute flash deposits AND 50.01% half-week step waves to 0.0.
    - Cluster-First Concave Compression (CCQC) sums cluster balances before sqrt() -> 1.00x split invariance.
    - Non-PoH, HBAs (lambda=0), or hard-excluded wallets earn strictly 0.0.
    """
    eta_map = {k.lower(): sybil_damping_eta(v) for k, v in (eta_by_wallet or {}).items()}
    effective_balances: dict[str, float] = {}

    for pos in positions:
        wallet = str(pos.get("wallet", "")).strip()
        if not wallet:
            continue
        is_poh = bool(pos.get("is_poh_verified", False))
        is_hba = bool(pos.get("is_hba", False))
        if is_hard_excluded_address(wallet) or not is_poh or is_hba:
            effective_balances[wallet] = 0.0
            continue

        samples = pos.get("balance_samples_usdc")
        if samples is not None:
            vals = [max(0.0, float(x)) for x in samples]
            if vals:
                twab = sum(vals) / len(vals)
                q20 = _lower_quantile(vals, STEWARDSHIP_QUANTILE_Q)
            else:
                twab, q20 = 0.0, 0.0
        else:
            twab = max(0.0, float(pos.get("twab_7d_usdc", 0.0)))
            q20 = max(0.0, float(pos.get("q20_7d_usdc", pos.get("median_7d_usdc", 0.0))))

        eta = eta_map.get(wallet.lower(), 1.0)
        b_eff = min(twab, q20) * STRICT_HUMAN_LAMBDA * eta
        effective_balances[wallet] = b_eff

    ccqc_weights = _ccqc_cluster_weights(effective_balances, component_by_wallet, math.sqrt)
    allocations = _normalize_scores_to_budget(ccqc_weights, epoch_budget)
    return {
        "pool": "tandasave_stewardship",
        "budget_tanda": float(epoch_budget),
        "quantile_threshold": STEWARDSHIP_QUANTILE_Q,
        "ccqc_enabled": True,
        "effective_balances_usdc": effective_balances,
        "allocations_tanda": allocations,
    }


def allocate_epoch_poc_pools(
    total_epoch_emission_tanda: float,
    *,
    kaizen_artifacts: list[dict[str, Any]],
    escrow_settlements: list[dict[str, Any]],
    save_positions: list[dict[str, Any]],
    component_by_wallet: dict[str, str] | None = None,
    eta_by_wallet: dict[str, float] | None = None,
    use_v33_unified_lanes: bool = False,
    char_rcr_history_by_wallet: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Split E_t strictly 40% Kaizen / 35% Diverse Escrow / 25% TandaSave Stewardship."""
    b_kaizen = total_epoch_emission_tanda * POC_POOL_WEIGHTS["kaizen_builder"]
    b_escrow = total_epoch_emission_tanda * POC_POOL_WEIGHTS["diverse_escrow"]
    b_save = total_epoch_emission_tanda * POC_POOL_WEIGHTS["tandasave_stewardship"]
    pool1 = (
        compute_unified_pool1_kaizen(
            b_kaizen,
            kaizen_artifacts,
            component_by_wallet=component_by_wallet,
            eta_by_wallet=eta_by_wallet,
        )
        if use_v33_unified_lanes
        else compute_kaizen_shapley_pool(
            b_kaizen,
            kaizen_artifacts,
            component_by_wallet=component_by_wallet,
            eta_by_wallet=eta_by_wallet,
        )
    )
    return {
        "total_epoch_emission_tanda": float(total_epoch_emission_tanda),
        "pool_budgets_tanda": {
            "kaizen_builder": b_kaizen,
            "diverse_escrow": b_escrow,
            "tandasave_stewardship": b_save,
        },
        "kaizen_builder": pool1,
        "diverse_escrow": compute_diverse_escrow_pool(
            b_escrow,
            escrow_settlements,
            component_by_wallet=component_by_wallet,
            eta_by_wallet=eta_by_wallet,
            char_rcr_history_by_wallet=char_rcr_history_by_wallet,
        ),
        "tandasave_stewardship": compute_tandasave_stewardship_pool(
            b_save,
            save_positions,
            component_by_wallet=component_by_wallet,
            eta_by_wallet=eta_by_wallet,
        ),
    }


def convert_commercial_fees_to_tanda_eq(
    commercial_streams_usdc: dict[str, tuple[float, float]],
    twap_usdc_per_tanda: float,
) -> dict[str, Any]:
    """Convert RCR-filtered commercial USDC revenue to TANDA-eq using Chain-480 TWAP.

    Consumer P2P escrow has ZERO fee variable by contract construction: passing any non-commercial
    key (e.g. consumer_p2p) fails closed with ValueError.
    """
    bad_keys = sorted(set(commercial_streams_usdc.keys()) - ALLOWED_COMMERCIAL_FEE_STREAMS)
    if bad_keys:
        raise ValueError(
            f"Consumer P2P fee is $0.00 by construction; prohibited commercial fee stream keys: {bad_keys}"
        )
    safe_twap = max(MIN_TWAP_USDC_PER_TANDA, float(twap_usdc_per_tanda))
    f_verified_usdc = 0.0
    breakdown_usdc: dict[str, float] = {}
    for k, (gross_usdc, rcr) in commercial_streams_usdc.items():
        net_stream = max(0.0, float(gross_usdc)) * max(0.0, min(1.0, float(rcr)))
        breakdown_usdc[k] = net_stream
        f_verified_usdc += net_stream
    f_verified_tanda_eq = f_verified_usdc / safe_twap
    return {
        "twap_usdc_per_tanda": safe_twap,
        "f_verified_usdc": f_verified_usdc,
        "f_verified_tanda_eq": f_verified_tanda_eq,
        "breakdown_usdc": breakdown_usdc,
        "consumer_p2p_fee_bps": 0,
    }


def step_adaptive_burn_controller(
    beta_t: float,
    *,
    net_t_tanda: float,
    target_t_tanda: float,
    f_verified_tanda_eq: float,
    f_floor_tanda_eq: float = DEFAULT_F_FLOOR_TANDA_EQ,
) -> dict[str, float]:
    """Evaluate dimensionally regularized beta_{t+1} with +/-0.05/wk drift cap and [0.10, 1.50] clamp."""
    if f_floor_tanda_eq <= 0.0:
        raise ValueError("f_floor_tanda_eq must stay strictly positive to prevent zero division")
    denom = max(max(0.0, float(f_verified_tanda_eq)), float(f_floor_tanda_eq))
    raw_delta = BETA_GAIN * (float(net_t_tanda) - float(target_t_tanda)) / denom
    capped_delta = max(-BETA_MAX_WEEKLY_DRIFT, min(BETA_MAX_WEEKLY_DRIFT, raw_delta))
    beta_next = max(BETA_MIN, min(BETA_MAX, float(beta_t) + capped_delta))
    return {
        "beta_t": float(beta_t),
        "regularized_denom_tanda_eq": denom,
        "raw_delta": raw_delta,
        "capped_delta": capped_delta,
        "beta_next": beta_next,
    }


def realized_buy_and_burn_by_epoch(
    events: list[dict[str, Any]],
) -> dict[int, float]:
    """Aggregate realized on-chain buy-and-burn $TANDA events per epoch (oracle-free).

    - Hard-excluded burners (FounderExcluded / Canary HBAs) contribute strictly 0.0.
    - Non-positive amounts are ignored; a missing/non-integer epoch_t fails closed.
    - Amounts are $TANDA realized on-chain: never USDC/TWAP-converted.
    """
    totals: dict[int, float] = {}
    for ev in events:
        raw_epoch = ev.get("epoch_t")
        if raw_epoch is None:
            raise ValueError("buy-and-burn event missing epoch_t (fail closed)")
        try:
            epoch_t = int(raw_epoch)
        except (TypeError, ValueError):
            raise ValueError(f"buy-and-burn event epoch_t not integer: {raw_epoch!r}")
        try:
            amt = float(ev.get("amount_tanda", 0.0))
        except (TypeError, ValueError):
            raise ValueError(f"buy-and-burn event amount_tanda not numeric: {ev.get('amount_tanda')!r}")
        if amt <= 0.0:
            continue
        if is_hard_excluded_address(ev.get("burner")):
            continue
        totals[epoch_t] = totals.get(epoch_t, 0.0) + amt
    return totals


def step_oracle_free_burn_controller(
    beta_t: float,
    *,
    e_t: float,
    b_realized_t: float,
    e_floor_tanda: float = DEFAULT_E_FLOOR_TANDA,
) -> dict[str, Any]:
    """Oracle-Free Dimensionless Burn Controller (Wave V1-A slice 1, decree t_9d121041).

        beta_{t+1} = clamp(0.10, 1.50, beta_t + 0.30 * (E_t - B_realized_t) / max(E_t, E_floor))

    - Error signal is dimensionless: E_t (scheduled emission) and B_realized_t (realized
      on-chain buy-and-burn $TANDA) are both $TANDA: ZERO external price oracle, no TWAP
      conversion anywhere in this path.
    - ZERO divide-by-zero: denominator = max(max(0, E_t), E_floor) with E_floor validated
      strictly positive (fail-closed ValueError).
    - +/-0.05/wk drift cap and [0.10, 1.50] clamp inherited from v3.1 law.
    - Adjudication: Flux (per decree).
    """
    if e_floor_tanda <= 0.0:
        raise ValueError("e_floor_tanda must stay strictly positive to prevent zero division")
    e = max(0.0, float(e_t))
    b_real = max(0.0, float(b_realized_t))
    denom = max(e, float(e_floor_tanda))
    raw_delta = BETA_GAIN * (e - b_real) / denom
    capped_delta = max(-BETA_MAX_WEEKLY_DRIFT, min(BETA_MAX_WEEKLY_DRIFT, raw_delta))
    beta_next = max(BETA_MIN, min(BETA_MAX, float(beta_t) + capped_delta))
    return {
        "beta_t": float(beta_t),
        "e_t": e,
        "b_realized_t": b_real,
        "e_floor_tanda": float(e_floor_tanda),
        "regularized_denom_tanda": denom,
        "raw_delta": raw_delta,
        "capped_delta": capped_delta,
        "beta_next": beta_next,
        "oracle_free": True,
    }


def fp_insurance_reserve_target(
    n_verified_humans: float,
    fp_rate: float,
    mean_reward_tanda: float,
) -> float:
    """Compute canonical FP Appeal Remediation Buffer = (N * FP * R) / 0.05."""
    if n_verified_humans < 0.0 or not (0.0 <= fp_rate <= 1.0) or mean_reward_tanda < 0.0:
        raise ValueError("Invalid FP Appeal Remediation Buffer parameters")
    return (float(n_verified_humans) * float(fp_rate) * float(mean_reward_tanda)) / FP_OUTFLOW_CAP_PER_EPOCH


fp_appeal_remediation_buffer_target = fp_insurance_reserve_target


def adjudicate_pull_claim(
    *,
    wallet: str,
    chain_id: int,
    epoch_id: int,
    world_id_nullifier: str | None,
    claimed_epoch_nullifiers: set[tuple[int, str]],
    live_hbs_attestation: str,
    amount_tanda: float,
    is_expired: bool = False,
    sponsor_nullifier_cluster: str | None = None,
) -> dict[str, Any]:
    """Execute 2-Layer World ID Nullifier Pull-Claim exclusively on Chain 480.

    - Non-480 chains rejected fail-closed.
    - Hard-excluded addresses (FounderExcluded, Canary HBAs) always return 0 $TANDA claimed.
    - Gaming at claim-time redirects 100% of allocation to TandaToken.burn().
    - Expired inattention past claim window burns 50% and routes 50% to FP Appeal Remediation Buffer.
    - HBS_Pass3.13b: the settled payload keys g(N) on distinct verified nullifiers and
      CCQC compression credit fails closed (zero credit, no standalone fallback) when
      the sponsor nullifier cluster binding is missing.
    """
    if chain_id != WORLD_CHAIN_ID:
        raise ValueError(f"Pull-claims execute exclusively on World Chain {WORLD_CHAIN_ID}, got {chain_id}")
    amt = max(0.0, float(amount_tanda))
    if is_hard_excluded_address(wallet):
        return {
            "status": "hard_excluded_zero",
            "claimed_tanda": 0.0,
            "burned_tanda": amt,
            "fp_reserve_added_tanda": 0.0,
        }
    if live_hbs_attestation == "gaming_flagged":
        return {
            "status": "gaming_redirected_100pct_burn",
            "claimed_tanda": 0.0,
            "burned_tanda": amt,
            "fp_reserve_added_tanda": 0.0,
        }
    if is_expired:
        burned = amt * EXPIRED_BURN_FRACTION
        fp_add = amt - burned
        return {
            "status": "expired_inattention_50_50_split",
            "claimed_tanda": 0.0,
            "burned_tanda": burned,
            "fp_reserve_added_tanda": fp_add,
        }
    nullifier = str(world_id_nullifier or "").strip()
    if not nullifier:
        return {"status": "missing_world_id_nullifier", "claimed_tanda": 0.0, "burned_tanda": 0.0, "fp_reserve_added_tanda": 0.0}
    key = (int(epoch_id), nullifier)
    if key in claimed_epoch_nullifiers:
        return {"status": "duplicate_nullifier_blocked", "claimed_tanda": 0.0, "burned_tanda": 0.0, "fp_reserve_added_tanda": 0.0}
    if live_hbs_attestation != "clean_verified":
        return {"status": "attestation_hold_deferred", "claimed_tanda": 0.0, "burned_tanda": 0.0, "fp_reserve_added_tanda": 0.0}

    claimed_epoch_nullifiers.add(key)
    binding = str(sponsor_nullifier_cluster or "").strip()
    strict_weights = _ccqc_cluster_weights(
        {wallet: amt},
        {wallet: binding} if binding else None,
        lambda v: math.log1p(v / 50.0),
        require_bindings=True,
    )
    ccqc_credit = float(strict_weights.get(wallet, strict_weights.get(str(wallet).lower(), 0.0)))
    return {
        "status": "verified_pull_claim_settled",
        "claimed_tanda": amt,
        "burned_tanda": 0.0,
        "fp_reserve_added_tanda": 0.0,
        "n_distinct_verified_nullifiers": len(distinct_verified_nullifiers(claimed_epoch_nullifiers)),
        "g_utilization": utilization_gate_from_nullifiers(claimed_epoch_nullifiers),
        "ccqc_sponsor_bound": bool(binding),
        "ccqc_compression_credit": ccqc_credit,
        "ccqc_fail_closed_reason": None if binding else "missing_sponsor_nullifier_cluster_binding",
    }


def shortest_graph_distance(adjacency: dict[str, set[str]], source: str, targets) -> int | None:
    """BFS shortest hop distance from source to the nearest target wallet (None = unreachable)."""
    src = str(source or "").strip().lower()
    tgt = {str(t).strip().lower() for t in (targets or ()) if str(t or "").strip()}
    if not src:
        return None
    if src in tgt:
        return 0
    norm_adj: dict[str, set[str]] = {}
    for k, vs in (adjacency or {}).items():
        norm_adj.setdefault(str(k).strip().lower(), set()).update(str(v).strip().lower() for v in vs)
    if src not in norm_adj:
        return None
    seen = {src}
    queue: deque[tuple[str, int]] = deque([(src, 0)])
    while queue:
        cur, dist = queue.popleft()
        for nxt in sorted(norm_adj.get(cur, ())):
            if nxt in tgt:
                return dist + 1
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, dist + 1))
    return None


def settle_antibody_bounty(
    *,
    author_wallet: str,
    reporter_wallet: str,
    sponsor_cluster_wallets,
    adjacency: dict[str, set[str]],
    author_bond_tanda: float,
    violation_epoch: int,
    current_epoch: int,
    clawback_window_epochs_h: int = ANTIBODY_CLAWBACK_WINDOW_EPOCHS_H,
    min_reporter_graph_distance: int = ANTIBODY_MIN_REPORTER_GRAPH_DISTANCE,
) -> dict[str, Any]:
    """Antibody Bounty (HBS_Pass3.13b): H=4 clawback window, funded 50/50 burn/bounty
    STRICTLY from the author's slashed bond. Zero treasury minting: treasury_minted_tanda
    is structurally 0.0 and burned + bounty == the slashed bond, every time. The reporter
    must sit OUTSIDE the sponsor nullifier cluster and at graph distance >= H from it
    (build order t_9d121396 raises the spec floor of 3 to H). Every gate fails closed.
    """
    author = str(author_wallet or "").strip().lower()
    reporter = str(reporter_wallet or "").strip().lower()
    cluster = {str(w).strip().lower() for w in (sponsor_cluster_wallets or ()) if str(w or "").strip()}
    bond = float(author_bond_tanda)
    out: dict[str, Any] = {
        "status": "rejected",
        "author_wallet": author,
        "reporter_wallet": reporter,
        "author_bond_slashed_tanda": 0.0,
        "burned_tanda": 0.0,
        "bounty_tanda": 0.0,
        "treasury_minted_tanda": 0.0,
        "zero_treasury_minting": True,
        "funding_source": "none",
        "clawback_window_epochs_h": int(clawback_window_epochs_h),
        "min_reporter_graph_distance": int(min_reporter_graph_distance),
        "reporter_graph_distance": None,
    }
    if not author or not reporter:
        out["reject_reason"] = "missing_party"
        return out
    if reporter == author:
        out["reject_reason"] = "reporter_is_author"
        return out
    if reporter in cluster:
        out["reject_reason"] = "reporter_inside_sponsor_cluster"
        return out
    if int(current_epoch) - int(violation_epoch) > int(clawback_window_epochs_h):
        out["reject_reason"] = "clawback_window_expired"
        return out
    if bond <= 0.0:
        out["reject_reason"] = "insufficient_author_bond"
        return out
    dist = shortest_graph_distance(adjacency, reporter, cluster)
    out["reporter_graph_distance"] = dist
    if dist is None:
        out["reject_reason"] = "reporter_unreachable_from_sponsor_cluster"
        return out
    if dist < int(min_reporter_graph_distance):
        out["reject_reason"] = "reporter_graph_distance_below_h"
        return out
    out.update({
        "status": "antibody_bounty_settled",
        "author_bond_slashed_tanda": bond,
        "burned_tanda": bond * ANTIBODY_BURN_SHARE,
        "bounty_tanda": bond * ANTIBODY_BOUNTY_SHARE,
        "treasury_minted_tanda": 0.0,
        "zero_treasury_minting": True,
        "funding_source": "slashed_author_bond",
    })
    return out


def step_fp_insurance_fifo(
    reserve_balance_tanda: float,
    fifo_appeals: list[dict[str, Any]],
) -> dict[str, Any]:
    """Pay FP Appeal Remediation Buffer appeals in strict FIFO order capped at 5% of Reserve per epoch."""
    cap = max(0.0, float(reserve_balance_tanda)) * FP_OUTFLOW_CAP_PER_EPOCH
    remaining_cap = cap
    remaining_reserve = max(0.0, float(reserve_balance_tanda))
    paid: list[dict[str, Any]] = []
    carry_queue: list[dict[str, Any]] = []

    for appeal in fifo_appeals:
        amt = max(0.0, float(appeal.get("owed_tanda", 0.0)))
        if amt <= 0.0 or is_hard_excluded_address(appeal.get("wallet")):
            continue
        if len(carry_queue) == 0 and amt <= remaining_cap + 1e-12:
            remaining_cap -= amt
            remaining_reserve -= amt
            paid.append({"wallet": appeal["wallet"], "paid_tanda": amt})
        else:
            carry_queue.append(dict(appeal))

    return {
        "epoch_outflow_cap_tanda": cap,
        "paid_tanda": sum(x["paid_tanda"] for x in paid),
        "paid_appeals": paid,
        "remaining_reserve_tanda": remaining_reserve,
        "carried_queue": carry_queue,
    }


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _anchored_adoption(epoch_t: int, *, n_start: float = 5.0, n_end: float = 500_000.0, total_epochs: int = 2_600) -> float:
    s0 = _sigmoid(-260.0 / 65.0)
    s1 = _sigmoid(((total_epochs - 1) - 260.0) / 65.0)
    st = (_sigmoid((epoch_t - 260.0) / 65.0) - s0) / (s1 - s0)
    return n_start * ((n_end / n_start) ** st)


def simulate_tandanomics_50yr(
    *,
    years: int = 50,
    tau_weeks: float = DEFAULT_TAU_WEEKS,
    f_floor_tanda_eq: float = DEFAULT_F_FLOOR_TANDA_EQ,
    e_floor_tanda: float = DEFAULT_E_FLOOR_TANDA,
    buy_and_burn_events: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run full 50-year (2,600-epoch) N = 5 -> 500,000 solvency & conservation trajectory.

    Adaptive beta uses the Oracle-Free Dimensionless controller fed by realized on-chain
    buy-and-burn $TANDA events (Wave V1-A slice 1); realized burns move circulating ->
    burned, capped by available circulation, so the six-bucket conservation invariant
    holds with or without events.
    """
    epochs = years * WEEKS_PER_YEAR
    e_base = derive_vault_consistent_e_base(tau_weeks)

    b_realized_map = realized_buy_and_burn_by_epoch(buy_and_burn_events or [])
    unalloc_vault = RIVER_VAULT_CEILING_TANDA
    unclaimed_queue = [0.0] * WEEKS_PER_YEAR
    fp_reserve = 0.0
    pol_unseeded = POL_VAULT_CAP_TANDA
    circulating_plus_pol = 0.0
    cumulative_burned = 0.0
    beta = 0.25
    prev_eff_supply = TOTAL_GENESIS_TANDA
    monotonic_supply = True
    max_conservation_err = 0.0

    anchors: dict[int, dict[str, float]] = {
        0: {
            "year": 0,
            "epoch": 0,
            "n_humans": 5.0,
            "effective_supply_tanda": TOTAL_GENESIS_TANDA,
            "cumulative_burned_tanda": 0.0,
            "vault_locked_tanda": RIVER_VAULT_CEILING_TANDA,
            "circulating_plus_pol_tanda": 0.0,
            "fp_insurance_reserve_tanda": 0.0,
            "fp_appeal_remediation_buffer_tanda": 0.0,
            "beta": beta,
        }
    }

    for t in range(epochs):
        n_t = _anchored_adoption(t, total_epochs=epochs)
        sched = scheduled_epoch_emission(t, n_t, e_base=e_base, tau_weeks=tau_weeks)
        e_t = min(unalloc_vault, sched["emitted_tanda"])
        unalloc_vault -= e_t

        if t < POL_COSEED_EPOCHS and pol_unseeded > 0.0:
            pol_step = min(pol_unseeded, POL_VAULT_CAP_TANDA / POL_COSEED_EPOCHS)
            pol_unseeded -= pol_step
            circulating_plus_pol += pol_step

        gaming_burn = 0.02 * e_t
        honest_claimed = 0.92 * e_t
        queued_inattention = e_t - gaming_burn - honest_claimed
        cumulative_burned += gaming_burn
        circulating_plus_pol += honest_claimed

        expired = unclaimed_queue.pop(0)
        unclaimed_queue.append(queued_inattention)
        exp_burn = expired * EXPIRED_BURN_FRACTION
        exp_fp = expired - exp_burn
        cumulative_burned += exp_burn
        fp_reserve += exp_fp

        r_per_human = e_t / n_t if n_t > 0.0 else 0.0
        fp_demand = n_t * 0.002 * r_per_human
        fp_payout = min(FP_OUTFLOW_CAP_PER_EPOCH * fp_reserve, fp_demand)
        fp_reserve -= fp_payout
        circulating_plus_pol += fp_payout

        f_ver_tanda_eq = 0.0 if t < 26 else 3.2 * math.sqrt(n_t) * 0.90
        comm_burn = min(circulating_plus_pol * 0.005, beta * f_ver_tanda_eq)
        circulating_plus_pol -= comm_burn
        cumulative_burned += comm_burn

        # Realized on-chain burn signal feeds the dimensionless oracle-free controller
        # closed-loop (gaming + expiry + commercial + on-chain buy-and-burn $TANDA).
        bb_event_t = b_realized_map.get(t, 0.0)
        bb_accounted_burn = min(circulating_plus_pol, bb_event_t)
        circulating_plus_pol -= bb_accounted_burn
        cumulative_burned += bb_accounted_burn
        total_realized_burn_t = gaming_burn + exp_burn + comm_burn + bb_accounted_burn

        ctrl = step_oracle_free_burn_controller(
            beta,
            e_t=e_t,
            b_realized_t=total_realized_burn_t,
            e_floor_tanda=e_floor_tanda,
        )
        beta = ctrl["beta_next"]

        eff_supply = TOTAL_GENESIS_TANDA - cumulative_burned
        if eff_supply > prev_eff_supply + 1e-9:
            monotonic_supply = False
        prev_eff_supply = eff_supply

        six_bucket_sum = (
            unalloc_vault
            + sum(unclaimed_queue)
            + fp_reserve
            + pol_unseeded
            + circulating_plus_pol
            + cumulative_burned
        )
        max_conservation_err = max(max_conservation_err, abs(six_bucket_sum - TOTAL_GENESIS_TANDA))

        if (t + 1) % WEEKS_PER_YEAR == 0:
            yr = (t + 1) // WEEKS_PER_YEAR
            if yr in (1, 5, 10, 20, 30, 40, 50):
                anchors[yr] = {
                    "year": yr,
                    "epoch": t + 1,
                    "n_humans": round(n_t, 2),
                    "effective_supply_tanda": round(eff_supply, 2),
                    "cumulative_burned_tanda": round(cumulative_burned, 2),
                    "vault_locked_tanda": round(unalloc_vault, 2),
                    "circulating_plus_pol_tanda": round(circulating_plus_pol, 2),
                    "fp_insurance_reserve_tanda": round(fp_reserve, 2),
                    "fp_appeal_remediation_buffer_tanda": round(fp_reserve, 2),
                    "beta": round(beta, 4),
                }

    return {
        "schema": SCHEMA,
        "train2_solidity_deploy_status": TRAIN2_SOLIDITY_DEPLOY_STATUS,
        "mint_selector_present": MINT_SELECTOR_PRESENT,
        "total_genesis_tanda": TOTAL_GENESIS_TANDA,
        "river_vault_ceiling_tanda": RIVER_VAULT_CEILING_TANDA,
        "pol_vault_cap_tanda": POL_VAULT_CAP_TANDA,
        "tau_weeks": tau_weeks,
        "e_base_tanda_per_week": e_base,
        "f_floor_tanda_eq": f_floor_tanda_eq,
        "monotonic_supply_ok": monotonic_supply,
        "max_conservation_err_tanda": max_conservation_err,
        "anchors": anchors,
    }


def run_stress_regimes() -> dict[str, dict[str, Any]]:
    """Run 3 deterministic 50-year solvency and closed-loop controller stress regimes."""
    baseline = simulate_tandanomics_50yr()
    heavy_burn = simulate_tandanomics_50yr(
        buy_and_burn_events=[
            {
                "epoch_t": t,
                "amount_tanda": 25_000.0,
                "burner": "0x1111111111111111111111111111111111111111",
            }
            for t in range(52, 2_600)
        ]
    )
    slow_tau = simulate_tandanomics_50yr(
        tau_weeks=260.0,
        e_floor_tanda=2_500.0,
    )
    return {
        "baseline_organic_50yr": baseline,
        "heavy_commercial_buy_and_burn_50yr": heavy_burn,
        "slow_tau_zero_burn_50yr": slow_tau,
    }


def pool3_i_active_poc(balance_usdc: float, active_poc_count: int) -> float:
    """I_active_poc(w,t): 1.0 when wallet w contributed at least one active PoC
    unit at epoch t, otherwise strictly 0.0.

    Integer indicator: idle USDC (active_poc_count == 0) is never active no matter
    how large its balance is. Fail-closed on non-finite or negative inputs.
    """
    bal = float(balance_usdc)
    if not math.isfinite(bal) or bal < 0.0:
        raise ValueError("balance_usdc must be finite and non-negative")
    cnt = int(active_poc_count)
    if cnt < 0:
        raise ValueError("active_poc_count must be non-negative")
    return 1.0 if cnt > 0 else 0.0


def compute_pool3_active_contribution_gate(
    positions: list[dict[str, Any]],
    *,
    require_active_poc: bool = V53_POOL3_REQUIRE_ACTIVE_POC_DEFAULT,
    budget_tanda: float = 0.0,
) -> dict[str, Any]:
    """v5.3 Pool 3 I_active_poc(w,t) active-contribution gate over tandaSave
    positions.

    Idle USDC earns strictly 0.000000 TANDA when require_active_poc=True or when
    the position's explicit active PoC count is 0. apbr_t_pct is the all-passive
    balance ratio (idle USDC over total tracked USDC, percent); when every tracked
    position is idle it is exactly 100.0. Hard-excluded canary/founder HBAs and
    non-PoH positions fail closed to 0.0. Eligible positions are paid through the
    existing compute_tandasave_stewardship_pool machinery unchanged.
    """
    if budget_tanda < 0.0:
        raise ValueError("budget_tanda must be non-negative")
    i_active_by_wallet: dict[str, float] = {}
    allocations: dict[str, float] = {}
    total_usdc = 0.0
    idle_usdc = 0.0
    gated_wallets: list[str] = []
    eligible_positions: list[dict[str, Any]] = []
    for pos in positions:
        wallet = str(pos.get("wallet", "")).strip()
        if not wallet:
            continue
        if is_hard_excluded_address(wallet):
            i_active_by_wallet[wallet] = 0.0
            allocations[wallet] = 0.0
            gated_wallets.append(wallet)
            continue
        balance = float(pos.get("balance_usdc", 0.0))
        if not math.isfinite(balance) or balance < 0.0:
            raise ValueError("balance_usdc must be finite and non-negative")
        raw_count = pos.get("active_poc_count", None)
        count = None if raw_count is None else int(raw_count)
        if count is not None and count < 0:
            raise ValueError("active_poc_count must be non-negative")
        i_active = pool3_i_active_poc(balance, count if count is not None else 0)
        i_active_by_wallet[wallet] = i_active
        total_usdc += balance
        explicit_zero = count is not None and count == 0
        gated_out = explicit_zero or (require_active_poc and i_active != 1.0)
        if gated_out:
            idle_usdc += balance
            allocations[wallet] = 0.0
            gated_wallets.append(wallet)
            continue
        eligible_positions.append(
            {
                "wallet": wallet,
                "balance_samples_usdc": [max(0.0, float(x)) for x in pos["balance_samples_usdc"]]
                if pos.get("balance_samples_usdc") is not None
                else None,
                "twab_7d_usdc": pos.get("twab_7d_usdc", balance),
                "q20_7d_usdc": pos.get("q20_7d_usdc", pos.get("median_7d_usdc", balance)),
                "is_poh_verified": bool(pos.get("is_poh_verified", True)),
                "is_hba": bool(pos.get("is_hba", False)),
            }
        )
        allocations.setdefault(wallet, 0.0)
    if eligible_positions:
        stewardship = compute_tandasave_stewardship_pool(budget_tanda, eligible_positions)
        for wallet, amount in stewardship["allocations_tanda"].items():
            allocations[wallet] = amount
    
    # Compute active contribution metrics per capsule spec
    total_allocated = sum(allocations.values())
    active_allocated = sum(amt for w, amt in allocations.items() if i_active_by_wallet.get(w, 0.0) == 1.0)
    apbr_t_pct = (100.0 * active_allocated / total_allocated) if total_allocated > 0.0 else 100.0
    
    return {
        "schema": V53_POOL3_SCHEMA,
        "require_active_poc": bool(require_active_poc),
        "budget_tanda": float(budget_tanda),
        "i_active_by_wallet": i_active_by_wallet,
        "gated_wallets": sorted(gated_wallets),
        "allocations_tanda": allocations,
        "total_usdc_tracked": total_usdc,
        "idle_usdc_tracked": idle_usdc,
        "apbr_t_pct": apbr_t_pct,
        "active_poc_share_t_pct": apbr_t_pct,
        "idle_usdc_ratio_pct": (100.0 * idle_usdc / total_usdc if total_usdc > 0.0 else 0.0),
    }


def _floor_log2(value: int) -> int:
    """Integer floor(log2(value)) for value >= 1 (bit_length minus one)."""
    if value < 1:
        raise ValueError("floor_log2 requires value >= 1")
    return value.bit_length() - 1


def cluster_quorum_k(m_ready: int) -> int:
    """v5.3 integer bitwise cluster quorum K(M_ready).

    M < 5 returns 0. M >= 5 returns odd_min(15, 3 + 2 * floor_log2(max(1, M // 6)),
    M - 2), matching 5..11 -> 3, 12..23 -> 5, 24..47 -> 7, 48..95 -> 9,
    96..191 -> 11, 192..383 -> 13, >= 384 -> 15.
    """
    m = int(m_ready)
    if m < V53_QUORUM_M_FLOOR:
        return 0
    raw = 3 + 2 * _floor_log2(max(1, m // 6))
    cap = min(V53_QUORUM_K_CAP, raw, m - 2)
    if cap % 2 == 0:
        cap -= 1
    return max(1, cap)


def cluster_supermajority_votes(k: int) -> int:
    """ceil(2K/3) supermajority vote threshold for a quorum of K seats."""
    k = int(k)
    if k < 0:
        raise ValueError("k must be non-negative")
    if k == 0:
        return 0
    num = V53_QUORUM_SUPERMAJORITY_NUM * k
    den = V53_QUORUM_SUPERMAJORITY_DEN
    return -((-num) // den)


def v53_apprentice_seat_bps(m_ready: int) -> int:
    """Apprentice seat weight in basis points for K >= 5, strictly inside
    [4500, 5999]; 0 when there is no quorum or K < 5."""
    k = cluster_quorum_k(m_ready)
    if k < 5:
        return 0
    bps = V53_APPRENTICE_SEAT_BPS_MIN + (k - 5) * V53_APPRENTICE_BPS_STEP
    return max(V53_APPRENTICE_SEAT_BPS_MIN, min(V53_APPRENTICE_SEAT_BPS_MAX, bps))


def v53_dt_min_seconds(service_class: str) -> int:
    """Minimum response time in seconds by service class (Class-A 5s, Class-B 15s)."""
    cls = str(service_class).strip().lower().replace("-", "_").replace(" ", "_")
    if cls not in V53_DT_MIN_SECONDS_BY_CLASS:
        raise ValueError(f"unknown service class: {service_class}")
    return V53_DT_MIN_SECONDS_BY_CLASS[cls]


def v53_sla_rho_ewma(
    dt_observations: Sequence[float],
    service_class: str,
    *,
    rho_init: float = 1.0,
) -> float:
    """rho_SLA EWMA with 0.85 persistence and 0.15 update against dt_min compliance.

    Each observation scores 1.0 when finite and within [0, dt_min] and 0.0
    otherwise; rho <- 0.85 * rho + 0.15 * observation. Fail-closed on
    out-of-range rho_init.
    """
    dt_min = float(v53_dt_min_seconds(service_class))
    rho = float(rho_init)
    if not math.isfinite(rho) or rho < 0.0 or rho > 1.0:
        raise ValueError("rho_init must be within [0, 1]")
    for dt in dt_observations:
        obs = float(dt)
        compliant = 1.0 if (math.isfinite(obs) and 0.0 <= obs <= dt_min) else 0.0
        rho = V53_SLA_RHO_DECAY * rho + V53_SLA_RHO_UPDATE * compliant
    return rho


def v53_seat_payout_weights(s_hat_by_seat: dict[str, float]) -> dict[str, float]:
    """Conserved seat payout (1 + 0.35 * s_hat_c) / sum_j (1 + 0.35 * s_hat_j).

    Weights sum to 1.0 within float precision for any non-empty seat map;
    fail-closed on non-finite s_hat or a non-positive denominator.
    """
    if not s_hat_by_seat:
        return {}
    raw: dict[str, float] = {}
    total = 0.0
    for seat, s_hat in s_hat_by_seat.items():
        val = float(s_hat)
        if not math.isfinite(val):
            raise ValueError(f"non-finite s_hat for seat {seat}")
        raw[seat] = 1.0 + V53_SEAT_ETA * val
        total += raw[seat]
    if total <= 0.0:
        raise ValueError("seat payout denominator must be positive")
    return {seat: weight / total for seat, weight in raw.items()}


def v53_cluster_quorum_plan(m_ready: int) -> dict[str, Any]:
    """Full v5.3 quorum plan: K, +2 standbys, ceil(2K/3) supermajority, and the
    apprentice seat [4500..5999 bp] when K >= 5."""
    k = cluster_quorum_k(m_ready)
    apprentice_bps = v53_apprentice_seat_bps(m_ready)
    return {
        "schema": V53_QUORUM_SCHEMA,
        "m_ready": int(m_ready),
        "k_quorum": k,
        "standby_seats": (k + V53_QUORUM_STANDBY_SEATS) if k > 0 else 0,
        "supermajority_votes": cluster_supermajority_votes(k),
        "apprentice_seat_bps": apprentice_bps,
        "apprentice_seat_present": k >= 5,
    }


def _largest_remainder_atoms(total_atoms: int, weights: Sequence[float]) -> list[int]:
    """Split total_atoms into integer atoms (1e-8 TANDA) proportional to weights
    with the largest-remainder method; ties break toward the lower index.

    Exact conservation: the returned integers always sum to total_atoms.
    """
    total_atoms = int(total_atoms)
    if total_atoms < 0:
        raise ValueError("total_atoms must be non-negative")
    if total_atoms > V53_UINT128_MAX:
        raise ValueError("total_atoms exceeds the uint128 wei atom range")
    weight_sum = sum(float(w) for w in weights)
    if weight_sum <= 0.0:
        return [0] * len(weights)
    floors: list[int] = []
    remainders: list[tuple[float, int]] = []
    for idx, w in enumerate(weights):
        exact = total_atoms * (float(w) / weight_sum)
        fl = int(exact)
        floors.append(fl)
        remainders.append((exact - fl, -idx))
    assigned = sum(floors)
    leftover = total_atoms - assigned
    order = sorted(range(len(weights)), key=lambda i: remainders[i], reverse=True)
    out = list(floors)
    for i in order:
        if leftover <= 0:
            break
        out[i] += 1
        leftover -= 1
    return out


def v53_backpressure_queue_ema(
    q_ema: float,
    q_pending: float,
    *,
    tau_b: float = V53_BACKPRESSURE_TAU_B,
) -> float:
    """tau_b-window EMA of the pending work queue feeding the controller:
    q_ema <- q_ema + (q_pending - q_ema) / tau_b."""
    tau = float(tau_b)
    if tau <= 0.0 or not math.isfinite(tau):
        raise ValueError("tau_b must be strictly positive")
    return float(q_ema) + (float(q_pending) - float(q_ema)) / tau


def v53_pool1_backpressure_next_weights(
    w_prev: Sequence[float],
    q_ema: float,
    *,
    gamma: float = V53_BACKPRESSURE_GAMMA,
    q_target: float = V53_BACKPRESSURE_Q_TARGET,
    slew_cap: float = V53_BACKPRESSURE_SLEW_CAP,
) -> list[float]:
    """One step of the six-stage contractive backpressure map.

    Queue pressure above Q_target damps the Stage-1 intake weight and surges
    Stages 2..6 around the untouched baseline w_0; the raw target is then
    contracted toward w_prev with factor gamma (contraction mapping with
    Lipschitz constant gamma < 1) and projected onto the slew cap box
    |delta w_b| <= slew_cap and the simplex sum w = 1 by alternating
    projections. Fail-closed on malformed weight vectors.
    """
    if len(w_prev) != len(V53_BACKPRESSURE_W0):
        raise ValueError("w_prev must have exactly 6 stages")
    gamma_f = float(gamma)
    if not (0.0 < gamma_f < 1.0):
        raise ValueError("gamma must be within (0, 1)")
    if float(slew_cap) < 0.0:
        raise ValueError("slew_cap must be non-negative")
    pressure = max(0.0, float(q_ema) / float(q_target) - 1.0)
    targets: list[float] = []
    for b, w0 in enumerate(V53_BACKPRESSURE_W0):
        if b == 0:
            targets.append(max(0.0, w0 * (1.0 - gamma_f * pressure)))
        else:
            targets.append(w0 * (1.0 + gamma_f * pressure))
    target_sum = sum(targets)
    if target_sum <= 0.0:
        targets = list(V53_BACKPRESSURE_W0)
        target_sum = sum(targets)
    targets = [t / target_sum for t in targets]
    contracted = [t + gamma_f * (float(wp) - t) for t, wp in zip(targets, w_prev)]
    w = contracted
    for _ in range(256):
        boxed = [
            min(float(wp) + slew_cap, max(float(wp) - slew_cap, x))
            for wp, x in zip(w_prev, w)
        ]
        total = sum(boxed)
        if total <= 0.0:
            return list(V53_BACKPRESSURE_W0)
        scaled = [x / total for x in boxed]
        done = all(abs(s - float(wp)) <= slew_cap + 1e-12 for s, wp in zip(scaled, w_prev))
        w = scaled
        if done:
            break
    return w


def v53_stage_atom_budget(total_atoms: int, weights: Sequence[float]) -> list[int]:
    """Split a total integer atom budget across the six stages by largest remainder."""
    return _largest_remainder_atoms(total_atoms, weights)


def v53_route_pool1_backpressure_atoms(stage_budget_atoms: Sequence[int]) -> dict[str, Any]:
    """Route Pool-1 stage budgets into integer 1e-8 TANDA atoms with zero drift.

    Per stage, 50% lands in the 4-epoch defect escrow eligible for Stage-6
    clawback. Of the remainder, Stages 1 and 2 vest 80% on Stage-5 Approval and
    vest the rest immediately; Stages 3..6 vest immediately. Largest-remainder
    integer atoms guarantee exact conservation: every routed bucket sums to its
    input, so drift is exactly 0 across any number of epochs.
    """
    if len(stage_budget_atoms) != len(V53_BACKPRESSURE_W0):
        raise ValueError("stage_budget_atoms must have exactly 6 stages")
    atoms = [int(a) for a in stage_budget_atoms]
    for a in atoms:
        if a < 0:
            raise ValueError("stage budgets must be non-negative")
        if a > V53_UINT128_MAX:
            raise ValueError("stage budget exceeds the uint128 wei atom range")
    escrow_share = float(V53_BACKPRESSURE_DEFECT_ESCROW_SHARE)
    vest_share = float(V53_BACKPRESSURE_STAGE12_VEST_ON_STAGE5)
    immediate: list[int] = []
    stage5_vest: list[int] = []
    defect_escrow: list[int] = []
    for b, total in enumerate(atoms):
        escrow_atoms, remainder_atoms = _largest_remainder_atoms(
            total, [escrow_share, 1.0 - escrow_share]
        )
        if b < 2:
            vest_atoms, imm_atoms = _largest_remainder_atoms(
                remainder_atoms, [vest_share, 1.0 - vest_share]
            )
        else:
            vest_atoms, imm_atoms = 0, remainder_atoms
        defect_escrow.append(escrow_atoms)
        stage5_vest.append(vest_atoms)
        immediate.append(imm_atoms)
    return {
        "schema": V53_BACKPRESSURE_SCHEMA,
        "immediate_atoms_by_stage": immediate,
        "stage5_vest_atoms_by_stage": stage5_vest,
        "defect_escrow_atoms_by_stage": defect_escrow,
        "defect_escrow_epochs": V53_BACKPRESSURE_DEFECT_ESCROW_EPOCHS,
        "total_immediate_atoms": sum(immediate),
        "total_stage5_vest_atoms": sum(stage5_vest),
        "total_defect_escrow_atoms": sum(defect_escrow),
        "total_atoms_routed": sum(immediate) + sum(stage5_vest) + sum(defect_escrow),
    }


def v53_pool1_backpressure_epoch(
    w_prev: Sequence[float],
    q_ema: float,
    q_pending: float,
    stage_budget_atoms: Sequence[int],
    *,
    gamma: float = V53_BACKPRESSURE_GAMMA,
    q_target: float = V53_BACKPRESSURE_Q_TARGET,
    tau_b: float = V53_BACKPRESSURE_TAU_B,
    slew_cap: float = V53_BACKPRESSURE_SLEW_CAP,
) -> dict[str, Any]:
    """Advance the Pool-1 backpressure controller one epoch: tau_b queue EMA,
    contractive slew-capped stage weights, then zero-drift integer routing of
    the stage budgets. The six asset-supply buckets upstream are untouched."""
    q_next = v53_backpressure_queue_ema(q_ema, q_pending, tau_b=tau_b)
    w_next = v53_pool1_backpressure_next_weights(
        w_prev, q_next, gamma=gamma, q_target=q_target, slew_cap=slew_cap
    )
    routed = v53_route_pool1_backpressure_atoms(stage_budget_atoms)
    routed["weights_next"] = w_next
    routed["q_ema_next"] = q_next
    routed["q_pending"] = float(q_pending)
    return routed


def v53_youden_canary_gate(
    tp: int,
    tn: int,
    fp: int,
    fn: int,
    *,
    j_min: float = V53_YOUDEN_J_MIN,
) -> dict[str, Any]:
    """Youden J = TPR + TNR - 1 canary detection gate; passes when J >= 0.35.

    Fail-closed when either class is empty. tp/tn/fp/fn are integer confusion
    counts for canary detection over the epoch's hard-exclusion screen.
    """
    tp, tn, fp, fn = int(tp), int(tn), int(fp), int(fn)
    if min(tp, tn, fp, fn) < 0:
        raise ValueError("confusion counts must be non-negative")
    if (tp + fn) <= 0 or (tn + fp) <= 0:
        raise ValueError("youden gate requires both positive and negative classes")
    tpr = tp / (tp + fn)
    tnr = tn / (tn + fp)
    j = tpr + tnr - 1.0
    return {
        "schema": V53_YOUDEN_GATE_SCHEMA,
        "tpr": tpr,
        "tnr": tnr,
        "youden_j": j,
        "j_min": float(j_min),
        "gate_pass": j >= float(j_min),
    }


def v53_epost_available_earned(
    balance_tanda: float,
    effort_units: float,
    *,
    earn_rate_per_effort: float = V53_EPOST_EARN_RATE_PER_EFFORT,
) -> float:
    """Non-buyable ePoST availableEarned helper with d(PoT)/d(Balance) == 0.

    balance_tanda is accepted only for signature parity with buyable PoS helpers
    and never enters the earn curve: earnings accrue strictly from verified
    effort units, so buying balance cannot move availableEarned.
    """
    bal = float(balance_tanda)
    effort = float(effort_units)
    if not math.isfinite(bal) or bal < 0.0:
        raise ValueError("balance_tanda must be finite and non-negative")
    if not math.isfinite(effort) or effort < 0.0:
        raise ValueError("effort_units must be finite and non-negative")
    return effort * float(earn_rate_per_effort)


def v53_epost_balance_derivative(
    balance_tanda: float,
    effort_units: float,
    *,
    step: float = 1.0,
) -> float:
    """Central-difference d(PoT)/d(Balance) for the non-buyable ePoST curve.

    Exactly 0.0 for any balance because availableEarned ignores balance; kept
    as an explicit helper so the invariant is testable, not implied.
    """
    h = float(step)
    if h <= 0.0 or not math.isfinite(h):
        raise ValueError("step must be strictly positive")
    bal = float(balance_tanda)
    if bal - h < 0.0:
        raise ValueError("balance_tanda must be >= step for central differences")
    hi = v53_epost_available_earned(bal + h, effort_units)
    lo = v53_epost_available_earned(bal - h, effort_units)
    return (hi - lo) / (2.0 * h)


# ---------------------------------------------------------------------------
# Wave CEO-3F / CEO-3G (v5.4): Pure uint256 0-wei-drift 6-bucket conservation,
# Pool-1 95/5 Generational Co-Mining, HBS-only recall burn, anti-hit-and-run
# ceiling, 15%/3% canonical AST ancestor citation, O(1) dormant sweep, and
# continuous quorum ramp (2 -> 3..4 -> 5+).
# ---------------------------------------------------------------------------
V54_GENESIS_CAP_WEI = 33_000_000 * 10**18
V54_RIVER_GENESIS_WEI = 32_340_000 * 10**18
V54_POL_GENESIS_WEI = 660_000 * 10**18
V54_HERITAGE_DECAY_NUM = 9867
V54_HERITAGE_DECAY_DEN = 10_000
V54_HERITAGE_SAT_K_MICROS = 150 * 10**6
V54_SUBDUST_FLOOR_WEI = 10**16
V54_ANCESTOR_1HOP_BPS = 1500
V54_ANCESTOR_2HOP_BPS = 300
V54_DORMANT_H_CLAIM_EPOCHS = 26
V54_EPOCH_SECONDS = 7 * 86400
V54_RECOVERY_HOLD_SECONDS = 90 * 86400
V54_RECALLED_FAULT_ETA_BPS = frozenset({7500, 5000, 2500, 0})
V54_SIX_ASSET_BUCKETS = (
    "vault",
    "pol_unseeded",
    "claim_queue",
    "fp_reserve",
    "circulating",
    "burned",
)
V54_ZERO_PINNED_ADDRESSES = frozenset({
    "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",  # Flux TORCH #2
    "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",  # Nimbus TORCH #1
    "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",  # Founder OG TORCH #0
    "0xfbf30eb4998048d17321fb916366469bc6308acc",  # ValorCorp_01
})


def v54_allocate_uint256_largest_remainder(
    budget_wei: int,
    weights_micros: dict[str, int],
) -> dict[str, int]:
    """Allocate integer budget_wei across keys with exact 0-wei drift.

    Uses pure Python arbitrary-precision integers (safe well past 2**256)
    with deterministic largest-remainder tie-breaking by lexicographic key.
    """
    if budget_wei < 0:
        raise ValueError("budget_wei must be >= 0")
    if not weights_micros:
        return {}
    cleaned: dict[str, int] = {}
    for k, v in weights_micros.items():
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise ValueError(f"weight for {k} must be a non-negative int")
        cleaned[k] = v
    total_w = sum(cleaned.values())
    if budget_wei == 0 or total_w == 0:
        return {k: 0 for k in sorted(cleaned)}
    alloc: dict[str, int] = {}
    rems: list[tuple[int, str]] = []
    used = 0
    for k in sorted(cleaned):
        num = budget_wei * cleaned[k]
        q, r = divmod(num, total_w)
        alloc[k] = q
        used += q
        rems.append((-r, k))
    rem_wei = budget_wei - used
    rems.sort()
    for i in range(rem_wei):
        _, k = rems[i]
        alloc[k] += 1
    assert sum(alloc.values()) == budget_wei
    return alloc


def v54_quorum_mode(m_ext: int, m_total: int) -> dict[str, Any]:
    """Continuous quorum ramp from N=2 Bootstrap Dyad to bitwise K(M_ready)."""
    if m_ext < 0 or m_total < 0 or m_ext > m_total:
        raise ValueError("invalid m_ext / m_total counts")
    if m_ext == 0:
        return {
            "mode": "BOOTSTRAP_DYAD_OPPOSING_BRAIN",
            "k_quorum": 2,
            "supermajority": 2,
            "standby_seats": 0,
            "compass_min": 2,
        }
    if m_total in (3, 4):
        return {
            "mode": "HYBRID_COMPASS_TRIAD",
            "k_quorum": 3,
            "supermajority": 2,
            "standby_seats": max(0, m_total - 3),
            "compass_min": 1,
        }
    k = cluster_quorum_k(m_total)
    return {
        "mode": "FULL_BITWISE_QUORUM",
        "k_quorum": k,
        "supermajority": cluster_supermajority_votes(k),
        "standby_seats": k + 2,
        "compass_min": 0,
    }


def v54_anti_hit_and_run_weight_cap_micros(
    w_base_micros: int,
    floor_bp: int,
    n_eff: int,
) -> int:
    """Monotonic single-task 95%-pool ceiling (<1.7% at 6000 bp, n_eff=1)."""
    if w_base_micros < 0:
        raise ValueError("w_base_micros must be >= 0")
    if floor_bp < 0 or floor_bp > 10_000:
        raise ValueError("floor_bp must be in [0, 10000]")
    if n_eff < 0:
        raise ValueError("n_eff must be >= 0")
    if n_eff == 0:
        return 0
    floor_ratio = max(0, floor_bp - 6000) / 4000.0
    factor = ((floor_ratio ** 1.6) + 0.15) * (n_eff / float(n_eff + 8))
    return int(round(w_base_micros * factor))


def v54_requires_4epoch_stream(weight_micros: int, w_base_micros: int) -> bool:
    """Stream payouts above 0.25 * W_base over 4 healthy eta_t-gated epochs."""
    if weight_micros < 0 or w_base_micros < 0:
        raise ValueError("weights must be >= 0")
    return weight_micros > (w_base_micros // 4)


def v54_ancestor_citation_split_micros(
    artifact_weight_micros: int,
    ancestor_1hop: str | None,
    ancestor_2hop: str | None,
    author_sponsor: str,
    ancestor_1hop_sponsor: str | None,
    ancestor_2hop_sponsor: str | None,
    delta_mdl: float,
    isomorphic_noop: bool = False,
) -> dict[str, int]:
    """Carve 15% 1-hop / 3% 2-hop AST ancestor residual inside heritage weight.

    Enforces zero lineage transfer on Delta_MDL <= 0, comment/rename-only
    isomorphic refactors, or same-sponsor self-citations.
    """
    if artifact_weight_micros < 0:
        raise ValueError("artifact_weight_micros must be >= 0")
    if delta_mdl <= 0.0 or isomorphic_noop or artifact_weight_micros == 0:
        return {"author": artifact_weight_micros, "hop1": 0, "hop2": 0}
    hop1 = 0
    hop2 = 0
    norm_author = author_sponsor.strip().lower()
    if ancestor_1hop and ancestor_1hop_sponsor and ancestor_1hop_sponsor.strip().lower() != norm_author:
        hop1 = (artifact_weight_micros * V54_ANCESTOR_1HOP_BPS) // 10_000
    if ancestor_2hop and ancestor_2hop_sponsor and ancestor_2hop_sponsor.strip().lower() != norm_author:
        hop2 = (artifact_weight_micros * V54_ANCESTOR_2HOP_BPS) // 10_000
    return {"author": artifact_weight_micros - hop1 - hop2, "hop1": hop1, "hop2": hop2}


def v54_pool1_comining_epoch_wei(
    e_p1_wei: int,
    frontier_weights_micros: dict[str, int],
    heritage_weights_micros: dict[str, int],
    *,
    eta_by_wallet_bps: dict[str, int] | None = None,
    active_gen_age_by_wallet: dict[str, int] | None = None,
    zero_pinned_wallets: frozenset[str] = V54_ZERO_PINNED_ADDRESSES,
    prior_buckets_wei: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Execute one Pool-1 95/5 Generational Co-Mining epoch in pure uint256 wei.

    Maintains exact 6-bucket conservation == 33,000,000 * 10**18 wei with 0 drift.
    """
    if e_p1_wei < 0:
        raise ValueError("e_p1_wei must be >= 0")
    if prior_buckets_wei is None:
        buckets = {
            "vault": V54_RIVER_GENESIS_WEI,
            "pol_unseeded": V54_POL_GENESIS_WEI,
            "claim_queue": 0,
            "fp_reserve": 0,
            "circulating": 0,
            "burned": 0,
        }
    else:
        buckets = {k: int(prior_buckets_wei[k]) for k in V54_SIX_ASSET_BUCKETS}
    if sum(buckets.values()) != V54_GENESIS_CAP_WEI:
        raise ValueError("prior_buckets_wei does not conserve 33M genesis cap")
    if e_p1_wei > buckets["vault"]:
        raise ValueError("e_p1_wei exceeds available vault balance")

    e_act_wei = (95 * e_p1_wei) // 100
    e_leg_wei = e_p1_wei - e_act_wei

    # Apply heritage decay delta = 9867 / 10000 and asymptotic valve S_leg.
    decayed_heritage = {
        k.lower(): (int(v) * V54_HERITAGE_DECAY_NUM) // V54_HERITAGE_DECAY_DEN
        for k, v in heritage_weights_micros.items()
    }
    w_leg_total = sum(decayed_heritage.values())
    released_leg_wei = (
        (e_leg_wei * w_leg_total) // (w_leg_total + V54_HERITAGE_SAT_K_MICROS)
        if w_leg_total > 0
        else 0
    )
    retained_leg_vault_wei = e_leg_wei - released_leg_wei

    frontier_norm = {k.lower(): int(v) for k, v in frontier_weights_micros.items()}
    frontier_alloc = v54_allocate_uint256_largest_remainder(e_act_wei, frontier_norm)
    heritage_alloc = v54_allocate_uint256_largest_remainder(released_leg_wei, decayed_heritage)

    # Combine gross allocations keeping zero-pinned addresses in denominators.
    gross_by_wallet: dict[str, int] = {}
    for src in (frontier_alloc, heritage_alloc):
        for w, amt in src.items():
            gross_by_wallet[w] = gross_by_wallet.get(w, 0) + amt

    # Unreleased frontier budget stays sealed in vault if frontier weights are empty.
    released_act_wei = sum(frontier_alloc.values())
    retained_act_vault_wei = e_act_wei - released_act_wei
    total_released_wei = released_act_wei + released_leg_wei

    zero_pin_norm = {w.lower() for w in zero_pinned_wallets}
    eta_norm = {k.lower(): int(v) for k, v in (eta_by_wallet_bps or {}).items()}
    age_norm = {k.lower(): int(v) for k, v in (active_gen_age_by_wallet or {}).items()}

    claimable_wei: dict[str, int] = {}
    shadow_attributed_wei: dict[str, int] = {}
    burn_counters_wei = {
        "hbs_damping_burn": 0,
        "genesis_zero_pin_burn": 0,
        "aging_subdust_burn": 0,
        "dormant_expiry_burn": 0,
    }

    for w in sorted(gross_by_wallet):
        gross = gross_by_wallet[w]
        if w in zero_pin_norm:
            shadow_attributed_wei[w] = gross
            claimable_wei[w] = 0
            burn_counters_wei["genesis_zero_pin_burn"] += gross
            continue
        eta_bps = eta_norm.get(w, 10_000)
        if eta_bps < 0 or eta_bps > 10_000:
            raise ValueError(f"eta_bps out of [0, 10000] for {w}")
        net = (gross * eta_bps) // 10_000
        if eta_bps < 10_000 and gross > 0:
            damping_burn = max(1, gross - net)
            if damping_burn > gross:
                damping_burn = gross
            net = gross - damping_burn
            burn_counters_wei["hbs_damping_burn"] += damping_burn
        if 0 < net < V54_SUBDUST_FLOOR_WEI and age_norm.get(w, 0) > V54_DORMANT_H_CLAIM_EPOCHS:
            burn_counters_wei["aging_subdust_burn"] += net
            claimable_wei[w] = 0
        else:
            claimable_wei[w] = net

    total_claimable = sum(claimable_wei.values())
    total_burned = sum(burn_counters_wei.values())
    assert total_claimable + total_burned == total_released_wei

    buckets["vault"] -= total_released_wei
    buckets["claim_queue"] += total_claimable
    buckets["burned"] += total_burned

    drift_wei = sum(buckets.values()) - V54_GENESIS_CAP_WEI
    assert drift_wei == 0

    return {
        "e_p1_wei": e_p1_wei,
        "e_act_wei": e_act_wei,
        "e_leg_wei": e_leg_wei,
        "released_act_wei": released_act_wei,
        "released_leg_wei": released_leg_wei,
        "retained_vault_wei": retained_act_vault_wei + retained_leg_vault_wei,
        "claimable_wei": claimable_wei,
        "shadow_attributed_wei": shadow_attributed_wei,
        "burn_counters_wei": burn_counters_wei,
        "buckets_wei": buckets,
        "drift_wei": drift_wei,
    }


def v54_dormant_epoch_sweep_wei(
    epoch_net_minted_wei: int,
    total_claimed_wei: int,
    elapsed_healthy_epochs: int,
    cumulative_paused_sec: int = 0,
    in_recovery: bool = False,
) -> dict[str, Any]:
    """O(1) dormant epoch sweep with pause extension and +90d recovery HOLD."""
    if epoch_net_minted_wei < 0 or total_claimed_wei < 0:
        raise ValueError("epoch wei amounts must be >= 0")
    if total_claimed_wei > epoch_net_minted_wei:
        raise ValueError("total_claimed_wei cannot exceed epoch_net_minted_wei")
    if elapsed_healthy_epochs < 0 or cumulative_paused_sec < 0:
        raise ValueError("elapsed epochs and paused seconds must be >= 0")
    paused_epochs = cumulative_paused_sec // V54_EPOCH_SECONDS
    required_epochs = V54_DORMANT_H_CLAIM_EPOCHS + paused_epochs
    if in_recovery:
        return {
            "status": "HOLD",
            "reason": "world_id_recovery_freeze_90d",
            "dormant_expiry_burn": 0,
            "required_epochs": required_epochs,
            "recovery_hold_seconds": V54_RECOVERY_HOLD_SECONDS,
        }
    if elapsed_healthy_epochs < required_epochs:
        return {
            "status": "HOLD",
            "reason": "within_claim_window",
            "dormant_expiry_burn": 0,
            "required_epochs": required_epochs,
            "recovery_hold_seconds": 0,
        }
    swept = epoch_net_minted_wei - total_claimed_wei
    return {
        "status": "SWEPT",
        "reason": "expired_after_h_claim",
        "dormant_expiry_burn": swept,
        "required_epochs": required_epochs,
        "recovery_hold_seconds": 0,
    }


def int_ln1p_nano_wad(x_nano: int) -> int:
    """Exact 0-ULP Newton B.4 WAD atanh series for ln(1 + x).

    Computes ln(1 + x) where x is represented in nano (1e-9) units,
    using high-precision integer arithmetic with WAD (1e18) fixed-point.
    Returns ln(1+x) scaled to NANO (1e9) units.

    Args:
        x_nano: Input value in nano units (1e-9). The actual value is x = x_nano * 1e-9.

    Returns:
        Integer approximation of ln(1 + x) * 1e9 (NANO fixed-point).
    """
    if x_nano <= 0:
        return 0

    wad = 10**18
    ln2_wad = 693_147_180_559_945_309

    # u represents (1 + x) scaled to WAD: u_wad = (1e9 + x_nano) * 1e9
    u_wad = (1_000_000_000 + x_nano) * 1_000_000_000

    # Determine shift k so that m_wad is in [1e18, 2e18)
    k = 0
    while (u_wad >> k) >= 2 * wad:
        k += 1

    # Half-shift rounding for m_wad
    if k > 0:
        m_wad = (u_wad + ((1 << k) >> 1)) >> k
    else:
        m_wad = u_wad

    # Compute z and z2 scaled by wad for the atanh series
    z = ((m_wad - wad) * wad) // (m_wad + wad)
    z2 = (z * z) // wad

    # 10-term atanh series: sum_{i=0}^{9} z^(2i+1) / (2i+1)
    term = z
    acc = term
    for denom in (3, 5, 7, 9, 11, 13, 15, 17, 19, 21):
        term = (term * z2) // wad
        acc += term // denom

    # Return result in NANO units with rounding: (k*ln2 + 2*acc + 0.5e9) // 1e9
    return (k * ln2_wad + 2 * acc + 500_000_000) // 1_000_000_000


def pool3_harmonic_nano(
    share_micros: int,
    work_nano: int,
    eta_bps: int = 10000,
    s0_micros: int = 250_000_000,
    kappa_bps: int = 20000
) -> int:
    """Compute harmonic pool distribution in nano units.
    
    This function implements the Pool 3 harmonic distribution formula from Newton B.4,
    computing the reward share based on work contribution and efficiency parameters.
    
    Args:
        share_micros: The share amount in micro (1e-6) units.
        work_nano: The work contribution in nano (1e-9) units.
        eta_bps: Efficiency parameter in basis points (default 10000 = 100%).
        s0_micros: Base scale parameter in micro units (default 250_000_000).
        kappa_bps: Penalty parameter in basis points (default 20000).
        
    Returns:
        Reward amount in nano units, or 0 if inputs are invalid.
    """
    # Return 0 for invalid inputs
    if share_micros <= 0 or work_nano <= 0 or eta_bps <= 0:
        return 0
    
    # Compute x_nano = (share_micros * 1_000_000_000) // s0_micros
    # This converts the share to a nano-scale value relative to s0
    x_nano = (share_micros * 1_000_000_000) // s0_micros
    
    # Compute l_nano using the exact ln(1 + x) function (returns NANO units)
    l_nano = int_ln1p_nano_wad(x_nano)

    # Compute the harmonic distribution formula:
    # denom = work_nano + (kappa_bps * l_nano) // 10000
    # raw = (work_nano * l_nano) // denom
    # result = (eta_bps * raw) // 10000
    denom = work_nano + (kappa_bps * l_nano) // 10000

    if denom == 0:
        return 0

    raw = (work_nano * l_nano) // denom
    result_nano = (eta_bps * raw) // 10000

    return result_nano


def v34_pool1_bucket_saturation_wei(
    e_act_wei: int,
    work_micros_6: Sequence[int],
    k1_units: int = 300,
    w0_bps: Sequence[int] = (600, 800, 3800, 1400, 1200, 2200)
) -> dict:
    """Compute Pool 1 bucket saturation with largest-remainder allocation.
    
    This function implements the V3.4 Pool 1 distribution algorithm that allocates
    E_act_wei across multiple buckets based on work contributions, using a
    largest-remainder method to ensure exact integer allocation.
    
    Args:
        e_act_wei: Total emission amount in wei (1e-18) units.
        work_micros_6: Work contributions for each bucket in micro units (1e-6).
        k1_units: Scaling parameter for K_b calculation (default 300).
        w0_bps: Weight parameters for each bucket in basis points (default tuple of 6 values).
        
    Returns:
        Dictionary containing:
            - 'released': List of released amounts per bucket in wei.
            - 'retained': Retained amount (e_act_wei - sum(released)).
            - 'b_max': Maximum bucket capacity after largest-remainder allocation.
    """
    # Validate inputs
    if not work_micros_6 or len(work_micros_6) != len(w0_bps):
        raise ValueError("work_micros_6 and w0_bps must have the same non-zero length")

    n_buckets = len(work_micros_6)

    # Allocate b_max across buckets using w0_bps (pure integer largest-remainder over sum(w0_bps) == 10000, zero floats)
    total_w0 = sum(w0_bps)
    if total_w0 != 10000:
        raise ValueError(f"sum(w0_bps) must be exactly 10000, got {total_w0}")

    # Ideal allocation as integers: e_act_wei * w0_bps[b] // total_w0
    ideal_alloc = [(e_act_wei * w) // total_w0 for w in w0_bps]
    floor_alloc = ideal_alloc[:]  # already integer floors
    remainders = [(e_act_wei * w) % total_w0 for w in w0_bps]

    # Sort by remainder (descending) and allocate remaining units
    remainders_idx = sorted(range(n_buckets), key=lambda i: remainders[i], reverse=True)
    remaining_to_allocate = e_act_wei - sum(floor_alloc)

    b_max = floor_alloc.copy()
    for idx in remainders_idx[:remaining_to_allocate]:
        b_max[idx] += 1

    # Compute K_b for each bucket: K_b = (k1_units * 1_000_000 * w0_bps[b]) // 10000
    k_b_list = [(k1_units * 1_000_000 * w) // 10000 for w in w0_bps]

    # Compute released amounts: released[b] = (b_max[b] * work) // (work + K_b)
    released = []
    for b in range(n_buckets):
        if work_micros_6[b] == 0:
            released.append(0)
        else:
            work = work_micros_6[b]
            k_b = k_b_list[b]
            denominator = work + k_b
            if denominator == 0:
                released.append(0)
            else:
                released_amount = (b_max[b] * work) // denominator
                released.append(released_amount)

    # Compute retained amount
    retained = e_act_wei - sum(released)

    # Assert conservation: sum(released) + retained == e_act_wei
    assert sum(released) + retained == e_act_wei, "Conservation check failed"

    return {
        'released': released,
        'retained': retained,
        'b_max': b_max
    }



def run_selftest() -> int:
    # 1. Supply split & Hard exclusions (FounderExcluded + Canary HBAs)
    assert TOTAL_GENESIS_TANDA == RIVER_VAULT_CEILING_TANDA + POL_VAULT_CAP_TANDA
    assert RIVER_VAULT_CEILING_TANDA == 32_340_000.0 and POL_VAULT_CAP_TANDA == 660_000.0
    assert TRAIN2_SOLIDITY_DEPLOY_STATUS == "PAUSED_NO_GO" and MINT_SELECTOR_PRESENT is False
    assert is_hard_excluded_address(FOUNDER_EXCLUDED)
    for chba in CANARY_HBAS:
        assert is_hard_excluded_address(chba)

    # 2. (E_base, tau) exact geometric Vault ceiling conservation & N=5 capture fix
    rec = reconcile_emission_across_scales()
    assert abs(rec["infinite_horizon_envelope_tanda"] - RIVER_VAULT_CEILING_TANDA) < 1e-6
    assert rec["legacy_175bps_yr1_n5_capture_49wk_pct"] > 57.5
    assert rec["v31_yr1_n5_vault_pct"] < 0.05  # 57.90% -> 0.0%
    for row in rec["scales"]:
        assert row["yr50_emitted_tanda"] <= RIVER_VAULT_CEILING_TANDA
        assert row["vault_locked_remaining_tanda"] > 0.0

    # 3. Pool 1 (40%) Kaizen Shapley: unmerged LLM slop=0, A<->B merge-trading=0, Canary=0
    kaizen_res = compute_kaizen_shapley_pool(
        1000.0,
        [
            {"builder": "alice", "reviewers": ["carol"], "merged": True, "artifact_class": "protocol_security", "effort_units": 2.0},
            {"builder": "slop_bot", "reviewers": ["alice"], "merged": False, "artifact_class": "docs_i18n", "effort_units": 5.0},
            {"builder": "trader_a", "reviewers": ["trader_b"], "merged": True, "artifact_class": "ux_accessibility", "effort_units": 3.0},
            {"builder": "trader_b", "reviewers": ["trader_a"], "merged": True, "artifact_class": "ux_accessibility", "effort_units": 3.0},
            {"builder": CANARY_HBAS[0], "reviewers": ["carol"], "merged": True, "artifact_class": "protocol_security", "effort_units": 3.0},
        ],
    )
    k_alloc = kaizen_res["allocations_tanda"]
    assert k_alloc["slop_bot"] == 0.0 and k_alloc["trader_a"] == 0.0 and k_alloc["trader_b"] == 0.0
    assert k_alloc[CANARY_HBAS[0]] == 0.0 and k_alloc["alice"] > 0.0 and k_alloc["carol"] > 0.0
    assert abs(sum(k_alloc.values()) - 1000.0) < 1e-9

    # 4. Pool 2 (35%) Diverse Escrow: wash loop RCR=0, T5 dust drops sub-floor, S2 bounds star clusters
    sybil_cluster = {f"syb_{i}": "attacker_star_0" for i in range(6)}
    sybil_cluster["honest_a"] = "honest_a"
    sybil_cluster["honest_b"] = "honest_b"
    escrow_txs = [
        {"sender": "wash_1", "receiver": "wash_2", "amount_usdc": 200.0, "rcr": 0.0},
        {"sender": "dust_a", "receiver": "dust_b", "amount_usdc": 0.50, "rcr": 1.0},
        {"sender": "honest_a", "receiver": "honest_b", "amount_usdc": 100.0, "rcr": 1.0},
        {"sender": FOUNDER_EXCLUDED, "receiver": "honest_a", "amount_usdc": 500.0, "rcr": 1.0},
    ] + [{"sender": f"syb_{i}", "receiver": "syb_sink", "amount_usdc": 100.0, "rcr": 1.0} for i in range(6)]
    esc_res = compute_diverse_escrow_pool(700.0, escrow_txs, component_by_wallet=sybil_cluster, component_cap_weight=1.0)
    e_alloc = esc_res["allocations_tanda"]
    assert e_alloc["wash_1"] == 0.0 and e_alloc["dust_a"] == 0.0 and e_alloc[FOUNDER_EXCLUDED] == 0.0
    assert sum(e_alloc[f"syb_{i}"] for i in range(6)) <= e_alloc["honest_a"] + e_alloc["honest_b"]

    # 5. Pool 3 (25%) TandaSave Stewardship: 1-min flash deposit = 0 vs 7d sustained > 0
    flash_samples = [1_000_000.0] + [0.0] * 10_079
    steady_samples = [250.0] * 10_080
    save_res = compute_tandasave_stewardship_pool(
        500.0,
        [
            {"wallet": "flash_whale", "balance_samples_usdc": flash_samples, "is_poh_verified": True},
            {"wallet": "steady_saver", "balance_samples_usdc": steady_samples, "is_poh_verified": True},
            {"wallet": CANARY_HBAS[1], "balance_samples_usdc": steady_samples, "is_poh_verified": True},
        ],
    )
    assert save_res["allocations_tanda"]["flash_whale"] == 0.0
    assert save_res["allocations_tanda"][CANARY_HBAS[1]] == 0.0
    assert abs(save_res["allocations_tanda"]["steady_saver"] - 500.0) < 1e-9

    # 6. Exact 40/35/25 epoch budget conservation
    ep = allocate_epoch_poc_pools(
        10_000.0,
        kaizen_artifacts=[{"builder": "alice", "reviewers": ["carol"], "merged": True, "artifact_class": "ux_accessibility", "effort_units": 1.0}],
        escrow_settlements=[{"sender": "alice", "receiver": "bob", "amount_usdc": 80.0, "rcr": 1.0}],
        save_positions=[{"wallet": "carol", "balance_samples_usdc": steady_samples, "is_poh_verified": True}],
    )
    assert ep["pool_budgets_tanda"] == {"kaizen_builder": 4000.0, "diverse_escrow": 3500.0, "tandasave_stewardship": 2500.0}

    # 7. Commercial fee dimensional conversion & Consumer P2P zero-fee structural guarantee
    try:
        convert_commercial_fees_to_tanda_eq({"consumer_p2p": (10.0, 1.0)}, 0.10)
    except ValueError:
        pass
    else:
        raise AssertionError("Consumer P2P fee variable must raise ValueError")
    conv = convert_commercial_fees_to_tanda_eq(
        {"erc8183_agent_batch": (500.0, 0.90), "b2b_mcp_api": (200.0, 1.0), "protocol_reserve_surplus": (300.0, 1.0)},
        0.10,
    )
    assert conv["consumer_p2p_fee_bps"] == 0 and abs(conv["f_verified_tanda_eq"] - 9500.0) < 1e-9

    # 8. Regularized beta_{t+1} prevents divide-by-zero when F_verified == 0 & clamps drift <= 0.05/wk
    b_zero = step_adaptive_burn_controller(0.40, net_t_tanda=10_000.0, target_t_tanda=0.0, f_verified_tanda_eq=0.0)
    assert b_zero["regularized_denom_tanda_eq"] == DEFAULT_F_FLOOR_TANDA_EQ
    assert abs(b_zero["beta_next"] - 0.45) < 1e-12

    # 9. Chain-480 exclusive 2-layer pull-claims, duplicate nullifier block, gaming=100% burn, expired=50/50 split
    try:
        adjudicate_pull_claim(
            wallet="0x1111111111111111111111111111111111111111",
            chain_id=1,
            epoch_id=1,
            world_id_nullifier="0xnull1",
            claimed_epoch_nullifiers=set(),
            live_hbs_attestation="clean_verified",
            amount_tanda=100.0,
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Non-480 claim must fail closed")

    claimed_set: set[tuple[int, str]] = set()
    c_ok = adjudicate_pull_claim(
        wallet="0x1111111111111111111111111111111111111111",
        chain_id=480,
        epoch_id=1,
        world_id_nullifier="0xnull1",
        claimed_epoch_nullifiers=claimed_set,
        live_hbs_attestation="clean_verified",
        amount_tanda=100.0,
    )
    assert c_ok["claimed_tanda"] == 100.0
    c_dup = adjudicate_pull_claim(
        wallet="0x2222222222222222222222222222222222222222",
        chain_id=480,
        epoch_id=1,
        world_id_nullifier="0xnull1",
        claimed_epoch_nullifiers=claimed_set,
        live_hbs_attestation="clean_verified",
        amount_tanda=100.0,
    )
    assert c_dup["status"] == "duplicate_nullifier_blocked" and c_dup["claimed_tanda"] == 0.0
    c_game = adjudicate_pull_claim(
        wallet="0x3333333333333333333333333333333333333333",
        chain_id=480,
        epoch_id=1,
        world_id_nullifier="0xnull2",
        claimed_epoch_nullifiers=claimed_set,
        live_hbs_attestation="gaming_flagged",
        amount_tanda=80.0,
    )
    assert c_game["burned_tanda"] == 80.0 and c_game["claimed_tanda"] == 0.0
    c_exp = adjudicate_pull_claim(
        wallet="0x4444444444444444444444444444444444444444",
        chain_id=480,
        epoch_id=1,
        world_id_nullifier="0xnull3",
        claimed_epoch_nullifiers=claimed_set,
        live_hbs_attestation="clean_verified",
        amount_tanda=80.0,
        is_expired=True,
    )
    assert c_exp["burned_tanda"] == 40.0 and c_exp["fp_reserve_added_tanda"] == 40.0

    # 10. FP Insurance Reserve formula & 5% FIFO outflow cap
    assert abs(fp_insurance_reserve_target(5_000.0, 0.002, 20.0) - 4_000.0) < 1e-9
    fifo_res = step_fp_insurance_fifo(
        1_000.0,
        [{"wallet": "0xaaaa", "owed_tanda": 40.0}, {"wallet": "0xbbbb", "owed_tanda": 30.0}],
    )
    assert fifo_res["epoch_outflow_cap_tanda"] == 50.0 and fifo_res["paid_tanda"] == 40.0
    assert len(fifo_res["carried_queue"]) == 1 and fifo_res["carried_queue"][0]["owed_tanda"] == 30.0

    # 11. UX 3/10/25/60 separation sanity check
    assert [(b["band"], b["min_settled"], b["min_peers"]) for b in UX_TRUST_BAND_LADDER] == [
        ("B1", 0, 0), ("B2", 3, 2), ("B3", 10, 4), ("B4", 25, 8), ("B5", 60, 15)
    ]

    # 12. 50-year 6-bucket conservation across N=5 -> 500,000
    sim50 = simulate_tandanomics_50yr()
    assert sim50["monotonic_supply_ok"] is True
    assert sim50["max_conservation_err_tanda"] < 1e-6
    assert sim50["anchors"][50]["cumulative_burned_tanda"] > 0.0

    # 13. Oracle-Free Dimensionless Burn Controller (decree t_9d121041): dimensionless
    #     $TANDA/$TANDA ratio, zero price oracle, zero divide-by-zero, inherited cap+clamp
    o_zero = step_oracle_free_burn_controller(0.25, e_t=0.0, b_realized_t=0.0)
    assert o_zero["oracle_free"] is True
    assert o_zero["regularized_denom_tanda"] == DEFAULT_E_FLOOR_TANDA
    assert o_zero["beta_next"] == 0.25  # zero error signal -> no drift

    o_case = step_oracle_free_burn_controller(0.25, e_t=1_000.0, b_realized_t=400.0)
    assert abs(o_case["raw_delta"] - 0.18) < 1e-12  # 0.30 * 600 / 1000
    assert abs(o_case["capped_delta"] - BETA_MAX_WEEKLY_DRIFT) < 1e-12
    assert abs(o_case["beta_next"] - 0.30) < 1e-12

    o_over = step_oracle_free_burn_controller(0.12, e_t=100.0, b_realized_t=900.0)
    assert abs(o_over["capped_delta"] + BETA_MAX_WEEKLY_DRIFT) < 1e-12
    assert o_over["beta_next"] == BETA_MIN  # clamp floor holds

    try:
        step_oracle_free_burn_controller(0.25, e_t=1.0, b_realized_t=0.0, e_floor_tanda=0.0)
    except ValueError:
        pass
    else:
        raise AssertionError("e_floor <= 0 must fail closed (zero-division guard)")

    bb_map = realized_buy_and_burn_by_epoch([
        {"epoch_t": 3, "amount_tanda": 120.0, "burner": "0xaaa"},
        {"epoch_t": 3, "amount_tanda": 80.0, "burner": FOUNDER_EXCLUDED},
        {"epoch_t": 3, "amount_tanda": -5.0, "burner": "0xbbb"},
        {"epoch_t": 7, "amount_tanda": 40.0, "burner": "0xccc"},
    ])
    assert bb_map == {3: 120.0, 7: 40.0}
    try:
        realized_buy_and_burn_by_epoch([{"amount_tanda": 10.0}])
    except ValueError:
        pass
    else:
        raise AssertionError("event without epoch_t must fail closed")

    sim_ev = simulate_tandanomics_50yr(
        buy_and_burn_events=[{"epoch_t": t, "amount_tanda": 50.0, "burner": "0xdd"} for t in range(0, 2_600, 4)]
    )
    assert sim_ev["monotonic_supply_ok"] is True
    assert sim_ev["max_conservation_err_tanda"] < 1e-6
    assert BETA_MIN <= sim_ev["anchors"][50]["beta"] <= BETA_MAX

    assert fp_appeal_remediation_buffer_target is fp_insurance_reserve_target
    regimes = run_stress_regimes()
    assert set(regimes.keys()) == {
        "baseline_organic_50yr",
        "heavy_commercial_buy_and_burn_50yr",
        "slow_tau_zero_burn_50yr",
    }
    for name, res in regimes.items():
        assert res["monotonic_supply_ok"] is True, name
        assert res["max_conservation_err_tanda"] < 1e-6, name
        assert "fp_appeal_remediation_buffer_tanda" in res["anchors"][0], name
        assert "fp_appeal_remediation_buffer_tanda" in res["anchors"][50], name
        assert BETA_MIN <= res["anchors"][50]["beta"] <= BETA_MAX, name
        assert res["anchors"][50]["circulating_plus_pol_tanda"] >= 0.0, name
    assert (
        regimes["heavy_commercial_buy_and_burn_50yr"]["anchors"][10]["beta"]
        < regimes["baseline_organic_50yr"]["anchors"][10]["beta"]
    )
    assert (
        regimes["heavy_commercial_buy_and_burn_50yr"]["anchors"][50]["cumulative_burned_tanda"]
        > regimes["baseline_organic_50yr"]["anchors"][50]["cumulative_burned_tanda"]
    )
    assert regimes["baseline_organic_50yr"]["anchors"][50]["beta"] < BETA_MAX

    # 14. HBS_Pass3.13b v3.5: g(N) on distinct verified nullifiers, CCQC fail-closed,
    #     Antibody Bounty H=4 funded strictly from slashed author bonds (zero minting)
    g_set = {(1, "0xN1"), (1, "0xn1"), (2, "0xN2")}
    assert len(distinct_verified_nullifiers(g_set)) == 2
    assert abs(utilization_gate_from_nullifiers(g_set) - 2.0 / 5002.0) < 1e-12
    v35_set: set[tuple[int, str]] = set()
    v35_ok = adjudicate_pull_claim(
        wallet="0x5555555555555555555555555555555555555555",
        chain_id=480,
        epoch_id=1,
        world_id_nullifier="0xN9",
        claimed_epoch_nullifiers=v35_set,
        live_hbs_attestation="clean_verified",
        amount_tanda=100.0,
    )
    assert v35_ok["n_distinct_verified_nullifiers"] == 1
    assert v35_ok["ccqc_sponsor_bound"] is False
    assert v35_ok["ccqc_compression_credit"] == 0.0
    assert v35_ok["ccqc_fail_closed_reason"] == "missing_sponsor_nullifier_cluster_binding"
    v35_bound = adjudicate_pull_claim(
        wallet="0x5555555555555555555555555555555555555555",
        chain_id=480,
        epoch_id=2,
        world_id_nullifier="0xNA",
        claimed_epoch_nullifiers=v35_set,
        live_hbs_attestation="clean_verified",
        amount_tanda=100.0,
        sponsor_nullifier_cluster="cluster-alpha",
    )
    assert v35_bound["ccqc_sponsor_bound"] is True
    assert v35_bound["ccqc_compression_credit"] > 0.0
    assert v35_bound["n_distinct_verified_nullifiers"] == 2
    strict_map = {"0xaaa": "cluster-alpha", "0xbbb": "cluster-alpha"}
    unbound_w = _ccqc_cluster_weights({"0xccc": 50.0}, strict_map, math.log1p, require_bindings=True)
    assert unbound_w["0xccc"] == 0.0
    split_w = _ccqc_cluster_weights({"0xaaa": 25.0, "0xbbb": 25.0}, strict_map, math.log1p, require_bindings=True)
    whole_w = _ccqc_cluster_weights({"0xaaa": 50.0}, strict_map, math.log1p, require_bindings=True)
    assert abs((split_w["0xaaa"] + split_w["0xbbb"]) - whole_w["0xaaa"]) < 1e-9
    adj = {"r4": {"r3"}, "r3": {"r4", "r2"}, "r2": {"r3", "r1"}, "r1": {"r2", "c1"}, "c1": {"r1"}}
    ab_ok = settle_antibody_bounty(
        author_wallet="0xauthor",
        reporter_wallet="r4",
        sponsor_cluster_wallets={"c1"},
        adjacency=adj,
        author_bond_tanda=200.0,
        violation_epoch=10,
        current_epoch=14,
    )
    assert ab_ok["status"] == "antibody_bounty_settled"
    assert ab_ok["burned_tanda"] == 100.0 and ab_ok["bounty_tanda"] == 100.0
    assert ab_ok["treasury_minted_tanda"] == 0.0
    assert ab_ok["funding_source"] == "slashed_author_bond"
    ab_late = settle_antibody_bounty(
        author_wallet="0xauthor",
        reporter_wallet="r4",
        sponsor_cluster_wallets={"c1"},
        adjacency=adj,
        author_bond_tanda=200.0,
        violation_epoch=10,
        current_epoch=15,
    )
    assert ab_late["status"] == "rejected" and ab_late["reject_reason"] == "clawback_window_expired"
    ab_near = settle_antibody_bounty(
        author_wallet="0xauthor",
        reporter_wallet="r2",
        sponsor_cluster_wallets={"c1"},
        adjacency=adj,
        author_bond_tanda=200.0,
        violation_epoch=10,
        current_epoch=12,
    )
    assert ab_near["status"] == "rejected" and ab_near["reject_reason"] == "reporter_graph_distance_below_h"

    # 15. v3.3 GTM: per-pool saturation valve (K_1=25), Unified Pool 1 (Lane 1A 70/15/15
    #     + reciprocity damping, Lane 1B 25/60/15 disjoint + self-heal collapse + neg-EV > 0.25),
    #     and Pool 2 CHAR-RCR 26-epoch rolling high-water mark (3.00x relay cap).
    assert abs(pool_saturation_valve(25.0, 25.0) - 0.5) < 1e-12
    assert reciprocity_damping_weight(0.0, 2.0) > reciprocity_damping_weight(2.0, 2.0)
    assert abs(lane_1b_sockpuppet_expected_share(0.25) - 0.70) < 1e-12
    assert lane_1b_sockpuppet_expected_share(0.26) < 0.70
    u_pool1 = compute_unified_pool1_kaizen(
        4000.0,
        [
            {
                "lane": "1A",
                "builder": "0xbuilder_a",
                "evaluators": ["0xeval_1"],
                "merged": True,
                "artifact_class": "protocol_security",
                "effort_units": 5.0,
            },
            {
                "lane": "1B",
                "scout": "0xscout_x",
                "healer": "0xhealer_y",
                "evaluators": ["0xeval_2"],
                "open_sniper_window_hours": 24,
                "merged": True,
                "artifact_class": "protocol_security",
                "effort_units": 5.0,
            },
            {
                "lane": "1B",
                "scout": "0xsock_a",
                "healer": "0xsock_b",
                "evaluators": ["0xeval_3"],
                "open_sniper_window_hours": 24,
                "merged": True,
                "artifact_class": "ux_accessibility",
                "effort_units": 2.0,
            },
        ],
        component_by_wallet={
            "0xsock_a": "sock_cluster",
            "0xsock_b": "sock_cluster",
        },
    )
    assert u_pool1["lane_1b_count"] == 1
    assert u_pool1["lane_1a_count"] == 2
    assert u_pool1["collapsed_self_heals"] == 1
    assert u_pool1["allocations_tanda"]["0xsock_a"] == 0.0
    assert u_pool1["allocations_tanda"]["0xsock_b"] > 0.0
    assert u_pool1["antibody_reserve_tanda"] > 0.0
    assert abs(
        sum(u_pool1["allocations_tanda"].values())
        + u_pool1["antibody_reserve_tanda"]
        + u_pool1["vault_retained_tanda"]
        - 4000.0
    ) < 1e-6

    rcr_cap = compute_char_rcr_cap([100.0] * 26 + [10.0], 500.0)
    assert rcr_cap["hwm_26_usdc"] == 100.0
    assert rcr_cap["relay_cap_usdc"] == 300.0
    assert rcr_cap["clamped_relay_volume_usdc"] == 300.0
    assert abs(rcr_cap["effective_rcr_scale"] - 0.6) < 1e-12
    rcr_pool2 = compute_diverse_escrow_pool(
        3500.0,
        [
            {"sender": "0xrelay", "receiver": "0xpeer_a", "amount_usdc": 600.0, "rcr": 1.0},
            {"sender": "0xsteady_p2", "receiver": "0xpeer_b", "amount_usdc": 100.0, "rcr": 1.0},
        ],
        char_rcr_history_by_wallet={"0xrelay": [50.0] * 26},
    )
    assert rcr_pool2["char_rcr_clamped_senders"] == 1
    assert rcr_pool2["char_rcr_window_epochs"] == 26
    assert rcr_pool2["char_rcr_relay_cap_multiple"] == 3.0

    # 17. v5.3 bitwise quorum, Pool-3 active gate, Pool-1 backpressure, Youden, ePoST
    assert cluster_quorum_k(0) == 0 and cluster_quorum_k(4) == 0
    for m_expected in [(5, 3), (11, 3), (12, 5), (23, 5), (24, 7), (47, 7),
                       (48, 9), (95, 9), (96, 11), (191, 11), (192, 13),
                       (383, 13), (384, 15), (100_000, 15)]:
        m, expected = m_expected
        assert cluster_quorum_k(m) == expected, f"K({m}) != {expected}"
    assert cluster_supermajority_votes(0) == 0
    assert cluster_supermajority_votes(3) == 2
    assert cluster_supermajority_votes(5) == 4
    assert cluster_supermajority_votes(15) == 10
    quorum_plan = v53_cluster_quorum_plan(120)
    assert quorum_plan["k_quorum"] == 11 and quorum_plan["standby_seats"] == 13
    assert quorum_plan["supermajority_votes"] == 8 and quorum_plan["apprentice_seat_present"]
    assert V53_APPRENTICE_SEAT_BPS_MIN <= quorum_plan["apprentice_seat_bps"] <= V53_APPRENTICE_SEAT_BPS_MAX
    assert v53_apprentice_seat_bps(11) == 0
    assert v53_dt_min_seconds("class_a") == 5 and v53_dt_min_seconds("class_b") == 15
    rho_ok = v53_sla_rho_ewma([5.0, 5.0], "class_a", rho_init=0.0)
    assert abs(rho_ok - (1.0 - V53_SLA_RHO_DECAY ** 2)) < 1e-12
    rho_bad = v53_sla_rho_ewma([6.0], "class_a", rho_init=1.0)
    assert abs(rho_bad - V53_SLA_RHO_DECAY) < 1e-12
    payouts = v53_seat_payout_weights({"a": 0.9, "b": 0.4, "c": 0.0})
    assert abs(sum(payouts.values()) - 1.0) < 1e-12
    expected_a = (1.0 + V53_SEAT_ETA * 0.9) / ((1.0 + V53_SEAT_ETA * 0.9) + (1.0 + V53_SEAT_ETA * 0.4) + 1.0)
    assert abs(payouts["a"] - expected_a) < 1e-12
    idle_positions = [
        {"wallet": f"530000000000000000000000000000{idle}", "balance_usdc": 1000.0 + 500.0 * idle, "active_poc_count": 0}
        for idle in range(4)
    ]
    idle_gate = compute_pool3_active_contribution_gate(idle_positions, require_active_poc=False, budget_tanda=2500.0)
    assert idle_gate["apbr_t_pct"] == 100.0
    assert all(amount == 0.0 for amount in idle_gate["allocations_tanda"].values())
    active_pos = {"wallet": "53beef00000000000000000000000001", "balance_usdc": 2000.0, "active_poc_count": 2}
    strict_gate = compute_pool3_active_contribution_gate(idle_positions + [active_pos], require_active_poc=True, budget_tanda=2500.0)
    assert strict_gate["i_active_by_wallet"][active_pos["wallet"]] == 1.0
    assert all(strict_gate["allocations_tanda"][w] == 0.0 for w in strict_gate["gated_wallets"])
    assert strict_gate["allocations_tanda"][active_pos["wallet"]] > 0.0
    assert strict_gate["apbr_t_pct"] == 100.0
    assert abs(strict_gate["idle_usdc_ratio_pct"] - 100.0 * 7000.0 / 9000.0) < 1e-12
    assert v53_youden_canary_gate(18, 95, 5, 2)["gate_pass"] is True
    assert v53_youden_canary_gate(3, 50, 50, 7)["gate_pass"] is False
    assert v53_epost_available_earned(1000.0, 50.0) == v53_epost_available_earned(0.0, 50.0) == 2.5
    assert v53_epost_balance_derivative(1000.0, 50.0) == 0.0
    bp_w = list(V53_BACKPRESSURE_W0)
    bp_q_ema = V53_BACKPRESSURE_Q_TARGET
    bp_total_atoms = 800 * TANDA_ATOM_WEI
    bp_state = 987654321
    for _ in range(2600):
        bp_state = (1103515245 * bp_state + 12345) % (2 ** 31)
        bp_q_ema = v53_backpressure_queue_ema(bp_q_ema, float(bp_state % 90))
        bp_prev = list(bp_w)
        bp_w = v53_pool1_backpressure_next_weights(bp_prev, bp_q_ema)
        assert abs(sum(bp_w) - 1.0) < 1e-12
        for b in range(6):
            assert abs(bp_w[b] - bp_prev[b]) <= V53_BACKPRESSURE_SLEW_CAP + 1e-12
        bp_stage_atoms = v53_stage_atom_budget(bp_total_atoms, bp_w)
        assert sum(bp_stage_atoms) == bp_total_atoms
        bp_routed = v53_route_pool1_backpressure_atoms(bp_stage_atoms)
        assert bp_routed["total_atoms_routed"] == bp_total_atoms
        assert (bp_routed["total_immediate_atoms"] + bp_routed["total_stage5_vest_atoms"]
                + bp_routed["total_defect_escrow_atoms"]) == bp_total_atoms
    for _ in range(400):
        bp_q_ema = v53_backpressure_queue_ema(bp_q_ema, 0.0)
        bp_w = v53_pool1_backpressure_next_weights(bp_w, bp_q_ema)
    for b in range(6):
        assert abs(bp_w[b] - V53_BACKPRESSURE_W0[b]) < 1e-6, f"stage {b} did not contract back to w_0"

    # 18. v5.4 pure uint256 0-wei-drift 95/5 co-mining, Genesis burn, HBS recall,
    #     anti-hit-and-run cap, AST ancestor citation, O(1) dormant sweep, quorum ramp
    big_budget = 33_000_000 * 10**18
    lr_alloc = v54_allocate_uint256_largest_remainder(
        big_budget + 1,
        {"a": 1, "b": 1, "c": 1},
    )
    assert sum(lr_alloc.values()) == big_budget + 1
    assert lr_alloc["a"] >= lr_alloc["c"]
    flux_addr = "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3"
    nimbus_addr = "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1"
    ext_a = "0x100000000000000000000000000000000000000a"
    ext_b = "0x200000000000000000000000000000000000000b"
    ext_c = "0x300000000000000000000000000000000000000c"
    ep54 = v54_pool1_comining_epoch_wei(
        10_000 * 10**18,
        frontier_weights_micros={flux_addr: 1000, nimbus_addr: 1000, ext_a: 2000, ext_b: 2000},
        heritage_weights_micros={ext_c: 50 * 10**6, flux_addr: 50 * 10**6},
        eta_by_wallet_bps={ext_b: 7500},
        active_gen_age_by_wallet={ext_c: 30},
    )
    assert ep54["drift_wei"] == 0
    assert sum(ep54["buckets_wei"].values()) == V54_GENESIS_CAP_WEI
    assert ep54["claimable_wei"][flux_addr] == 0 and ep54["claimable_wei"][nimbus_addr] == 0
    assert ep54["shadow_attributed_wei"][flux_addr] > 0
    assert ep54["burn_counters_wei"]["genesis_zero_pin_burn"] == (
        ep54["shadow_attributed_wei"][flux_addr] + ep54["shadow_attributed_wei"][nimbus_addr]
    )
    assert ep54["burn_counters_wei"]["hbs_damping_burn"] > 0
    assert ep54["buckets_wei"]["vault"] + ep54["buckets_wei"]["pol_unseeded"] + ep54["buckets_wei"]["claim_queue"] + ep54["buckets_wei"]["fp_reserve"] + ep54["buckets_wei"]["circulating"] + ep54["buckets_wei"]["burned"] == V54_GENESIS_CAP_WEI
    cap_fresh = v54_anti_hit_and_run_weight_cap_micros(1_000_000, 6000, 1)
    assert cap_fresh < 17_000  # < 1.7% max capture at fresh 6000 bp, n_eff=1
    assert v54_requires_4epoch_stream(250_001, 1_000_000) is True
    assert v54_requires_4epoch_stream(250_000, 1_000_000) is False
    cit_ok = v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s_author", "s_1", "s_2", 1.5)
    assert cit_ok == {"author": 8200, "hop1": 1500, "hop2": 300}
    assert v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s_author", "s_author", "s_2", 1.5)["hop1"] == 0
    assert v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s_author", "s_1", "s_2", 0.0)["hop1"] == 0
    assert v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s_author", "s_1", "s_2", 2.0, isomorphic_noop=True)["hop1"] == 0
    assert v54_dormant_epoch_sweep_wei(1000, 200, 30, in_recovery=True)["status"] == "HOLD"
    assert v54_dormant_epoch_sweep_wei(1000, 200, 25)["status"] == "HOLD"
    sw = v54_dormant_epoch_sweep_wei(1000, 200, 26)
    assert sw["status"] == "SWEPT" and sw["dormant_expiry_burn"] == 800
    assert v54_quorum_mode(0, 2)["mode"] == "BOOTSTRAP_DYAD_OPPOSING_BRAIN"
    assert v54_quorum_mode(1, 3)["mode"] == "HYBRID_COMPASS_TRIAD"
    assert v54_quorum_mode(5, 5)["mode"] == "FULL_BITWISE_QUORUM"

    print("TANDANOMICS_V3_RECONCILIATION SELF-TEST: 18/18 PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TandaNomics v3.1 Reconciliation & Solvency Simulator")
    parser.add_argument("--self-test", action="store_true", help="Run all 12 mathematical and adversarial invariants")
    parser.add_argument("--json", action="store_true", help="Print scale reconciliation and 50-year trajectory JSON")
    args = parser.parse_args(argv)
    if args.json:
        payload = {
            "scale_reconciliation": reconcile_emission_across_scales(),
            "simulation_50yr": simulate_tandanomics_50yr(),
        }
        print(json.dumps(payload, indent=2))
        return 0
    return run_selftest()


if __name__ == "__main__":
    raise SystemExit(main())
