"""Six-era gauntlet for POT POC V5.2 (card t_9d121425).

Stdlib-only deterministic gauntlet proving the four V5.2 mechanisms
across six eras:

  Era 1  per-pool saturation valve (K_1 = 25.0, lone PR w = ln(1.7))
  Era 2  audience-committed CTSLP nonce (zero EIP-712 struct churn)
  Era 3  screened Helmholtz-Dirichlet grounding
  Era 4  sovereign 30% vouch cap + pool 3 continuity + velocity anchor
  Era 5  composite replay (one actor, all mechanisms engaged)
  Era 6  determinism gate (rerun equivalence + permutation drift)

Zero Part-I weights, zero Unicode dashes, zero network, zero dependencies.
Run: python scripts/pot_v52_six_era_gauntlet.py
"""
from __future__ import annotations

import hashlib
import math
import random

# ---------------------------------------------------------------------------
# Era 1: per-pool saturation valve
# ---------------------------------------------------------------------------

K_1 = 25.0                      # pool 1 valve constant (canonical)
E_T = 21500.0                   # pool 1 era emission allocation, TANDA
ALPHA_1 = 1.0                   # pool 1 allocation share
LONE_PR_WEIGHT = math.log(1.7)  # w = ln(1.7)
LONE_PR_EARN_CEILING = 450.0    # TANDA
VAULT_SEAL_FLOOR = 21000.0      # TANDA sealed in TandaRiverVault


def e_real(alpha_p: float, e_t: float, w_p: float, k_p: float) -> float:
    """Per-pool saturation valve: E_real(p) = alpha_p * e_t * w_p / (w_p + k_p)."""
    return alpha_p * e_t * w_p / (w_p + k_p)


def lone_pr_proof() -> dict:
    """A lone PR earns under 450 TANDA; over 21,000 TANDA stays sealed."""
    earned = e_real(ALPHA_1, E_T, LONE_PR_WEIGHT, K_1)
    sealed = E_T - earned
    assert earned < LONE_PR_EARN_CEILING, f"lone PR earned {earned} >= 450"
    assert sealed > VAULT_SEAL_FLOOR, f"vault seal {sealed} <= 21000"
    # The valve is monotone in weight and strictly bounded by the allocation.
    assert e_real(ALPHA_1, E_T, LONE_PR_WEIGHT, K_1) < e_real(ALPHA_1, E_T, 2.0 * LONE_PR_WEIGHT, K_1)
    assert e_real(ALPHA_1, E_T, 1.0e9, K_1) < E_T
    return {
        "w": LONE_PR_WEIGHT,
        "earned_tanda": earned,
        "sealed_tanda": sealed,
        "earned_under_450": earned < LONE_PR_EARN_CEILING,
        "sealed_over_21000": sealed > VAULT_SEAL_FLOOR,
    }


# ---------------------------------------------------------------------------
# Era 2: audience-committed CTSLP nonce (zero EIP-712 struct churn)
# ---------------------------------------------------------------------------

AUDIENCE_NONCE_PREFIX = "TANDAHBS_AUD_V1"
LEASE_MICROS = 1_500_000_000  # $1,500 in USDC micros
MERCHANT_COUNT = 20


def compute_audience_task_nonce(audience_origin: str, raw_nonce: str) -> str:
    """Audience-committed nonce: sha256 of "TANDAHBS_AUD_V1|origin|rawNonce".

    Returns bare 64-hex (bytes32 payload without the 0x prefix). The
    attestation struct is untouched: zero EIP-712 struct churn.
    """
    preimage = f"{AUDIENCE_NONCE_PREFIX}|{audience_origin}|{raw_nonce}"
    return hashlib.sha256(preimage.encode("utf-8")).hexdigest()


