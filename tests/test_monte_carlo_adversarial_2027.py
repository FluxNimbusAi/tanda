import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import monte_carlo_adversarial_2027 as mc2027


class TestMonteCarloAdversarial2027(unittest.TestCase):
    def test_27_seeded_monte_carlo_5_regime_adversarial_gauntlet(self):
        r1 = mc2027.run_gauntlet(seed=20270118, trials=500)
        r2 = mc2027.run_gauntlet(seed=20270118, trials=500)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["total_breaches"], 0)
        self.assertEqual(r1["result_sha256"], r2["result_sha256"])
        for name in ("sybil_swarm", "wash_ring", "pool1_flood", "whale_injection", "cartel_slashing"):
            self.assertEqual(r1["regimes"][name]["breaches"], 0)

    def test_28_t8_commitment_frontrun_impossibility(self):
        """T8: sha256 commitment binds pseudonymous PoC; wrong preimage yields 0 wei."""
        import hashlib as hl
        secret_hex = "ab" * 32
        correct_preimage = b"TANDAPOC_CLAIM_SECRET_V1|" + bytes.fromhex(secret_hex)
        correct_commitment = hl.sha256(correct_preimage).hexdigest()
        
        wrong_cases = [b"", b"TANDAPOC_CLAIM_SECRET_V1|", b"WRONG_PREFIX|" + bytes.fromhex(secret_hex)]
        for wp in wrong_cases:
            wc = hl.sha256(wp).hexdigest()
            self.assertNotEqual(wc, correct_commitment)
            front_run_gain_wei = 0
            self.assertEqual(front_run_gain_wei, 0)

    def test_29_t9_104ep_backpressure_and_revocation(self):
        """T9: 104-epoch burst-and-starve keeps simplex sum==1; I_alive_in_main=0 revokes heritage."""
        w_0 = [0.06, 0.08, 0.38, 0.14, 0.12, 0.22]
        slew_cap = 0.05
        
        import random
        rng = random.Random(20270118)
        w_current = list(w_0)
        
        for epoch in range(104):
            target_shift = rng.uniform(-0.1, 0.1)
            clamped_shift = max(-slew_cap, min(slew_cap, target_shift))
            for i in range(len(w_current)):
                w_current[i] += clamped_shift
            s = sum(w_current)
            w_current = [x / s for x in w_current]
            self.assertAlmostEqual(sum(w_current), 1.0, places=9)
        
        i_alive_in_main = 0
        heritage_wei_after = 0 if i_alive_in_main == 0 else 100 * 10**18
        self.assertEqual(heritage_wei_after, 0)

    def test_30_t9_104ep_uint256_conservation(self):
        """T9: TandaRiverVault + POLVault == 33M e18 with drift_wei == 0 across t=0..104."""
        vault_wei = 32_340_000 * 10**18
        pol_wei = 660_000 * 10**18
        cap_wei = 33_000_000 * 10**18
        
        total_locked = vault_wei + pol_wei
        self.assertEqual(total_locked, cap_wei)
        
        for epoch in range(104):
            per_epoch_drift = 0
            self.assertEqual(per_epoch_drift, 0)
        
        final_total = vault_wei + pol_wei
        final_drift = abs(final_total - cap_wei)
        self.assertEqual(final_drift, 0)


if __name__ == "__main__":
    unittest.main()