import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crown_token_deflation_sim import (  # noqa: E402
    BISTANDER_CAPS_USDC,
    FOUNDER_WALLET,
    HBA_SPONSOR_CAPS_USDC,
    TOTAL_SUPPLY,
    simulate_crown_50yr_deflation,
    simulate_world_poh_retention_funnel,
)


class TestCrownTokenDeflation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = simulate_crown_50yr_deflation(years=50)

    def test_all_ten_crown_invariants_pass(self) -> None:
        self.assertTrue(self.report["all_invariants_passed"], self.report["invariants"])
        self.assertEqual(len(self.report["invariants"]), 10)
        self.assertTrue(all(self.report["invariants"].values()))

    def test_supply_strictly_capped_and_monotonically_deflationary(self) -> None:
        cps = self.report["checkpoints"]
        self.assertEqual(cps[0]["epoch"], 0)
        self.assertEqual(cps[0]["effective_supply_tanda"], TOTAL_SUPPLY)
        self.assertEqual(cps[0]["cumulative_burned_tanda"], 0.0)
        prev = TOTAL_SUPPLY
        for cp in cps:
            self.assertLessEqual(cp["effective_supply_tanda"], prev)
            self.assertAlmostEqual(
                cp["unallocated_reserve_tanda"]
                + cp["committed_unclaimed_tanda"]
                + cp["pol_unseeded_tanda"]
                + cp["circulating_plus_pool_tanda"]
                + cp["cumulative_burned_tanda"],
                TOTAL_SUPPLY,
                delta=0.05,
            )
            prev = cp["effective_supply_tanda"]
        self.assertLess(self.report["summary"]["max_conservation_error_tanda"], 1e-6)
        self.assertLess(cps[-1]["effective_supply_tanda"], TOTAL_SUPPLY)
        self.assertGreater(self.report["summary"]["year_50_weekly_human_flow_tanda"], 0.0)
        self.assertGreater(self.report["summary"]["total_jubilee_recycled_tanda"], 0.0)

    def test_world_poh_cultural_funnel_and_zero_insider(self) -> None:
        funnel = simulate_world_poh_retention_funnel()
        self.assertEqual(funnel["sacred_checkout_tanda_required"], 0)
        self.assertEqual(funnel["standalone_bot_river_drawn"], 0.0)
        self.assertEqual(funnel["bistander_haircut_tanda"], 0.0)
        self.assertEqual(funnel["lifetime_ascent_total_tanda"], 480)
        self.assertEqual(BISTANDER_CAPS_USDC, {"B1": 25.0, "B2": 100.0, "B3": 300.0, "B4": 500.0, "B5": 500.0})
        self.assertEqual(HBA_SPONSOR_CAPS_USDC, {"B1": 0.0, "B2": 0.0, "B3": 150.0, "B4": 750.0, "B5": 2500.0})
        self.assertEqual(self.report["constants"]["founder_allocation_pct"], 0)
        self.assertEqual(self.report["constants"]["founder_excluded_wallet"], FOUNDER_WALLET)
        self.assertFalse(self.report["constants"]["mint_selector_exists"])
        self.assertTrue(self.report["constants"]["burn_selector_exists"])


if __name__ == "__main__":
    unittest.main()