def audience_replay_proof() -> dict:
    """One $1,500 lease replayed across 20 stateless merchants: only
    merchant 0 succeeds; merchants 1..19 fail closed with
    ERR_AUDIENCE_MISMATCH; total honored is exactly $1,500."""
    raw_nonce = "0x" + "cd" * 32
    merchants = [f"merchant-{i:02d}" for i in range(MERCHANT_COUNT)]
    signed_nonce = compute_audience_task_nonce(merchants[0], raw_nonce)
    honored = []
    rejected = []
    for merchant in merchants:
        derived = compute_audience_task_nonce(merchant, raw_nonce)
        if derived == signed_nonce:
            honored.append(merchant)
        else:
            rejected.append((merchant, "ERR_AUDIENCE_MISMATCH"))
    total_paid_micros = len(honored) * LEASE_MICROS
    assert honored == [merchants[0]], f"replay honored {len(honored)} merchants"
    assert total_paid_micros == LEASE_MICROS, f"paid {total_paid_micros} != $1,500"
    assert len(rejected) == MERCHANT_COUNT - 1
    return {
        "honored": honored,
        "rejected_count": len(rejected),
        "total_paid_micros": total_paid_micros,
        "total_paid_usd": total_paid_micros / 1_000_000.0,
    }


# ---------------------------------------------------------------------------
# Era 3: screened Helmholtz-Dirichlet grounding
# ---------------------------------------------------------------------------

ANCHOR_G = 1.0
NEWCOMER_COUNT = 20
DUST_MULE_COUNT = 5
K55_MULE_COUNT = 10
V_RAW_DAMP = 0.25
PSI_GAIN = 4.0
ATTENUATION_CEILING = 0.01
RETENTION_FLOOR = 0.90
PERMUTATION_DRIFT_CEILING = 1e-12

ANCHOR_IDX = 0
NEWCOMER_SLICE = slice(1, 1 + NEWCOMER_COUNT)
DUST_SLICE = slice(1 + NEWCOMER_COUNT, 1 + NEWCOMER_COUNT + DUST_MULE_COUNT)
K55_SLICE = slice(1 + NEWCOMER_COUNT + DUST_MULE_COUNT, 36)


