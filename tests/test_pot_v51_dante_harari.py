"""Unit tests for the POT v5.1 Harari and Dante lane (card t_9d12141d).

Covers the Harari cross-cluster scale factor and three-pool PoC mass
integration (single-clique wash plateau, multi-cluster clean scaling),
the Dante Contrapasso kinematic extrapolation penalty with immediate
epistemic uncertainty widening, 100 percent prefunded Purgatorio rehab
with the dust-split and serial-reset properties, determinism, and the
stdlib-only gate.
"""

import ast
import os
import sys
import unittest

SCRIPTS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
)
sys.path.insert(0, SCRIPTS_DIR)

from pot_v51_dante_harari_sim import (  # noqa: E402
    CLEAN_POOL_BUILDERS_USDC_MICROS,
    CLEAN_POOL_ROOMMATES_USDC_MICROS,
    CONTRAPASSO_EXPONENT,
    CONTRAPASSO_THRESHOLD,
    EPISTEMIC_H_FLOOR,
    HARARI_CLUSTER_OFFSET,
    NPV_DISCOUNT_PER_EPOCH,
    REHAB_RESET_EPOCHS,
    RESET_COST_USDC_MICROS,
    REPAY_VALUE_USDC_MICROS,
    WASH_CREDIT_CAP_USDC_MICROS,
    dante_contrapasso_rounds,
    harari_multicluster_clean,
    harari_single_clique_wash,
    h_harari,
    lambda_extrap,
    p_extrap,
    poc_mass,
    purgatorio_dust_split,
    rehab_prefunded_npv,
    rehab_serial_reset_npv,
    run_all_scenarios,
    widen_h,
)

PLATEAU_MICROS = h_harari(1) * (
    CLEAN_POOL_BUILDERS_USDC_MICROS
    + CLEAN_POOL_ROOMMATES_USDC_MICROS
    + WASH_CREDIT_CAP_USDC_MICROS
)


class TestHarariScaleFactor(unittest.TestCase):
    def test_exact_values(self):
        cases = [
            (0, 0.0),
            (1, 1.0 / 3.0),
            (2, 0.5),
            (3, 0.6),
            (4, 2.0 / 3.0),
            (8, 0.8),
            (10, 10.0 / 12.0),
            (100, 100.0 / 102.0),
        ]
        for n, expected in cases:
            self.assertAlmostEqual(h_harari(n), expected, places=12)

    def test_offset_is_two(self):
        self.assertEqual(HARARI_CLUSTER_OFFSET, 2.0)
        self.assertEqual(h_harari(2), 0.5)  # 2 / (2 + 2)

    def test_strictly_increasing(self):
        values = [h_harari(n) for n in range(0, 64)]
        for a, b in zip(values, values[1:]):
            self.assertLess(a, b)

    def test_asymptotic_to_one(self):
        self.assertLess(h_harari(10 ** 9), 1.0)
        # 1 - h_harari(10**9) = 2/(10**9 + 2) = 2e-9, so the lower bound is 0.99999999 (1e-8).
        self.assertGreater(h_harari(10 ** 9), 0.99999999)

    def test_invalid_inputs(self):
        for bad in ("1", None, 1.5, True):
            with self.assertRaises(TypeError):
                h_harari(bad)
        with self.assertRaises(ValueError):
            h_harari(-1)


class TestThreePoolMass(unittest.TestCase):
    def test_exact_formula(self):
        n = 4
        expected = h_harari(n) * (100_000 + 200_000 + 50_000)
        self.assertAlmostEqual(poc_mass(100_000, 200_000, 50_000, n), expected, places=9)

    def test_all_three_pools_contribute(self):
        base = poc_mass(100_000, 100_000, 0, 2)
        self.assertGreater(poc_mass(100_000, 100_000, 100_000, 2), base)
        self.assertGreater(poc_mass(200_000, 100_000, 0, 2), base)
        self.assertGreater(poc_mass(100_000, 200_000, 0, 2), base)

    def test_wash_ceiling_binds(self):
        expected = h_harari(1) * WASH_CREDIT_CAP_USDC_MICROS
        self.assertAlmostEqual(poc_mass(0, 0, 10 ** 12, 1), expected, places=9)

    def test_clean_pools_uncapped(self):
        doubled = poc_mass(200_000, 100_000, 0, 3)
        single = poc_mass(100_000, 100_000, 0, 3)
        self.assertAlmostEqual(doubled / single, 1.5, places=9)

    def test_invalid_inputs(self):
        with self.assertRaises(TypeError):
            poc_mass("1", 0, 0, 1)
        with self.assertRaises(ValueError):
            poc_mass(-1, 0, 0, 1)


