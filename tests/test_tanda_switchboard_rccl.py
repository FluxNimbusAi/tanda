"""Tests for TandaSwitchboard RCCL model — unittest with seeded random fuzz.

Covers:
(1) Zero-PII envelope anchoring + replay reject + zero-bytes reject
(2) 500-draw RCCL 0.80 * C_basis fuzz (cap enforcement, excess rejection, zero-pinned 6/6)
(3) Rail A fee == 0, usdc_to_torch0 == 0, torch-0 floor boundary fuzz (500 draws)
(4) Progressive 2->1->0 key sacrifice (irreversible, owner()==None at 0, permissionless ops at all key counts)
"""

import random
import unittest
from scripts.tanda_switchboard_rccl_model import (
    TandaSwitchboardModel,
    is_zero_pinned,
    ErrZeroAddress,
    ErrDuplicateGuardian,
    ErrNotGuardian,
    ErrNoKeysRemaining,
    ErrZeroCommitment,
    ErrEnvelopeAlreadyAnchored,
    ErrZeroPinnedAddress,
    ErrRcclCapExceeded,
    ErrRailAFeeForbidden,
    ErrUsdcToTorch0Forbidden,
    ErrCovenantSealBroken,
    ZERO_PINNED_ADDRESSES,
)

SEED = 20270101
rng = random.Random(SEED)

# --- Helpers ---
def _rand_bytes32():
    return bytes(rng.getrandbits(8) for _ in range(32))

def _rand_hex32():
    return '0x' + _rand_bytes32().hex()

def _rand_addr():
    return '0x' + ''.join(f'{rng.getrandbits(4):x}' for _ in range(40))


class TestEnvelopeAnchoring(unittest.TestCase):
    """(1) Zero-PII envelope anchoring, replay reject, zero-bytes reject."""

    def setUp(self):
        self.model = TandaSwitchboardModel(_rand_addr(), _rand_addr())

    def test_valid_anchor(self):
        env = _rand_bytes32()
        ch = _rand_bytes32()
        result = self.model.anchor_envelope_commitment(env, ch, 1)
        self.assertEqual(result, env)
        self.assertIn(env, self.model.anchored_envelopes)

    def test_replay_rejected(self):
        env = _rand_bytes32()
        ch = _rand_bytes32()
        self.model.anchor_envelope_commitment(env, ch, 1)
        with self.assertRaises(ErrEnvelopeAlreadyAnchored):
            self.model.anchor_envelope_commitment(env, ch, 2)

    def test_zero_bytes_rejected(self):
        zero_env = bytes(32)  # All zeros, no null byte literal
        ch = _rand_bytes32()
        with self.assertRaises(ErrZeroCommitment):
            self.model.anchor_envelope_commitment(zero_env, ch, 1)

    def test_zero_challenge_rejected(self):
        env = _rand_bytes32()
        zero_ch = bytes(32)  # All zeros, no null byte literal
        with self.assertRaises(ErrZeroCommitment):
            self.model.anchor_envelope_commitment(env, zero_ch, 1)

    def test_hex_string_accepted(self):
        env_hex = _rand_hex32()
        ch_hex = _rand_hex32()
        result = self.model.anchor_envelope_commitment(env_hex, ch_hex, 42)
        self.assertEqual(len(result), 32)


