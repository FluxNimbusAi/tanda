#!/usr/bin/env python3
"""Regression tests for scripts/contribution_tracker.py and bridge/COMMUNITY_CONTRIBUTIONS.json."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import contribution_tracker as ct  # noqa: E402


class ContributionTrackerTests(unittest.TestCase):
    def test_committed_ledger_is_valid(self) -> None:
        ok, errors, data = ct.validate_ledger(ROOT / "bridge" / "COMMUNITY_CONTRIBUTIONS.json")
        self.assertTrue(ok, f"Ledger errors: {errors}")
        self.assertGreaterEqual(len(data["contributions"]), 4)
        self.assertEqual(data["sovereign_custody"]["core_owner"], "FluxNimbusAi")
        self.assertEqual(data["sovereign_custody"]["fresh_wallet_reset_advantage_usdc"], 0)

    def test_selftests_pass(self) -> None:
        self.assertEqual(ct.run_selftests(verbose=False), 0)

    def test_founder_and_fresh_wallet_symmetry(self) -> None:
        _, _, data = ct.validate_ledger(ROOT / "bridge" / "COMMUNITY_CONTRIBUTIONS.json")
        contrib_wallet = ct.compute_wallet_contribution_score(
            "0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b", data["contributions"]
        )
        fresh_wallet = ct.compute_wallet_contribution_score(
            "0x000000000000000000000000000000000000dEaD", data["contributions"]
        )
        founder_wallet = ct.compute_wallet_contribution_score(
            ct.FOUNDER_EXCLUDED, data["contributions"]
        )
        self.assertEqual(contrib_wallet["preview_band"], "B2")
        self.assertEqual(contrib_wallet["human_cap_usdc"], 250)
        self.assertFalse(fresh_wallet["banned"])
        self.assertEqual(fresh_wallet["preview_band"], "B1")
        self.assertEqual(fresh_wallet["reset_advantage_usdc"], 0)
        self.assertTrue(founder_wallet["founder_excluded"])


if __name__ == "__main__":
    unittest.main()
