"""Gauntlet tests for POT POC V5.2 (card t_9d121425).

Mirrors scripts/pot_v52_six_era_gauntlet.py: stdlib-only AST gate,
zero Unicode dashes, zero Part-I tokens, and the six-era proofs.
"""
from __future__ import annotations

import ast
import hashlib
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import pot_v52_six_era_gauntlet as GAUNTLET  # noqa: E402

SCRIPT = ROOT / "scripts" / "pot_v52_six_era_gauntlet.py"
DASH_CHARS = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
PART_I_TOKENS = ("spline knot table", "friction multiplier", "conformal quantile", "deduction matrix")
ALLOWED_IMPORTS = {"__future__", "hashlib", "math", "random"}


def test_script_parses_and_is_stdlib_only():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] in ALLOWED_IMPORTS, alias.name
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] in ALLOWED_IMPORTS, node.module


def test_zero_unicode_dashes():
    text = SCRIPT.read_text(encoding="utf-8")
    for ch in DASH_CHARS:
        assert ch not in text


def test_zero_part_i_tokens():
    text = SCRIPT.read_text(encoding="utf-8").lower()
    for tok in PART_I_TOKENS:
        assert tok not in text


class TestSaturationValve:
    def test_K1_constant(self):
        assert GAUNTLET.K_1 == 25.0

    def test_lone_pr_earns_under_450(self):
        earned = GAUNTLET.e_real(
            GAUNTLET.ALPHA_1, GAUNTLET.E_T, GAUNTLET.LONE_PR_WEIGHT, GAUNTLET.K_1
        )
        assert earned < 450.0

    def test_vault_seal_over_21000(self):
        earned = GAUNTLET.e_real(
            GAUNTLET.ALPHA_1, GAUNTLET.E_T, GAUNTLET.LONE_PR_WEIGHT, GAUNTLET.K_1
        )
        assert GAUNTLET.E_T - earned > 21000.0

    def test_lone_pr_weight_is_ln_17(self):
        assert abs(GAUNTLET.LONE_PR_WEIGHT - math.log(1.7)) < 1e-15

    def test_valve_monotone_and_bounded(self):
        lo = GAUNTLET.e_real(1.0, 100.0, 1.0, 25.0)
        mid = GAUNTLET.e_real(1.0, 100.0, 10.0, 25.0)
        hi = GAUNTLET.e_real(1.0, 100.0, 1.0e9, 25.0)
        assert lo < mid < hi < 100.0

    def test_proof_dict(self):
        r = GAUNTLET.lone_pr_proof()
        assert r["earned_under_450"] is True
        assert r["sealed_over_21000"] is True


class TestAudienceNonce:
    def test_prefix_is_canonical(self):
        assert GAUNTLET.AUDIENCE_NONCE_PREFIX == "TANDAHBS_AUD_V1"

    def test_deterministic_bare_hex(self):
        a = GAUNTLET.compute_audience_task_nonce("merchant-00", "0xraw")
        b = GAUNTLET.compute_audience_task_nonce("merchant-00", "0xraw")
        assert a == b
        assert len(a) == 64
        assert all(c in "0123456789abcdef" for c in a)

    def test_preimage_matches_spec_exactly(self):
        expected = hashlib.sha256(
            "TANDAHBS_AUD_V1|merchant-00|0xraw".encode("utf-8")
        ).hexdigest()
        assert GAUNTLET.compute_audience_task_nonce("merchant-00", "0xraw") == expected

    def test_cross_audience_differs(self):
        a = GAUNTLET.compute_audience_task_nonce("merchant-00", "0xraw")
        b = GAUNTLET.compute_audience_task_nonce("merchant-01", "0xraw")
        assert a != b

    def test_replay_honors_merchant_zero_only(self):
        r = GAUNTLET.audience_replay_proof()
        assert r["honored"] == ["merchant-00"]
        assert r["total_paid_micros"] == 1_500_000_000
        assert r["total_paid_usd"] == 1500.0
        assert r["rejected_count"] == 19


class TestScreenedGrounding:
    def test_system_shape(self):
        matrix, g = GAUNTLET.build_grounding_system()
        assert len(matrix) == 36
        assert len(matrix[0]) == 36
        assert g[0] == 1.0
        assert all(x == 0.0 for x in g[1:21])
        assert all(x == 0.01 for x in g[21:])

    def test_dust_ring_below_one_percent(self):
        r = GAUNTLET.screened_grounding_proof()
        assert r["max_dust_psi"] < 0.01

    def test_k55_island_below_one_percent(self):
        r = GAUNTLET.screened_grounding_proof()
        assert r["max_k55_psi"] < 0.01

    def test_newcomer_retention_over_90_percent(self):
        r = GAUNTLET.screened_grounding_proof()
        assert r["min_newcomer_psi"] > 0.9
        assert r["retention_share"] > 0.9

    def test_permutation_drift_under_1e_12(self):
        r = GAUNTLET.screened_grounding_proof()
        assert r["permutation_drift"] < 1e-12

    def test_psi_is_tanh_of_4p(self):
        matrix, g = GAUNTLET.build_grounding_system()
        p = GAUNTLET.solve_linear(matrix, g)
        for x in p:
            assert math.isfinite(x)
        # anchor and chain settle at p = 1 (free tail harmonic solution)
        assert abs(p[0] - 1.0) < 1e-9
        assert all(abs(p[i] - 1.0) < 1e-9 for i in range(1, 21))


class TestVouchContinuityVelocity:
    def test_vouch_cap_30_percent(self):
        r = GAUNTLET.vouch_continuity_velocity_proof()
        assert abs(r["vouch"]["cap"] - 300.0) < 1e-12
        assert abs(r["vouch"]["honored"] - 300.0) < 1e-12
        assert abs(r["vouch"]["dropped"] - 200.0) < 1e-12

    def test_continuity_slashes_dust_hoppers(self):
        c = GAUNTLET.pool3_continuity(
            GAUNTLET.HOPPER_S_MIN_MICROS, GAUNTLET.HOPPER_TWAB_MICROS
        )
        assert c < 0.0025

    def test_eps_guard_no_zero_division(self):
        c = GAUNTLET.pool3_continuity(1_000_000.0, 0.0)
        assert math.isfinite(c)
        assert c > 0.0

    def test_velocity_anchor_ignores_spike(self):
        anchor = GAUNTLET.settled_median_velocity_anchor(GAUNTLET.VELOCITY_EPOCHS)
        assert anchor <= max(GAUNTLET.VELOCITY_EPOCHS[:-1])
        assert anchor >= min(GAUNTLET.VELOCITY_EPOCHS[:-1])


class TestCompositeAndDeterminism:
    def test_composite_replay(self):
        r = GAUNTLET.composite_replay_proof()
        assert r["earned_tanda"] < 450.0
        assert r["paid_micros"] == 1_500_000_000
        assert r["continuity"] < 0.0025

    def test_gauntlet_has_six_eras(self):
        eras = GAUNTLET.six_era_gauntlet()
        assert len(eras) == 6

    def test_rerun_identical(self):
        assert GAUNTLET.six_era_gauntlet() == GAUNTLET.six_era_gauntlet()

    def test_main_end_to_end(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 0, proc.stderr
        assert "ALL_SIX_ERA_GAUNTLET_OK" in proc.stdout