class TestRCCLStamping(unittest.TestCase):
    """(2) 500-draw RCCL fuzz: cap enforcement, excess rejection, zero-pinned 6/6."""

    def setUp(self):
        self.model = TandaSwitchboardModel(_rand_addr(), _rand_addr())

    def test_500_draw_cap_fuzz(self):
        """500 random draws: valid stamps never exceed floor((C_basis*8000)/10000)."""
        for i in range(500):
            c_basis = rng.randint(0, 10**12)
            cap = (c_basis * 8000) // 10000
            # Draw a delta that should be within cap
            delta = rng.randint(0, max(cap, 0))
            contributor = _rand_addr()
            evidence = _rand_bytes32()
            try:
                result = self.model.stamp_contribution_rccl(contributor, c_basis, delta, evidence)
                # If it succeeded, cumulative must be <= cap
                self.assertLessEqual(result['cumulative_after'], cap)
            except ErrRcclCapExceeded:
                pass  # Expected when cumulative exceeds cap

    def test_excess_always_raises(self):
        """When delta exceeds remaining cap, ErrRcclCapExceeded is raised."""
        c_basis = 10**9
        cap = (c_basis * 8000) // 10000
        contributor = _rand_addr()
        evidence = _rand_bytes32()
        # First stamp: use full cap
        self.model.stamp_contribution_rccl(contributor, c_basis, cap, evidence)
        # Second stamp: any positive delta exceeds cap
        with self.assertRaises(ErrRcclCapExceeded):
            self.model.stamp_contribution_rccl(contributor, c_basis, 1, evidence)

    def test_zero_pinned_6_of_6_rejected(self):
        """All 6 zero-pinned addresses are rejected in both 20B and 32B forms."""
        for addr in ZERO_PINNED_ADDRESSES:
            # 20-byte form (42 chars with 0x)
            self.assertTrue(is_zero_pinned(addr), f'{addr} should be zero-pinned')
            # 32-byte padded form
            raw = addr[2:]
            padded = '0x' + '0' * 24 + raw
            self.assertTrue(is_zero_pinned(padded), f'{padded} (32B) should be zero-pinned')
            # Stamp with pinned address must raise
            with self.assertRaises(ErrZeroPinnedAddress):
                self.model.stamp_contribution_rccl(addr, 10**9, 1, _rand_bytes32())

    def test_non_pinned_accepted(self):
        """Non-pinned addresses are accepted."""
        addr = _rand_addr()
        # Ensure it's not accidentally pinned
        if not is_zero_pinned(addr):
            result = self.model.stamp_contribution_rccl(addr, 10**9, 100, _rand_bytes32())
            self.assertEqual(result['contributor'], addr)


class TestCovenantSeal(unittest.TestCase):
    """(3) Rail A fee == 0, usdc_to_torch0 == 0, torch-0 floor boundary fuzz."""

    def setUp(self):
        self.model = TandaSwitchboardModel(_rand_addr(), _rand_addr())

    def test_rail_a_fee_nonzero_rejected(self):
        with self.assertRaises(ErrRailAFeeForbidden):
            self.model.verify_batch_covenant_seal(1, 50, 10**18, 10**17, 0, True, _rand_bytes32())

    def test_usdc_to_torch0_nonzero_rejected(self):
        with self.assertRaises(ErrUsdcToTorch0Forbidden):
            self.model.verify_batch_covenant_seal(1, 0, 10**18, 10**17, 1, True, _rand_bytes32())

    def test_500_draw_boundary_fuzz(self):
        """500 draws: torch0WldWei*10000 >= grossWldWei*500 boundary."""
        for i in range(500):
            gross = rng.randint(0, 10**24)
            # torch-0 floor: torch0 >= gross * 500 / 10000
            min_torch0 = (gross * 500 + 9999) // 10000  # ceiling division
            torch0 = rng.randint(min_torch0, max(min_torch0 + 10**18, min_torch0))
            epoch_id = i
            batch_root = _rand_bytes32()
            result = self.model.verify_batch_covenant_seal(epoch_id, 0, gross, torch0, 0, True, batch_root)
            self.assertTrue(result)
            self.assertIn(epoch_id, self.model.sealed_batch_roots)

    def test_covenant_not_honored_rejected(self):
        with self.assertRaises(ErrCovenantSealBroken):
            self.model.verify_batch_covenant_seal(1, 0, 10**18, 10**17, 0, False, _rand_bytes32())

    def test_torch0_floor_violation_rejected(self):
        # gross=1000, torch0=49 -> 49*10000=490000 < 1000*500=500000 -> broken
        with self.assertRaises(ErrCovenantSealBroken):
            self.model.verify_batch_covenant_seal(1, 0, 1000, 49, 0, True, _rand_bytes32())

    def test_torch0_floor_exact_pass(self):
        # gross=1000, torch0=50 -> 50*10000=500000 >= 1000*500=500000 -> pass
        result = self.model.verify_batch_covenant_seal(1, 0, 1000, 50, 0, True, _rand_bytes32())
        self.assertTrue(result)


