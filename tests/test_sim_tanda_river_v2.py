#!/usr/bin/env python3
"""Unit tests for scripts/sim_tanda_river_v2.py (TANDA River v2.1) invariants."""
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

        report_path = ROOT / "docs" / "TANDA_RIVER_V2_SIM_RESULTS.json"
        self.assertTrue(report_path.exists(), "docs/TANDA_RIVER_V2_SIM_RESULTS.json must exist")
        on_disk = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(on_disk["scale_regimes"], res["scale_regimes"])
        self.assertEqual(on_disk["invariants"], res["invariants"])

    def test_break_a_twap_dampener_invariant_across_prices(self) -> None:
        sweep = sim.simulate_price_sweep_wash_check()
        self.assertTrue(sweep["phase1_zero_fee_mvp_shadow_only"])
        self.assertEqual(sweep["phase1_extractable_market_usd"], 0.0)
        self.assertLess(sweep["max_wash_roi_across_prices"], 1.0)
        for row in sweep["phase2_price_sweep"]:
            self.assertLess(row["pioneer_wash_roi"], 1.0)

        r5m = sim.simulate_scale_snapshot(name="p5m", n_active=5_000_000, v_net_usdc=5_000_000_000.0)
        self.assertLessEqual(r5m["weekly_spring_tanda"], sim.H_WEEKLY_DECAY * sim.INITIAL_RIVER_RESERVE + 1e-6)
        self.assertLessEqual(r5m["gini_active"], 0.30)
        self.assertLessEqual(r5m["gini_with_blocked_sybils"], 0.35)

    def test_break_b_coalition_and_repeat_split_decay(self) -> None:
        coal = sim.simulate_coalition_capture_attack()
        self.assertLess(coal["coalition_wash_roi"], 1.0)
        w_one = sim.human_work_weight([(500.0, 1)], band=3)
        w_split10 = sim.human_work_weight([(500.0, 10)], band=3)
        self.assertLess(w_split10, w_one)

    def test_break_c_staggered_3wk_ring_cancels_to_zero(self) -> None:
        ring = sim.simulate_staggered_ring_attack()
        self.assertEqual(ring["wk1_single_epoch_net"], 1500.0)
        self.assertEqual(ring["wk3_net_after_4wk_cycle_netting"], 0.0)
        self.assertEqual(ring["cycle_flow_canceled_usdc"], 4500.0)

    def test_challenge_1_viral_fifo_zero_lost_climbs(self) -> None:
        fifo = sim.simulate_viral_ascent_fifo()
        self.assertEqual(fifo["partial_haircuts"], 0)
        self.assertEqual(fifo["lost_climbs"], 0)
        self.assertEqual(fifo["total_bitmap_set"], fifo["expected_total_climbers"])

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
        self.assertAlmostEqual(sim.gini_grouped([(99.0, 0.0), (1.0, 100.0)]), 0.99, places=6)


if __name__ == "__main__":
    unittest.main()