class TestSingleCliqueWashPlateau(unittest.TestCase):
    def setUp(self):
        self.rows = harari_single_clique_wash()

    def test_har_factor_frozen_at_one_third(self):
        for row in self.rows:
            self.assertEqual(row["n_clusters"], 1)
            self.assertAlmostEqual(row["h_harari"], 1.0 / 3.0, places=12)

    def test_mass_plateaus(self):
        self.assertAlmostEqual(self.rows[-1]["mass"], PLATEAU_MICROS, places=9)
        for row in self.rows[-3:]:
            self.assertAlmostEqual(row["mass"], PLATEAU_MICROS, places=9)

    def test_more_wash_volume_cannot_lift_the_plateau(self):
        longer = harari_single_clique_wash(rounds=16)
        self.assertAlmostEqual(longer[-1]["mass"], PLATEAU_MICROS, places=9)
        self.assertGreater(longer[-1]["wash_q"], 10 ** 9)

    def test_earlier_rounds_below_plateau(self):
        self.assertLess(self.rows[0]["mass"], PLATEAU_MICROS)
        self.assertLess(self.rows[2]["mass"], PLATEAU_MICROS)


class TestMultiClusterCleanScaling(unittest.TestCase):
    def setUp(self):
        self.rows = harari_multicluster_clean()

    def test_per_cluster_mass_strictly_increasing(self):
        values = [row["mass_per_cluster"] for row in self.rows]
        for a, b in zip(values, values[1:]):
            self.assertLess(a, b)

    def test_per_cluster_matches_formula(self):
        for row in self.rows:
            k = int(row["clusters"])
            expected = h_harari(k) * 75_000.0
            self.assertAlmostEqual(row["mass_per_cluster"], expected, places=9)

    def test_h_rising_with_clusters(self):
        values = [row["h_harari"] for row in self.rows]
        for a, b in zip(values, values[1:]):
            self.assertLess(a, b)
        self.assertAlmostEqual(values[-1], h_harari(8), places=12)

    def test_no_ceiling_on_clean_scaling(self):
        last = self.rows[-1]
        self.assertAlmostEqual(last["mass"], h_harari(8) * 8 * 75_000.0, places=9)


class TestContrapassoPenalty(unittest.TestCase):
    def test_threshold_and_exponent_constants(self):
        self.assertEqual(CONTRAPASSO_THRESHOLD, 1.15)
        self.assertEqual(CONTRAPASSO_EXPONENT, 2)

    def test_zero_at_and_below_the_knee(self):
        for lam in (-3.0, 0.0, 1.0, 1.149999, 1.15):
            self.assertEqual(p_extrap(lam), 0.0)

    def test_exact_penalty_values(self):
        self.assertAlmostEqual(p_extrap(1.25), 0.01, places=9)
        self.assertAlmostEqual(p_extrap(2.15), 1.0, places=9)
        self.assertAlmostEqual(p_extrap(3.5), 5.5225, places=9)

    def test_quadratic_scaling(self):
        low = p_extrap(1.25)   # 0.10 above the knee
        high = p_extrap(1.45)  # 0.30 above the knee
        self.assertAlmostEqual(high, low * 9.0, places=9)

    def test_invalid_inputs(self):
        with self.assertRaises(TypeError):
            p_extrap("1.5")
        with self.assertRaises(TypeError):
            p_extrap(True)


class TestLambdaExtrap(unittest.TestCase):
    def test_exact_ratio(self):
        self.assertAlmostEqual(lambda_extrap(400_000, 50_000, 1_000_000.0), 0.45, places=12)

    def test_denominator_floors_at_one(self):
        self.assertEqual(lambda_extrap(100, 0, 0.0), 100.0)

    def test_churn_only_counts(self):
        self.assertAlmostEqual(lambda_extrap(0, 3_000_000, 1_000_000.0), 3.0, places=12)

    def test_invalid_inputs(self):
        with self.assertRaises(TypeError):
            lambda_extrap("400", 0, 1.0)
        with self.assertRaises(ValueError):
            lambda_extrap(-1, 0, 1.0)


class TestEpistemicWidening(unittest.TestCase):
    def setUp(self):
        self.rows = dante_contrapasso_rounds()

    def test_calm_rounds_hold_the_floor(self):
        for row in self.rows[:3]:
            self.assertAlmostEqual(row["h_t"], EPISTEMIC_H_FLOOR, places=12)
            self.assertEqual(row["p_extrap"], 0.0)

    def test_spike_widens_immediately_by_the_penalty(self):
        spike = self.rows[3]
        self.assertGreater(spike["lambda_extrap"], CONTRAPASSO_THRESHOLD)
        self.assertAlmostEqual(
            spike["h_t"] - self.rows[2]["h_t"], spike["p_extrap"], places=12
        )

    def test_spike_values(self):
        spike = self.rows[3]
        self.assertAlmostEqual(spike["lambda_extrap"], 3.5, places=12)
        self.assertAlmostEqual(spike["p_extrap"], 5.5225, places=9)
        self.assertAlmostEqual(spike["h_t"], EPISTEMIC_H_FLOOR + 5.5225, places=9)

    def test_widening_holds_after_the_spike(self):
        self.assertEqual(self.rows[4]["h_t"], self.rows[3]["h_t"])
        self.assertEqual(self.rows[5]["h_t"], self.rows[3]["h_t"])

    def test_widen_h_is_additive(self):
        self.assertAlmostEqual(widen_h(0.5, 0.25), 0.75, places=12)


