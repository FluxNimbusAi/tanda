#!/usr/bin/env python3
"""Wave-2 TandaHBS Actuarial Engine (Proofs 19 & 20 + Depth-256 SMT n_info ingestion).

Implements pure stdlib reference functions synchronized with packages/trust-guard/src/index.js:
  * compute_decayed_canary_youden_j: gamma=2**(-0.25) exponential forgetting + psi_fp=2.0 Poisson canary
  * compute_sliding_straddle_lambda: continuous dual-kernel 168h+24h sliding window straddle detector
  * compute_concave_av_sbcc: C^1-continuous concave upper-tail AV-SBCC cap above F_0=100/1.85 & V_knee=$5000
  * ingest_epoch_smt_n_info: fail-closed depth=256 TSE-P1-LF/TSE-P1-N0 proof verifier with Trinity exclusions
"""
from __future__ import annotations

import hashlib
import math
import sys
from typing import Any

GAMMA_DEFAULT = 2.0 ** (-0.25)
PSI_FP_DEFAULT = 2.0
YOUDEN_MIN_DEFAULT = 0.35
LAMBDA_SAFE_CEILING = 1.15
AV_SBCC_BASE_USD = 25.0
AV_SBCC_SLOPE = 1.85
AV_SBCC_F0_PCT = 100.0 / AV_SBCC_SLOPE
AV_SBCC_TAIL_KAPPA = 0.35
AV_SBCC_V_KNEE_USD = 5000.0

HARD_EXCLUDED_ADDRESSES = frozenset(
    {
        "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",  # Founder PoH OG
        "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",  # Flux standby canary
        "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",  # Nimbus active attester
        "0x881d8ef5174cc57393120a9b798462f96d107975",  # Master wallet
        "0xfbf30eb4998048d17321fb916366469bc6308acc",  # Retired treasury
    }
)


def compute_decayed_canary_youden_j(
    epochs: list[dict[str, float]],
    gamma: float = GAMMA_DEFAULT,
    psi_fp: float = PSI_FP_DEFAULT,
    j_min: float = YOUDEN_MIN_DEFAULT,
) -> dict[str, Any]:
    """Compute decayed beta-binomial Youden J_hat with Poisson canary FP weighting."""
    if not (0.0 < gamma <= 1.0):
        raise ValueError("gamma must be in (0, 1]")
    if psi_fp < 1.0:
        raise ValueError("psi_fp must be >= 1.0")
    tp = fn = tn = fp = 0.0
    for row in epochs:
        tp = gamma * tp + float(row.get("tp", 0.0))
        fn = gamma * fn + float(row.get("fn", 0.0))
        tn = gamma * tn + float(row.get("tn", 0.0))
        fp = gamma * fp + float(row.get("fp", 0.0))
    tpr = (tp + 1.0) / (tp + fn + 2.0)
    tnr = (tn + 1.0) / (tn + psi_fp * fp + 2.0)
    j_hat = tpr + tnr - 1.0
    return {
        "tp": round(tp, 6),
        "fn": round(fn, 6),
        "tn": round(tn, 6),
        "fp": round(fp, 6),
        "tpr": round(tpr, 6),
        "tnr": round(tnr, 6),
        "j_hat": round(j_hat, 5),
        "verdict": "ALLOW" if j_hat >= j_min else "REVOKED",
    }


def compute_sliding_straddle_lambda(
    v_base_usd: float,
    v_168h_usd: float,
    v_24h_usd: float,
    safe_ceiling: float = LAMBDA_SAFE_CEILING,
) -> dict[str, float]:
    """Evaluate dual-kernel 168h+24h sliding straddle velocity and Dante penalty."""
    if v_base_usd <= 0.0 or v_168h_usd < 0.0 or v_24h_usd < 0.0:
        raise ValueError("volumes must be valid non-negative numbers with v_base_usd > 0")
    v_eff = max(float(v_168h_usd), 2.0 * float(v_24h_usd) - float(v_base_usd))
    lam = v_eff / float(v_base_usd)
    p_extrap = max(0.0, lam - safe_ceiling) ** 2
    return {
        "v_eff_usd": round(v_eff, 6),
        "lambda_extrap": round(lam, 6),
        "p_extrap": round(p_extrap, 4),
    }


def compute_concave_av_sbcc(
    floor_pct: float,
    v_clean_usd: float,
    base_usd: float = AV_SBCC_BASE_USD,
    slope: float = AV_SBCC_SLOPE,
    tail_kappa: float = AV_SBCC_TAIL_KAPPA,
    v_knee_usd: float = AV_SBCC_V_KNEE_USD,
) -> dict[str, float]:
    """Compute C^1-continuous concave upper-tail AV-SBCC cap preserving dust & honest vectors."""
    if not (0.0 <= floor_pct <= 100.0) or v_clean_usd < 0.0:
        raise ValueError("floor_pct must be in [0, 100] and v_clean_usd >= 0")
    f0 = 100.0 / slope
    if floor_pct <= f0:
        m_f = slope * floor_pct / 100.0
    else:
        m_f = 1.0 + tail_kappa * math.log(1.0 + (slope * (floor_pct - f0) / 100.0) / tail_kappa)
    if v_clean_usd <= v_knee_usd:
        v_damped = v_clean_usd
    else:
        v_damped = v_knee_usd * (1.0 + math.log(v_clean_usd / v_knee_usd))
    linear_cap = base_usd + (slope * (floor_pct / 100.0) * v_clean_usd)
    concave_cap = base_usd + m_f * v_damped
    return {
        "f0_pct": round(f0, 6),
        "m_f": round(m_f, 6),
        "v_damped_usd": round(v_damped, 4),
        "linear_cap_usd": round(linear_cap, 2),
        "concave_cap_usd": round(concave_cap, 2),
    }