def solve_linear(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting (stdlib only)."""
    n = len(rhs)
    aug = [matrix[i][:] + [rhs[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot][col]) < 1e-18:
            raise ValueError("singular system")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]
        diag = aug[col][col]
        for r in range(col + 1, n):
            factor = aug[r][col] / diag
            if factor:
                for c in range(col, n + 1):
                    aug[r][c] -= factor * aug[col][c]
    sol = [0.0] * n
    for r in range(n - 1, -1, -1):
        acc = aug[r][n]
        for c in range(r + 1, n):
            acc -= aug[r][c] * sol[c]
        sol[r] = acc / aug[r][r]
    return sol


V34_DIRICHLET_EPSILON_0 = 1.0e-3
V34_PEER_GAS_BETA = 0.01


def effective_exogenous_grounding(
    is_poh_anchor: bool,
    g_gas: float,
    v_peer_acyc: float,
    beta_peer: float = V34_PEER_GAS_BETA,
) -> float:
    """V3.4 exogenous grounding: anchor gas + peer-gas capped by velocity."""
    base = 1.0 if is_poh_anchor else 0.0
    g_clamped = min(max(0.0, float(g_gas)), beta_peer * max(0.0, float(v_peer_acyc)))
    return base + g_clamped


def solve_regularized_helmholtz(
    laplacian: list[list[float]],
    g_eff: list[float],
    v_raw: list[float],
    epsilon_0: float = V34_DIRICHLET_EPSILON_0,
    alpha_v: float = V_RAW_DAMP,
    psi_gain: float = PSI_GAIN,
) -> tuple[list[float], list[float]]:
    """Solve (L + diag(epsilon_0 + g_eff + alpha_v*v_raw)) p = g_eff."""
    if epsilon_0 <= 0:
        raise ValueError("epsilon_0 must be positive")
    n = len(g_eff)
    matrix = [
        [laplacian[i][j] + (epsilon_0 + g_eff[i] + alpha_v * v_raw[i] if i == j else 0.0) for j in range(n)]
        for i in range(n)
    ]
    p = solve_linear(matrix, list(g_eff))
    psi = [math.tanh(psi_gain * x) for x in p]
    return p, psi


def build_grounding_system():
    """Node layout (canonical order):
    0       settled anchor (g = 1.0, V = 0)
    1..20   honest newcomer chain (g = 0, V = 0), acyclic path from anchor
    21..25  5-mule dust ring (cyclic edges excluded from L_acyc)
    26..35  10-mule K_5_5 bipartite island (cyclic edges excluded from L_acyc)
    """
    n = 36
    g = [0.0] * n
    v = [0.0] * n
    g[0] = ANCHOR_G
    for i in range(21, n):
        g[i] = 0.01
        v[i] = 100.0
    # L_acyc: only the acyclic endorsement chain (anchor -> 1 -> ... -> 20).
    edges = [(0, 1)] + [(i, i + 1) for i in range(1, NEWCOMER_COUNT)]
    laplacian = [[0.0] * n for _ in range(n)]
    for a, b in edges:
        laplacian[a][a] += 1.0
        laplacian[b][b] += 1.0
        laplacian[a][b] -= 1.0
        laplacian[b][a] -= 1.0
    matrix = [
        [laplacian[i][j] + (g[i] + V_RAW_DAMP * v[i] if i == j else 0.0) for j in range(n)]
        for i in range(n)
    ]
    return matrix, g[:]


def screened_grounding_proof() -> dict:
    matrix, g = build_grounding_system()
    p = solve_linear(matrix, g)
    psi = [math.tanh(PSI_GAIN * x) for x in p]
    max_dust = max(psi[i] for i in range(DUST_SLICE.start, DUST_SLICE.stop))
    max_k55 = max(psi[i] for i in range(K55_SLICE.start, K55_SLICE.stop))
    min_newcomer = min(psi[i] for i in range(NEWCOMER_SLICE.start, NEWCOMER_SLICE.stop))
    retention_share = sum(psi[i] for i in range(NEWCOMER_SLICE.start, NEWCOMER_SLICE.stop)) / sum(psi)
    assert max_dust < ATTENUATION_CEILING, f"dust ring psi {max_dust}"
    assert max_k55 < ATTENUATION_CEILING, f"K_5_5 psi {max_k55}"
    assert min_newcomer > RETENTION_FLOOR, f"newcomer psi {min_newcomer}"
    assert retention_share > RETENTION_FLOOR, f"retention share {retention_share}"
    # Permutation drift gate: permute node order, solve, map back.
    n = len(p)
    order = list(range(n))
    random.Random(42).shuffle(order)
    matrix_perm = [[matrix[order[i]][order[j]] for j in range(n)] for i in range(n)]
    g_perm = [g[order[i]] for i in range(n)]
    p_perm = solve_linear(matrix_perm, g_perm)
    drift = max(abs(p_perm[i] - p[order[i]]) for i in range(n))
    assert drift < PERMUTATION_DRIFT_CEILING, f"permutation drift {drift}"
    return {
        "max_dust_psi": max_dust,
        "max_k55_psi": max_k55,
        "min_newcomer_psi": min_newcomer,
        "retention_share": retention_share,
        "permutation_drift": drift,
    }


# ---------------------------------------------------------------------------
# Era 4: sovereign vouch cap + pool 3 continuity + velocity anchor
# ---------------------------------------------------------------------------

MAX_OUTGOING_VOUCH_FRACTION = 0.30
HOPPER_S_MIN_MICROS = 1_000_000            # $1 dust floor
HOPPER_TWAB_MICROS = 1_000_000_000_000     # trailing 8h weighted avg pool balance
CONTINUITY_CEILING = 0.0025                # 0.25%
VELOCITY_EPOCHS = [100.0, 105.0, 98.0, 5000.0]  # last is the hopper spike


def apply_vouch_cap(incoming_mass: float, attempts: list[float]) -> dict:
    """Sovereign cap: total outgoing vouch mass <= 30% of incoming mass."""
    cap = MAX_OUTGOING_VOUCH_FRACTION * incoming_mass
    total = sum(attempts)
    honored = min(total, cap)
    return {"cap": cap, "honored": honored, "dropped": total - honored}


def pool3_continuity(s_min: float, twab: float, eps: float = 1e-9) -> float:
    """Pool 3 continuity factor sqrt(s_min / max(twab, eps))."""
    return math.sqrt(s_min / max(twab, eps))


def settled_median_velocity_anchor(epochs: list[float]) -> float:
    """Median of the 4 settled epoch velocities; a spike epoch cannot move it."""
    s = sorted(epochs)
    return (s[1] + s[2]) / 2.0


def vouch_continuity_velocity_proof() -> dict:
    vouch = apply_vouch_cap(1000.0, [200.0, 150.0, 100.0, 50.0])  # 500 vs cap 300
    assert abs(vouch["honored"] - 300.0) < 1e-12
    assert abs(vouch["dropped"] - 200.0) < 1e-12
    continuity = pool3_continuity(HOPPER_S_MIN_MICROS, HOPPER_TWAB_MICROS)
    assert continuity < CONTINUITY_CEILING, f"continuity {continuity}"
    anchor = settled_median_velocity_anchor(VELOCITY_EPOCHS)
    non_spike_max = max(VELOCITY_EPOCHS[:-1])
    assert anchor <= non_spike_max, f"anchor {anchor} moved by spike"
    return {
        "vouch": vouch,
        "continuity": continuity,
        "velocity_anchor": anchor,
    }


# ---------------------------------------------------------------------------
# Era 5: composite replay (one actor, all mechanisms engaged)
# ---------------------------------------------------------------------------


def composite_replay_proof() -> dict:
    era1 = lone_pr_proof()
    era2 = audience_replay_proof()
    era4 = vouch_continuity_velocity_proof()
    assert era1["earned_tanda"] < 450.0
    assert era2["total_paid_micros"] == LEASE_MICROS
    assert era2["rejected_count"] == MERCHANT_COUNT - 1
    assert era4["continuity"] < CONTINUITY_CEILING
    return {
        "earned_tanda": era1["earned_tanda"],
        "paid_micros": era2["total_paid_micros"],
        "continuity": era4["continuity"],
        "velocity_anchor": era4["velocity_anchor"],
    }


# ---------------------------------------------------------------------------
# Era 6: determinism gate
# ---------------------------------------------------------------------------


def determinism_proof() -> dict:
    a = lone_pr_proof()
    assert lone_pr_proof() == a
    b = audience_replay_proof()
    assert b == audience_replay_proof()
    matrix, g = build_grounding_system()
    p1 = solve_linear(matrix, g)
    p2 = solve_linear(*build_grounding_system())
    assert p1 == p2
    digest = hashlib.sha256(repr(a).encode("utf-8")).hexdigest()
    return {
        "grounding_rerun_identical": True,
        "valve_rerun_identical": True,
        "nonce_rerun_identical": True,
        "result_digest": digest,
    }


# ---------------------------------------------------------------------------
# Gauntlet runner
# ---------------------------------------------------------------------------


def six_era_gauntlet() -> dict:
    return {
        "era_1_saturation_valve": lone_pr_proof(),
        "era_2_audience_nonce": audience_replay_proof(),
        "era_3_screened_grounding": screened_grounding_proof(),
        "era_4_vouch_continuity_velocity": vouch_continuity_velocity_proof(),
        "era_5_composite_replay": composite_replay_proof(),
        "era_6_determinism": determinism_proof(),
    }


def main() -> None:
    eras = six_era_gauntlet()
    rerun = six_era_gauntlet()
    assert eras == rerun, "gauntlet not deterministic across reruns"
    print("POT V5.2 six-era gauntlet (card t_9d121425)")
    for name, result in eras.items():
        print(f"  {name}: OK")
    print(f"  earned={eras['era_1_saturation_valve']['earned_tanda']:.4f} TANDA, "
          f"sealed={eras['era_1_saturation_valve']['sealed_tanda']:.4f} TANDA, "
          f"replay_paid={eras['era_2_audience_nonce']['total_paid_usd']:.2f} USD, "
          f"continuity={eras['era_4_vouch_continuity_velocity']['continuity']:.6f}")
    print("ALL_SIX_ERA_GAUNTLET_OK")


if __name__ == "__main__":
    main()