class TestPurgatorioRehab(unittest.TestCase):
    def test_dust_splits_cannot_clear_a_large_fault(self):
        result = purgatorio_dust_split(1_000_000, 400_000)
        self.assertFalse(result["fault_cleared"])
        self.assertEqual(result["escrow_micros"], 400_000)
        self.assertEqual(result["balance_remaining_micros"], 0)
        self.assertEqual(result["splits_used"], 400)

    def test_small_fault_clears_at_full_prefunding(self):
        result = purgatorio_dust_split(300_000, 400_000)
        self.assertTrue(result["fault_cleared"])
        self.assertEqual(result["escrow_micros"], 300_000)
        self.assertEqual(result["splits_used"], 300)
        self.assertEqual(result["balance_remaining_micros"], 100_000)

    def test_one_dust_short_stays_open(self):
        result = purgatorio_dust_split(300_000, 299_999)
        self.assertFalse(result["fault_cleared"])
        self.assertEqual(result["escrow_micros"], 299_999)

    def test_exact_prefund_clears(self):
        result = purgatorio_dust_split(300_000, 300_000)
        self.assertTrue(result["fault_cleared"])
        self.assertEqual(result["escrow_micros"], 300_000)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            purgatorio_dust_split(0, 1000)
        with self.assertRaises(ValueError):
            purgatorio_dust_split(1000, 0)
        with self.assertRaises(ValueError):
            purgatorio_dust_split(1000, 1000, dust_increment_micros=0)


class TestSerialResetNPV(unittest.TestCase):
    def test_reset_schedule_length_is_six(self):
        self.assertEqual(REHAB_RESET_EPOCHS, 6)

    def test_serial_resets_yield_negative_npv(self):
        self.assertLess(rehab_serial_reset_npv(), 0.0)

    def test_exact_annuity_value(self):
        expected = -sum(
            RESET_COST_USDC_MICROS / (1.0 + NPV_DISCOUNT_PER_EPOCH) ** t
            for t in range(1, REHAB_RESET_EPOCHS + 1)
        )
        self.assertAlmostEqual(rehab_serial_reset_npv(), expected, places=6)

    def test_more_resets_are_more_negative(self):
        self.assertLess(rehab_serial_reset_npv(reset_epochs=12), rehab_serial_reset_npv())

    def test_prefunded_path_is_positive(self):
        npv = rehab_prefunded_npv()
        self.assertGreater(npv, 0.0)
        self.assertAlmostEqual(
            npv, REPAY_VALUE_USDC_MICROS / (1.0 + NPV_DISCOUNT_PER_EPOCH), places=9
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            rehab_serial_reset_npv(reset_epochs=0)
        with self.assertRaises(ValueError):
            rehab_serial_reset_npv(reset_cost_micros=-1)
        with self.assertRaises(ValueError):
            rehab_prefunded_npv(repay_value_micros=0)


class TestDeterminismAndGate(unittest.TestCase):
    def test_bundle_is_deterministic(self):
        self.assertEqual(run_all_scenarios(), run_all_scenarios())

    def test_bundle_covers_all_lanes(self):
        bundle = run_all_scenarios()
        for key in (
            "single_clique_wash",
            "multicluster_clean",
            "contrapasso_rounds",
            "large_fault",
            "small_fault",
            "under_prefund",
            "reset_npv",
            "prefund_npv",
        ):
            self.assertIn(key, bundle)

    def test_module_imports_stdlib_only(self):
        path = os.path.join(SCRIPTS_DIR, "pot_v51_dante_harari_sim.py")
        with open(path, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        allowed = {"__future__", "math", "typing"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertIn(alias.name.split(".")[0], allowed)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    self.assertIn(node.module.split(".")[0], allowed)

    def test_no_part_i_enclave_weight_tokens(self):
        path = os.path.join(SCRIPTS_DIR, "pot_v51_dante_harari_sim.py")
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read().lower()
        self.assertNotIn("enclave", source)
        self.assertNotIn("spline", source)


if __name__ == "__main__":
    unittest.main()