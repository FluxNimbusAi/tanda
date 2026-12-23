#!/usr/bin/env python3
"""Canonical PoT x PoC v5.4 cross-repo test vector verifier (Python stdlib).

Verifies all 8 mathematical links across packages/trust-guard/src/pot_poc_v54_vectors.json
and its byte-identical mirror at scripts/pot_poc_v54_vectors.json, plus cross-checks
exact agreement with pot_v52_six_era_gauntlet, hbs_wave2_actuarial_engine, and
tandanomics_v3_reconciliation_sim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
from typing import Any

_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
_TANDA_ROOT = _SCRIPTS_DIR.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import hbs_wave2_actuarial_engine as hw  # noqa: E402
import pot_v52_six_era_gauntlet as g  # noqa: E402
import tandanomics_v3_reconciliation_sim as sim  # noqa: E402

TRUST_GUARD_VECTORS = _TANDA_ROOT / "packages" / "trust-guard" / "src" / "pot_poc_v54_vectors.json"
SCRIPTS_VECTORS = _SCRIPTS_DIR / "pot_poc_v54_vectors.json"


def _solve_linear(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(matrix)
    a = [row[:] for row in matrix]
    b = rhs[:]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(a[r][i]))
        if abs(a[piv][i]) < 1e-15:
            raise ValueError("singular linear system")
        a[i], a[piv] = a[piv], a[i]
        b[i], b[piv] = b[piv], b[i]
        for r in range(i + 1, n):
            fac = a[r][i] / a[i][i]
            for c in range(i, n):
                a[r][c] -= fac * a[i][c]
            b[r] -= fac * b[i]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - sum(a[i][c] * x[c] for c in range(i + 1, n))) / a[i][i]
    return x


def decompose_hodge_helmholtz(node_count: int, edges: list[dict[str, Any]], anchor_index: int = 0) -> dict[str, list[float]]:
    lap = [[0.0] * node_count for _ in range(node_count)]
    div = [0.0] * node_count
    for edge in edges:
        u, v, f = int(edge["from"]), int(edge["to"]), float(edge["flow"])
        div[u] += f
        div[v] -= f
        lap[u][u] += 1.0
        lap[v][v] += 1.0
        lap[u][v] -= 1.0
        lap[v][u] -= 1.0
    free = [i for i in range(node_count) if i != anchor_index]
    sol = _solve_linear([[lap[r][c] for c in free] for r in free], [div[r] for r in free])
    potentials = [0.0] * node_count
    for idx, val in zip(free, sol):
        potentials[idx] = val
    f_acyc = [0.0 if abs(potentials[e["from"]] - potentials[e["to"]]) < 1e-12 else potentials[e["from"]] - potentials[e["to"]] for e in edges]
    f_cyc = [0.0 if abs(float(e["flow"]) - fa) < 1e-12 else float(e["flow"]) - fa for e, fa in zip(edges, f_acyc)]
    return {"potentials": potentials, "f_acyc": f_acyc, "f_cyc": f_cyc}


def gram_determinant_3x3(vectors: list[list[float]]) -> float:
    normed = []
    for vec in vectors:
        norm = math.sqrt(sum(float(x) * float(x) for x in vec))
        if norm <= 0.0:
            return 0.0
        normed.append([float(x) / norm for x in vec])
    gram = [[sum(a * b for a, b in zip(vi, vj)) for vj in normed] for vi in normed]
    det = (
        gram[0][0] * (gram[1][1] * gram[2][2] - gram[1][2] * gram[2][1])
        - gram[0][1] * (gram[1][0] * gram[2][2] - gram[1][2] * gram[2][0])
        + gram[0][2] * (gram[1][0] * gram[2][1] - gram[1][1] * gram[2][0])
    )
    return 0.0 if abs(det) < 1e-12 else det


def ville_wealth(observations: list[int | float], mu0: float = 0.5, bet_lambda: float = 0.5) -> float:
    wealth = 1.0
    for obs in observations:
        wealth *= 1.0 + bet_lambda * (float(obs) - mu0)
    return wealth


def verify_vectors(vectors_path: pathlib.Path = TRUST_GUARD_VECTORS) -> dict[str, Any]:
    errors: list[str] = []
    raw_bytes = vectors_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if SCRIPTS_VECTORS.exists() and SCRIPTS_VECTORS.read_bytes() != raw_bytes:
        errors.append("scripts/pot_poc_v54_vectors.json drifted from packages/trust-guard/src/pot_poc_v54_vectors.json")
    v = json.loads(raw_bytes.decode("utf-8"))

    # Link 1: Balance Orthogonality
    for c in v["balance_orthogonality"]["cases"]:
        got = 0.0 if c["quarantined"] else 50.0
        if got != c["expected_economic_score"]:
            errors.append(f"balance_orthogonality:{c['label']} got {got}")

    # Link 2: Hodge-Helmholtz Wash Projection
    hh = v["hodge_helmholtz_wash_projection"]
    dec = decompose_hodge_helmholtz(hh["node_count"], hh["edges"], hh["anchor_index"])
    for i, exp in enumerate(hh["expected_f_acyc"]):
        if abs(dec["f_acyc"][i] - exp) > 1e-6:
            errors.append(f"hodge:f_acyc[{i}] got {dec['f_acyc'][i]} != {exp}")
    for i, exp in enumerate(hh["expected_f_cyc"]):
        if abs(dec["f_cyc"][i] - exp) > 1e-6:
            errors.append(f"hodge:f_cyc[{i}] got {dec['f_cyc'][i]} != {exp}")

    # Link 3: Screened Helmholtz-Dirichlet Grounding
    sg_exp = v["screened_helmholtz_dirichlet_grounding"]
    sg_live = g.screened_grounding_proof()
    if abs(sg_live["max_dust_psi"] - sg_exp["max_dust_ring_psi"]) > 1e-5:
        errors.append(f"helmholtz:max_dust_psi {sg_live['max_dust_psi']}")
    if abs(sg_live["max_k55_psi"] - sg_exp["max_k55_bipartite_psi"]) > 1e-5:
        errors.append(f"helmholtz:max_k55_psi {sg_live['max_k55_psi']}")
    if abs(sg_live["min_newcomer_psi"] - sg_exp["min_honest_newcomer_psi"]) > 1e-5:
        errors.append(f"helmholtz:min_newcomer_psi {sg_live['min_newcomer_psi']}")
    if sg_live["permutation_drift"] >= sg_exp["permutation_drift_max_bound"]:
        errors.append(f"helmholtz:permutation_drift {sg_live['permutation_drift']}")

    # Link 4: NSMF Conductance Saturation
    ns = v["nsmf_conductance_saturation"]
    for fc in ns["flow_cases"]:
        got = fc["verified_humans"] * ns["nullifier_unit_capacity"] + fc["unverified_bots"] * ns["bot_capacity"]
        if abs(got - fc["expected_max_flow"]) > 1e-9:
            errors.append(f"nsmf:{fc['label']} got {got}")
    for cc in ns["conductance_cases"]:
        got = math.tanh(ns["tanh_gain"] * cc["phi_cut"])
        if abs(got - cc["expected_saturation"]) > 1e-5:
            errors.append(f"nsmf:conductance:{cc['label']} got {got}")

    # Link 5: Ville Supermartingale + Decayed Youden J
    vy = v["ville_youden_floor_compression"]
    wc = ville_wealth(vy["ville_clean_12_observations"], vy["mu0"], vy["bet_lambda"])
    wf = ville_wealth(vy["ville_fault_6_observations"], vy["mu0"], vy["bet_lambda"])
    if abs(wc - vy["expected_ville_clean_12_wealth"]) > 1e-5 or wc < vy["ville_rejection_threshold"]:
        errors.append(f"ville:clean_12 got {wc}")
    if abs(wf - vy["expected_ville_fault_6_wealth"]) > 1e-5:
        errors.append(f"ville:fault_6 got {wf}")
    for ec in vy["evaluator_cases"]:
        dec_j = hw.compute_decayed_canary_youden_j(
            [{"tp": ec["tp"], "fn": ec["fn"], "tn": ec["tn"], "fp": ec["fp"]}],
            gamma=vy["gamma_decay"],
            psi_fp=vy["psi_fp"],
            j_min=vy["j_min"],
        )
        raw_j = sim.v53_youden_canary_gate(ec["tp"], ec["tn"], ec["fp"], ec["fn"], j_min=vy["j_min"])
        if abs(dec_j["j_hat"] - ec["expected_decayed_j_hat"]) > 1e-5 or dec_j["verdict"] != ec["expected_verdict"]:
            errors.append(f"youden:decayed:{ec['label']} got {dec_j}")
        if abs(raw_j["youden_j"] - ec["expected_raw_youden_j"]) > 1e-6:
            errors.append(f"youden:raw:{ec['label']} got {raw_j}")

    # Link 6: ERC-8183 Gram Determinant Sponsor Independence
    gr = v["erc8183_gram_sponsor_independence"]
    for gc in gr["cases"]:
        det = gram_determinant_3x3(gc["vectors"])
        if det <= gr["gram_det_epsilon"]:
            verdict, code = "VETO", "ERR_COLLUSIVE_SPONSOR_RING"
        elif gc["evaluator_floor_bp"] < gr["min_evaluator_floor_bp"]:
            verdict, code = "VETO", "ERR_EVALUATOR_FLOOR_TOO_LOW"
        else:
            verdict, code = "ALLOW", "OK"
        if abs(det - gc["expected_gram_det"]) > 1e-9 or verdict != gc["expected_verdict"] or code != gc["expected_code"]:
            errors.append(f"gram:{gc['label']} got det={det} verdict={verdict} code={code}")

    # Link 7: 168h CVaR + HbsRiverSignal eta_t
    cv = v["cvar_168h_hbs_river_eta"]
    cont = g.pool3_continuity(cv["hopper_case"]["s_min_usdc"], cv["hopper_case"]["twab_7d_usdc"])
    if abs(cont - cv["hopper_case"]["expected_continuity_factor"]) > 1e-9 or not (cont < cv["hopper_case"]["upper_bound"]):
        errors.append(f"cvar:continuity got {cont}")
    if sim.pool3_i_active_poc(cv["idle_reserve_case"]["balance_usdc"], cv["idle_reserve_case"]["active_poc_count"]) != 0.0:
        errors.append("cvar:idle_reserve_i_active_poc != 0")
    if set(cv["clean_bands_eta_t"].values()) != {1.0} or cv["d_eta_d_band"] != 0.0:
        errors.append("cvar:clean bands eta_t must be constant 1.0")

    # Link 8: v5.4 uint256 6-bucket conservation + ePoST + newcomer cap
    v54 = v["v54_uint256_6bucket_conservation"]
    ref = v54["reference_epoch"]
    ep = sim.v54_pool1_comining_epoch_wei(
        e_p1_wei=int(ref["e_p1_wei"]),
        frontier_weights_micros=ref["frontier_weights_micros"],
        heritage_weights_micros=ref["heritage_weights_micros"],
        eta_by_wallet_bps=ref["eta_by_wallet_bps"],
        active_gen_age_by_wallet=ref["active_gen_age_by_wallet"],
    )
    if str(ep["drift_wei"]) != "0":
        errors.append(f"v54:drift {ep['drift_wei']}")
    for k, exp_s in ref["expected_buckets_wei"].items():
        if str(ep["buckets_wei"][k]) != exp_s:
            errors.append(f"v54:bucket:{k} got {ep['buckets_wei'][k]} != {exp_s}")
    for k, exp_s in ref["expected_burn_counters_wei"].items():
        if str(ep["burn_counters_wei"][k]) != exp_s:
            errors.append(f"v54:burn:{k} got {ep['burn_counters_wei'][k]} != {exp_s}")
    epost = sim.v53_epost_available_earned(660_000.0, 0.0)
    if epost != 0.0:
        errors.append(f"v54:epost got {epost}")
    cap_new = sim.v54_anti_hit_and_run_weight_cap_micros(
        v54["anti_hit_and_run_cap"]["w_base_micros"],
        v54["anti_hit_and_run_cap"]["newcomer"]["floor_bp"],
        v54["anti_hit_and_run_cap"]["newcomer"]["n_eff"],
    )
    ratio_new = cap_new / v54["anti_hit_and_run_cap"]["w_base_micros"]
    if cap_new != v54["anti_hit_and_run_cap"]["newcomer"]["expected_cap_micros"] or not (
        ratio_new < v54["anti_hit_and_run_cap"]["newcomer"]["strict_upper_bound"]
    ):
        errors.append(f"v54:newcomer_cap got {cap_new} ratio={ratio_new}")
    cap_live = sim.v54_anti_hit_and_run_weight_cap_micros(
        v54["anti_hit_and_run_cap"]["w_base_micros"],
        v54["anti_hit_and_run_cap"]["live_multi_epoch_probe"]["floor_bp"],
        v54["anti_hit_and_run_cap"]["live_multi_epoch_probe"]["n_eff"],
    )
    cap_vet = sim.v54_anti_hit_and_run_weight_cap_micros(
        v54["anti_hit_and_run_cap"]["w_base_micros"],
        v54["anti_hit_and_run_cap"]["veteran"]["floor_bp"],
        v54["anti_hit_and_run_cap"]["veteran"]["n_eff"],
    )
    if cap_live != v54["anti_hit_and_run_cap"]["live_multi_epoch_probe"]["expected_cap_micros"]:
        errors.append(f"v54:live_probe got {cap_live}")
    if not (cap_new < cap_live < cap_vet):
        errors.append(f"v54:cap_monotonicity failed {cap_new} < {cap_live} < {cap_vet}")

    fw = v54["epost_firewall_and_quorum_draft"]
    if fw["zone_a_inside_tandahbs_pot"]["uses_balance_of"] is not False:
        errors.append("epost:zone_a uses_balance_of must be false")
    for c in fw["zone_a_inside_tandahbs_pot"]["cases"]:
        e_net = max(0, int(c["cumulative_earned_poc_wei"]) - int(c["cumulative_slashed_poc_wei"]))
        if str(e_net) != c["expected_e_net_wei"]:
            errors.append(f"epost:zone_a:{c['label']} got {e_net}")
    s0_wei = int(fw["zone_b_post_train2_pool1_quorum_draft"]["s0_wei"])
    max_seats = int(fw["zone_b_post_train2_pool1_quorum_draft"]["max_active_seats"])
    for c in fw["zone_b_post_train2_pool1_quorum_draft"]["cases"]:
        e_net = max(0, int(c["cumulative_earned_poc_wei"]) - int(c["cumulative_slashed_poc_wei"]))
        enc = int(c["encumbered_stake_wei"])
        avail = max(0, min(int(c["balance_wei"]), e_net) - enc)
        lock = int(c["lease_lock_wei"])
        seats = int(c["active_seats"])
        sw = round(1.0 + 0.25 * math.log(1.0 + (avail / 1e18) / (s0_wei / 1e18)), 6)
        if seats >= max_seats:
            verdict, code, enc_next, seats_next = "REJECT", "ERR_MAX_ACTIVE_SEATS_EXCEEDED", enc, seats
        elif avail < lock:
            verdict, code, enc_next, seats_next = "REJECT", "ERR_INSUFFICIENT_AVAILABLE_EARNED", enc, seats
        else:
            verdict, code, enc_next, seats_next = "ALLOW", "OK", enc + lock, seats + 1
        if (
            verdict != c["expected_verdict"]
            or code != c["expected_code"]
            or str(avail) != c["expected_available_earned_wei"]
            or str(enc_next) != c["expected_encumbered_next_wei"]
            or seats_next != c["expected_active_seats_next"]
            or abs(sw - c["expected_sortition_weight"]) > 1e-5
        ):
            errors.append(f"epost:zone_b:{c['label']} mismatch")
    if v54["mechanism_invariants_v53_v54"]["count"] != 7:
        errors.append("v54:mechanism_invariants_count != 7")
    if v54["comms_3f_invariants"]["stage0_queue_weight"] != 0 or v54["comms_3f_invariants"]["pii_bytes_onchain_or_git"] != 0:
        errors.append("v54:comms_3f_invariants mismatch")

    return {
        "ok": not errors,
        "schema": v["schema"],
        "vectors_sha256": sha256,
        "links_verified": 8,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify canonical PoT x PoC v5.4 test vectors")
    parser.add_argument("--self-test", action="store_true", help="Run full 8-link verification")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)
    res = verify_vectors()
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"POT_POC_V54_VECTORS: {'PASS' if res['ok'] else 'FAIL'} ({res['links_verified']}/8 links, sha256={res['vectors_sha256'][:16]}...)")
        for err in res["errors"]:
            print(f"  - {err}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
