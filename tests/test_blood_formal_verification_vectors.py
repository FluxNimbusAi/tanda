"""Tests for Blood v0.0.30 formal reference vectors (CCCLP v2.2, RCCL, snapSettleMath).

Verifies the deterministic oracle invariants:
(1) Zero wash promotions under Law A burst cap (+150 bp/wk ceiling).
(2) Zero bonus resurrection post-slash (HOLD_ADD_BONUS_ZERO_ON_SLASH).
(3) Dormant transition preserves lifetime_epochs without erasing history.
(4) 33:1 probation paydown reaches REDEEMED_HISTORICAL_SCAR.
(5) RCCL rebate <= c_basis_wei across 0..10^18 (non-minting cap).
(6) Key sacrifice counter strictly monotonic non-increasing (2 -> 1 -> 0).
(7) split_exact sum conservation across N=2..256 (zero atom drift, zero fee).
(8) Deterministic generate_100k_digest stability (bit-for-bit reproducible).
"""

import unittest

from benchmarks.blood_formal_verification.ccclp_rccl_reference_vectors import (
    CCCLP_STATES,
    DORMANT_AFTER_IDLE_WEEKS,
    LAW_A_WEEKLY_BURST_CEILING_BP,
    PROBATION_PAYDOWN_DENOMINATOR,
    PROBATION_PAYDOWN_NUMERATOR,
    RCCL_BPS_DENOMINATOR,
    RCCL_REBATE_NUMERATOR_BPS,
    SEED,
    CcclpInvariantError,
    CcclpLifecycle,
    Lcg64,
    apply_slash,
    fnv1a_64,
    generate_100k_digest,
    law_a_weekly_progress,
    rccl_rebate_wei,
    split_exact,
)


class TestLawABurstCeiling(unittest.TestCase):
    """(1) Zero wash promotions under Law A: weekly progress capped at +150 bp."""

    def test_ceiling_never_exceeded(self):
        lc = CcclpLifecycle(seed=SEED)
        for week in range(200):
            # Request wildly over the ceiling every week; progress must cap.
            lc.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP * 10)
            self.assertLessEqual(lc.seal_progress_bp,
                                 LAW_A_WEEKLY_BURST_CEILING_BP * (week + 1))

    def test_no_wash_promotion_without_legitimate_progress(self):
        # A lifecycle that never earns progress cannot reach sealed states.
        lc = CcclpLifecycle(seed=SEED)
        for _ in range(500):
            lc.step_week(requested_bp=0)
        self.assertEqual(lc.state, "BUILDING_ACTIVE")
        self.assertEqual(lc.seal_progress_bp, 0)

    def test_law_a_function_bounds(self):
        self.assertEqual(law_a_weekly_progress(0, 150), 150)
        self.assertEqual(law_a_weekly_progress(0, 999), LAW_A_WEEKLY_BURST_CEILING_BP)
        with self.assertRaises(CcclpInvariantError):
            law_a_weekly_progress(-1, 10)
        with self.assertRaises(CcclpInvariantError):
            law_a_weekly_progress(0, -10)


class TestSlashBonusZeroing(unittest.TestCase):
    """(2) Zero bonus resurrection post-slash."""

    def test_bonus_zeroed_immediately(self):
        lc = CcclpLifecycle(seed=SEED)
        lc.active_bonus_bp = 500
        new_state, bonus = apply_slash(lc.state)
        self.assertEqual(bonus, 0)
        # Subsequent weeks must not resurrect the bonus.
        for _ in range(10):
            new_state, bonus = apply_slash(new_state)
            self.assertEqual(bonus, 0)

    def test_step_week_slash_zeroes_bonus(self):
        lc = CcclpLifecycle(seed=SEED)
        lc.active_bonus_bp = 250
        lc.step_week(requested_bp=100, slashed=True)
        self.assertEqual(lc.active_bonus_bp, 0)