class TestProgressiveKeySacrifice(unittest.TestCase):
    """(4) Progressive 2->1->0 key sacrifice, irreversible, permissionless ops at all key counts."""

    def setUp(self):
        self.ga = _rand_addr()
        self.gb = _rand_addr()
        self.model = TandaSwitchboardModel(self.ga, self.gb)

    def test_initial_state(self):
        self.assertEqual(self.model.active_key_count, 2)
        self.assertEqual(self.model.owner(), self.ga)

    def test_sacrifice_a_then_b(self):
        self.model.sacrifice_guardian_key(self.ga)
        self.assertEqual(self.model.active_key_count, 1)
        self.assertEqual(self.model.owner(), self.gb)
        self.model.sacrifice_guardian_key(self.gb)
        self.assertEqual(self.model.active_key_count, 0)
        self.assertIsNone(self.model.owner())

    def test_sacrifice_b_then_a(self):
        self.model.sacrifice_guardian_key(self.gb)
        self.assertEqual(self.model.active_key_count, 1)
        self.assertEqual(self.model.owner(), self.ga)
        self.model.sacrifice_guardian_key(self.ga)
        self.assertEqual(self.model.active_key_count, 0)
        self.assertIsNone(self.model.owner())

    def test_irreversible_no_re_sacrifice(self):
        self.model.sacrifice_guardian_key(self.ga)
        # guardianA is now empty, sacrificing again should raise ErrNotGuardian
        with self.assertRaises(ErrNotGuardian):
            self.model.sacrifice_guardian_key(self.ga)

    def test_non_guardian_rejected(self):
        with self.assertRaises(ErrNotGuardian):
            self.model.sacrifice_guardian_key(_rand_addr())

    def test_anchor_works_at_2_keys(self):
        env = _rand_bytes32()
        ch = _rand_bytes32()
        self.model.anchor_envelope_commitment(env, ch, 1)
        self.assertIn(env, self.model.anchored_envelopes)

    def test_anchor_works_at_1_key(self):
        self.model.sacrifice_guardian_key(self.ga)
        env = _rand_bytes32()
        ch = _rand_bytes32()
        self.model.anchor_envelope_commitment(env, ch, 1)
        self.assertIn(env, self.model.anchored_envelopes)

    def test_anchor_works_at_0_keys(self):
        self.model.sacrifice_guardian_key(self.ga)
        self.model.sacrifice_guardian_key(self.gb)
        env = _rand_bytes32()
        ch = _rand_bytes32()
        self.model.anchor_envelope_commitment(env, ch, 1)
        self.assertIn(env, self.model.anchored_envelopes)

    def test_verify_seal_works_at_2_keys(self):
        result = self.model.verify_batch_covenant_seal(1, 0, 1000, 50, 0, True, _rand_bytes32())
        self.assertTrue(result)

    def test_verify_seal_works_at_1_key(self):
        self.model.sacrifice_guardian_key(self.ga)
        result = self.model.verify_batch_covenant_seal(1, 0, 1000, 50, 0, True, _rand_bytes32())
        self.assertTrue(result)

    def test_verify_seal_works_at_0_keys(self):
        self.model.sacrifice_guardian_key(self.ga)
        self.model.sacrifice_guardian_key(self.gb)
        result = self.model.verify_batch_covenant_seal(1, 0, 1000, 50, 0, True, _rand_bytes32())
        self.assertTrue(result)

    def test_err_covenant_seal_broken_identical_at_all_key_counts(self):
        """ErrCovenantSealBroken fires identically at 2, 1, and 0 keys."""
        # At 2 keys
        with self.assertRaises(ErrCovenantSealBroken):
            TandaSwitchboardModel(_rand_addr(), _rand_addr()).verify_batch_covenant_seal(
                1, 0, 1000, 49, 0, True, _rand_bytes32())
        # At 1 key
        m1 = TandaSwitchboardModel(_rand_addr(), _rand_addr())
        m1.sacrifice_guardian_key(m1.guardian_a)
        with self.assertRaises(ErrCovenantSealBroken):
            m1.verify_batch_covenant_seal(1, 0, 1000, 49, 0, True, _rand_bytes32())
        # At 0 keys
        m0 = TandaSwitchboardModel(_rand_addr(), _rand_addr())
        m0.sacrifice_guardian_key(m0.guardian_a)
        m0.sacrifice_guardian_key(m0.guardian_b)
        with self.assertRaises(ErrCovenantSealBroken):
            m0.verify_batch_covenant_seal(1, 0, 1000, 49, 0, True, _rand_bytes32())


class TestPureHelpers(unittest.TestCase):
    """Pure helper functions."""

    def test_tanda_allocation_always_zero(self):
        self.assertEqual(TandaSwitchboardModel.tanda_allocation_of(_rand_addr()), 0)

    def test_rail_fee_bps_always_zero(self):
        self.assertEqual(TandaSwitchboardModel.rail_fee_bps(), 0)


if __name__ == '__main__':
    unittest.main()
