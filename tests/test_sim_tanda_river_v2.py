#!/usr/bin/env python3
"""Unit tests for scripts/sim_tanda_river_v2.py invariants."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sim_tanda_river_v2 as sim  # noqa: E402


class SimTandaRiverV2Tests(unittest.TestCase):
    def test_all_invariants_hold_and_json_matches(self) -> None:
        res = sim.run_all()
        self.assertTrue(res["all_invariants_passed"], f"Failed invariant(s): {res['invariants']}")
        for key, val in res["invariants"].items():
            self.assertTrue(val, f"Invariant {key} returned False")

        # Verify committed report artifact matches deterministic calculation
        report_path = ROOT / "docs" / "TANDA_RIVER_V2_SIM_RESULTS.json"
        self.assertTrue(report_path.exists(), "docs/TANDA_RIVER_V2_SIM_RESULTS.json must exist")
        on_disk = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(on_disk["scale_regimes"], res["scale_regimes"])
        self.assertEqual(on_disk["invariants"], res["invariants"])

    def test_pioneer_wash_unprofitable_and_planetary_bounded(self) -> None:
        r5 = sim.simulate_scale_snapshot(name="p5", n_active=5, v_net_usdc=500.0)
        self.assertLess(r5["pioneer_wash_roi"], 1.0)
        self.assertGreater(r5["weekly_spring_tanda"], 10.0)
        self.assertLess(r5["weekly_spring_tanda"], 100.0)

        r5m = sim.simulate_scale_snapshot(name="p5m", n_active=5_000_000, v_net_usdc=5_000_000_000.0)
        self.assertLessEqual(r5m["weekly_spring_tanda"], sim.H_WEEKLY_DECAY * sim.INITIAL_RIVER_RESERVE + 1e-6)
        self.assertLessEqual(r5m["gini_active"], 0.30)
        self.assertLessEqual(r5m["gini_with_blocked_sybils"], 0.35)

    def test_oscillation_zero_extra_and_trickle_conservation(self) -> None:
        osc = sim.simulate_band_oscillation_attack()
        self.assertEqual(osc["band_oscillation_extra_mint"], 0.0)
        tr = sim.simulate_trickle_cadence()
        self.assertAlmostEqual(tr["sum_earned"], tr["sum_released"], places=3)
        self.assertEqual(tr["epoch_8_idle_release"], 0.0)

    def test_gini_matches_direct_pairwise_formula(self) -> None:
        sample = [0.0, 0.0, 1.5, 4.0, 4.0, 12.0, 25.0]
        n = len(sample)
        tot = sum(sample)
        pairwise = sum(abs(a - b) for a in sample for b in sample) / (2 * n * tot)
        grouped = sim.gini_grouped([(1.0, v) for v in sample])
        self.assertAlmostEqual(grouped, pairwise, places=9)
        # 99 zero + 1 hundred must equal 0.99 (NOT ~0.01)
        self.assertAlmostEqual(sim.gini_grouped([(99.0, 0.0), (1.0, 100.0)]), 0.99, places=6)


if __name__ == "__main__":
    unittest.main()