class TestDormantHistoryPreservation(unittest.TestCase):
    """(3) Dormant transition preserves lifetime_epochs without erasing history."""

    def test_dormant_after_13_idle_weeks(self):
        lc = CcclpLifecycle(seed=SEED)
        # Seal first (67 weeks at the +150 bp/wk Law A cap reaches 10000 bp).
        for _ in range(67):
            lc.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP)
        self.assertEqual(lc.state, "ACTIVE_SEALED_STEWARD")
        epochs_before = lc.lifetime_epochs
        history_len_before = len(lc.lifetime_history)
        # 13 idle weeks -> dormant.
        for _ in range(DORMANT_AFTER_IDLE_WEEKS):
            lc.step_week(requested_bp=0, idle=True)
        self.assertEqual(lc.state, "SEAL_PAUSED_DORMANT")
        # History and epochs preserved, never erased.
        self.assertGreaterEqual(lc.lifetime_epochs, epochs_before)
        self.assertGreaterEqual(len(lc.lifetime_history), history_len_before)

    def test_no_early_dormant(self):
        lc = CcclpLifecycle(seed=SEED)
        for _ in range(67):
            lc.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP)
        for _ in range(DORMANT_AFTER_IDLE_WEEKS - 1):
            lc.step_week(requested_bp=0, idle=True)
        self.assertNotEqual(lc.state, "SEAL_PAUSED_DORMANT")


class TestProbationPaydown(unittest.TestCase):
    """(4) 33:1 probation paydown reaches REDEEMED_HISTORICAL_SCAR."""

    def test_paydown_reaches_redeemed(self):
        lc = CcclpLifecycle(seed=SEED)
        for _ in range(67):
            lc.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP)
        scar = 3 * PROBATION_PAYDOWN_DENOMINATOR
        lc.enter_probation(scar_units=scar)
        self.assertEqual(lc.state, "PROBATION_REDEEMING")
        guard = 0
        while lc.state == "PROBATION_REDEEMING" and guard < 100:
            lc.paydown(PROBATION_PAYDOWN_NUMERATOR)
            guard += 1
        self.assertEqual(lc.state, "REDEEMED_HISTORICAL_SCAR")
        self.assertEqual(lc.scar_units, 0)

    def test_paydown_requires_probation_state(self):
        lc = CcclpLifecycle(seed=SEED)
        with self.assertRaises(CcclpInvariantError):
            lc.paydown(1)

    def test_paydown_requires_33_to_1(self):
        # 33 positive contribution units pay down exactly 1 scar unit.
        lc = CcclpLifecycle(seed=SEED)
        for _ in range(67):
            lc.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP)
        lc.enter_probation(scar_units=3)
        self.assertEqual(lc.state, "PROBATION_REDEEMING")
        # 32 units fall short of one scar unit: no change, still redeeming.
        lc.paydown(32)
        self.assertEqual(lc.scar_units, 3)
        self.assertEqual(lc.state, "PROBATION_REDEEMING")
        # The 33rd unit clears exactly one scar unit.
        lc.paydown(33)
        self.assertEqual(lc.scar_units, 2)


class TestRcclRebateCap(unittest.TestCase):
    """(5) RCCL rebate <= c_basis_wei across 0..10^18 (non-minting)."""

    def test_cap_holds_at_boundaries(self):
        for c in (0, 1, RCCL_BPS_DENOMINATOR - 1, RCCL_BPS_DENOMINATOR,
                  RCCL_REBATE_NUMERATOR_BPS, 2**63, 10**18):
            rebate = rccl_rebate_wei(c)
            self.assertLessEqual(rebate, c)

    def test_cap_holds_across_full_range(self):
        # Exhaustive small range plus deterministic sweep to 10^18.
        for c in range(0, 10001):
            self.assertLessEqual(rccl_rebate_wei(c), c)
        step = 10**18 // 9973
        for c in range(0, 10**18 + 1, max(step, 1)):
            self.assertLessEqual(rccl_rebate_wei(c), c)

    def test_negative_rejected(self):
        with self.assertRaises(CcclpInvariantError):
            rccl_rebate_wei(-1)


