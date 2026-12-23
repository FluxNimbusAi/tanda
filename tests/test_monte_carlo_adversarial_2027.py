#!/usr/bin/env python3
"""Tests for scripts/monte_carlo_adversarial_2027.py and 27/27 whitepaper proofs."""
import importlib.util
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MC_PATH = ROOT / "scripts" / "monte_carlo_adversarial_2027.py"
VERIFIER_PATH = ROOT / "scripts" / "verify_whitepaper_theorems.py"

spec = importlib.util.spec_from_file_location("mc2027", MC_PATH)
mc2027 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc2027)


class MonteCarlo2027Tests(unittest.TestCase):
    def test_500_trial_determinism_and_zero_breaches(self):
        r1 = mc2027.run_gauntlet(seed=20270118, trials=500)
        r2 = mc2027.run_gauntlet(seed=20270118, trials=500)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["total_breaches"], 0)
        self.assertEqual(r1["result_sha256"], r2["result_sha256"])
        for name in ("sybil_swarm", "wash_ring", "pool1_flood", "whale_injection", "cartel_slashing"):
            self.assertEqual(r1["regimes"][name]["breaches"], 0)

    def test_27_whitepaper_theorems_pass(self):
        res = subprocess.run([sys.executable, str(VERIFIER_PATH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)
        self.assertIn("Ran 27 tests", res.stderr + res.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