def ingest_epoch_smt_n_info(
    manifest: dict[str, Any],
    subject: Any,
    extra_excluded: set[str] | frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Fail-closed depth=256 uint128 wei Sparse Merkle proof ingestion for standing n_info."""
    if not isinstance(subject, str) or not subject.startswith(("0x", "0X")):
        return {"ok": False, "n_info": 0, "reason": "bad_subject"}
    norm = subject.lower()
    ex = set(HARD_EXCLUDED_ADDRESSES)
    ex.update(a.lower() for a in extra_excluded)
    ex.update(str(e.get("address", "")).lower() for e in manifest.get("sovereign_trinity_exclusions", []))
    if norm in ex:
        return {"ok": True, "n_info": 0, "excluded": True}
    row = next(
        (r for r in manifest.get("stewards", []) if str(r.get("nullifier_commitment", "")).lower() == norm),
        None,
    )
    if not row:
        return {"ok": False, "n_info": 0, "reason": "not_found"}
    try:
        smt = manifest["smt"]
        depth = int(smt["depth"])
        n_tag = str(smt["node_tag"]).encode()
        l_tag = str(smt["leaf_tag"]).encode()
        raw_n = bytes.fromhex(str(row["nullifier_commitment"])[2:])
        epoch_id = int(row["epoch_id"])
        pools = [int(row[f"pool{i}_wei"]) for i in (1, 2, 3)]
        if depth != 256 or len(raw_n) != 32 or not (0 <= epoch_id < (1 << 64)) or not all(0 <= v < (1 << 128) for v in pools):
            return {"ok": False, "n_info": 0, "reason": "bounds"}
        empty = [b"\x00" * 32]
        for _ in range(depth):
            empty.append(hashlib.sha256(n_tag + empty[-1] + empty[-1]).digest())
        leaf = hashlib.sha256(
            l_tag + epoch_id.to_bytes(8, "big") + raw_n + b"".join(v.to_bytes(16, "big") for v in pools)
        ).digest()
        sibs = {int(s["level"]): bytes.fromhex(str(s["hash"])[2:]) for s in row["siblings"]}
        if "0x" + leaf.hex() != str(row["leaf"]).lower() or len(sibs) != len(row["siblings"]):
            return {"ok": False, "n_info": 0, "reason": "leaf_or_sib"}
        if not all(0 <= lv < depth and len(h) == 32 for lv, h in sibs.items()):
            return {"ok": False, "n_info": 0, "reason": "sib_bounds"}
        run = leaf
        k = int.from_bytes(raw_n, "big")
        for lv in range(depth):
            sib = sibs.get(lv, empty[lv])
            run = hashlib.sha256(n_tag + ((sib + run) if ((k >> lv) & 1) else (run + sib))).digest()
        ok = ("0x" + run.hex()) == str(smt["epoch_root"]).lower()
        return {"ok": ok, "n_info": int(row["n_info"]) if ok else 0, "excluded": False}
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
        return {"ok": False, "n_info": 0, "reason": "invalid_proof"}


def _self_test() -> int:
    clean = [{"tp": 10, "fn": 0, "tn": 10, "fp": 0}] * 20
    rogue = [{"tp": 10, "fn": 0, "tn": 0, "fp": 10}]
    for surv_expected, g, psi in ((37, 1.0, 1.0), (4, GAMMA_DEFAULT, PSI_FP_DEFAULT)):
        found = None
        for k in range(1, 60):
            res = compute_decayed_canary_youden_j(clean + rogue * k, gamma=g, psi_fp=psi)
            if res["verdict"] == "REVOKED":
                found = k
                break
        assert found == surv_expected, f"expected {surv_expected}, got {found}"
    ms = compute_sliding_straddle_lambda(1000.0, 1500.0, 2000.0)
    assert ms["lambda_extrap"] == 3.0 and ms["p_extrap"] == 3.4225
    hl = compute_sliding_straddle_lambda(1000.0, 1000.0, 1000.0)
    assert hl["lambda_extrap"] == 1.0 and hl["p_extrap"] == 0.0
    assert compute_concave_av_sbcc(13.0811, 5.0)["concave_cap_usd"] == 26.21
    assert compute_concave_av_sbcc(47.4275, 1440.0)["concave_cap_usd"] == 1288.47
    wh = compute_concave_av_sbcc(90.0, 100000.0)
    assert wh["linear_cap_usd"] == 166525.0 and wh["concave_cap_usd"] == 27448.68
    print("HBS_WAVE2_ACTUARIAL_ENGINE_SELFTEST_OK")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv or "--selftest" in sys.argv:
        raise SystemExit(_self_test())
    raise SystemExit(_self_test())