class TestKeySacrificeMonotonic(unittest.TestCase):
    """(6) Key sacrifice counter strictly monotonic non-increasing."""

    def test_two_to_one_to_zero(self):
        lc = CcclpLifecycle(seed=SEED)
        self.assertEqual(lc.keys_remaining, 2)
        self.assertEqual(lc.sacrifice_key(), 1)
        self.assertEqual(lc.sacrifice_key(), 0)
        with self.assertRaises(CcclpInvariantError):
            lc.sacrifice_key()

    def test_never_increases(self):
        lc = CcclpLifecycle(seed=SEED)
        prev = lc.keys_remaining
        for _ in range(2):
            cur = lc.sacrifice_key()
            self.assertLessEqual(cur, prev)
            prev = cur


class TestSplitExactConservation(unittest.TestCase):
    """(7) split_exact sum conservation across N=2..256."""

    def test_sum_conservation_all_seats(self):
        for n in range(2, 257):
            for total in (0, 1, n - 1, n, n + 1, 2 * n, 10**12 + n):
                shares = split_exact(total, n)
                self.assertEqual(len(shares), n)
                self.assertEqual(sum(shares), total)

    def test_remainder_distribution(self):
        # remainder = total % n goes +1 to the first remainder seats.
        shares = split_exact(7, 3)
        self.assertEqual(shares, [3, 2, 2])
        shares = split_exact(10, 4)
        self.assertEqual(shares, [3, 3, 2, 2])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            split_exact(10, 0)
        with self.assertRaises(ValueError):
            split_exact(-1, 3)


class TestDeterministicDigest(unittest.TestCase):
    """(8) Deterministic generate_100k_digest stability."""

    def test_lcg_determinism(self):
        a = Lcg64(SEED)
        b = Lcg64(SEED)
        for _ in range(1000):
            self.assertEqual(a.next(), b.next())

    def test_fnv1a_known_vector(self):
        # FNV-1a 64 of the empty string is the offset basis.
        self.assertEqual(fnv1a_64(b""), 0xCBF29CE484222325)
        # FNV-1a 64 of "a" is a well-known constant.
        self.assertEqual(fnv1a_64(b"a"), 0xAF63DC4C8601EC8C)

    def test_digest_stable(self):
        d1 = generate_100k_digest(count=1000, seed=SEED)
        d2 = generate_100k_digest(count=1000, seed=SEED)
        self.assertEqual(d1["sha256"], d2["sha256"])
        self.assertEqual(d1["fnv1a_64"], d2["fnv1a_64"])

    def test_digest_changes_with_seed(self):
        d1 = generate_100k_digest(count=100, seed=SEED)
        d2 = generate_100k_digest(count=100, seed=SEED + 1)
        self.assertNotEqual(d1["sha256"], d2["sha256"])

    def test_full_100k_digest_shape(self):
        d = generate_100k_digest(count=100000, seed=SEED)
        self.assertEqual(len(d["sha256"]), 64)
        self.assertEqual(len(d["fnv1a_64"]), 16)
        self.assertEqual(d["count"], 100000)


class TestReferenceVectorSet(unittest.TestCase):
    """Cross-check the full oracle vector set builds cleanly."""

    def test_build_reference_vectors(self):
        from benchmarks.blood_formal_verification.ccclp_rccl_reference_vectors import (
            build_reference_vectors,
        )
        v = build_reference_vectors()
        self.assertEqual(v["seed"], SEED)
        self.assertTrue(v["track1_ccclp_v2_2"]["rccl_rebate_cap_holds"])
        self.assertTrue(v["track1_ccclp_v2_2"]["lifetime_epochs_preserved"])
        self.assertEqual(v["track1_ccclp_v2_2"]["bonus_after_slash_bp"], 0)
        self.assertEqual(
            v["track1_ccclp_v2_2"]["final_state_after_paydown"],
            "REDEEMED_HISTORICAL_SCAR")
        self.assertTrue(v["track2_snapsettlemath"]["split_conservation_ok"])
        self.assertEqual(len(v["track2_snapsettlemath"]["digest"]["sha256"]), 64)

    def test_state_enum_complete(self):
        self.assertEqual(len(CCCLP_STATES), 5)


if __name__ == "__main__":
    unittest.main()