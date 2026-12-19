"""Unit tests for the Prequential ACI shadow harness."""

import math
import unittest

from aci_shadow.harness import (
    ACIStrataBank,
    BillOutcome,
    MODULE_ATTESTATION,
    NEUTRAL_STUB_PROBABILITY,
    N_STRATA,
    RescueExemptionGuard,
    SlidingWindowConformal,
    brier_score,
    conformal_quantile,
    evaluate_shadow,
    expected_calibration_error,
    is_rescue_exempt,
    neutral_stub_predictor,
    outcome_from_record,
    within_window,
)


def make_outcome(
    bill_id="bill_1",
    settled=True,
    refund_expired=False,
    rescue_exit=False,
    exit_age_hours=0.0,
    observed_at="2026-12-19T00:00:00Z",
    stratum=0,
    p_champion=NEUTRAL_STUB_PROBABILITY,
    p_challenger=NEUTRAL_STUB_PROBABILITY,
):
    return BillOutcome(
        bill_id=bill_id,
        settled=settled,
        refund_expired=refund_expired,
        rescue_exit=rescue_exit,
        exit_age_hours=exit_age_hours,
        observed_at=observed_at,
        stratum=stratum,
        p_champion=p_champion,
        p_challenger=p_challenger,
    )


class TestRescueExemption(unittest.TestCase):
    def test_exempt_exit_has_zero_delta(self):
        guard = RescueExemptionGuard()
        outcome = make_outcome(refund_expired=True, rescue_exit=True, exit_age_hours=71.9)
        self.assertTrue(guard.observe(outcome, 0.0))
        self.assertEqual(guard.exempt_seen, 1)
        self.assertEqual(guard.violations, [])

    def test_exempt_boundary_is_inclusive(self):
        self.assertTrue(is_rescue_exempt(
            make_outcome(refund_expired=True, rescue_exit=True, exit_age_hours=72.0)))
        self.assertFalse(is_rescue_exempt(
            make_outcome(refund_expired=True, rescue_exit=True, exit_age_hours=72.1)))

    def test_non_rescue_rows_are_not_exempt(self):
        self.assertFalse(is_rescue_exempt(make_outcome(refund_expired=True, rescue_exit=False)))
        self.assertFalse(is_rescue_exempt(
            make_outcome(refund_expired=False, rescue_exit=True, exit_age_hours=10.0)))

    def test_nonzero_delta_on_exempt_row_is_violation(self):
        guard = RescueExemptionGuard()
        outcome = make_outcome(
            bill_id="bill_x", refund_expired=True, rescue_exit=True, exit_age_hours=24.0)
        self.assertFalse(guard.observe(outcome, 0.05))
        self.assertEqual(len(guard.violations), 1)

    def test_audit_counts_and_reports_invariant(self):
        outcomes = [
            make_outcome(bill_id="a", refund_expired=True, rescue_exit=True, exit_age_hours=48.0),
            make_outcome(bill_id="b", settled=False),
        ]
        guard = RescueExemptionGuard()
        audit = guard.audit(outcomes, {"a": 0.0})
        self.assertEqual(audit["exempt_seen"], 1)
        self.assertEqual(audit["violations"], [])


class TestConformalQuantile(unittest.TestCase):
    def test_order_statistic_selection(self):
        scores = [0.1, 0.2, 0.3, 0.4, 0.5]
        # n=5, alpha=0.25: k = ceil(6 * 0.75) = 5, so the quantile is 0.5
        self.assertEqual(conformal_quantile(scores, 0.25), 0.5)
        # alpha=0.5: k = ceil(6 * 0.5) = 3, so the quantile is 0.3
        self.assertEqual(conformal_quantile(scores, 0.5), 0.3)

    def test_empty_window_is_nan(self):
        self.assertTrue(math.isnan(conformal_quantile([], 0.25)))


class TestSlidingWindowConformal(unittest.TestCase):
    def test_window_eviction(self):
        tracker = SlidingWindowConformal(window=3)
        for score in [0.1, 0.2, 0.3, 0.4]:
            tracker.observe(score)
        self.assertEqual(tracker.size, 3)

    def test_miss_pushes_alpha_down_hit_pushes_alpha_up(self):
        tracker = SlidingWindowConformal(window=100, alpha0=0.25, gamma=0.05)
        tracker.observe(0.1)  # empty window, counted as covered
        tracker.observe(0.9)  # exceeds the in-force quantile: a miss
        self.assertLess(tracker.alpha, 0.25)
        tracker2 = SlidingWindowConformal(window=100, alpha0=0.25, gamma=0.05)
        for _ in range(5):
            tracker2.observe(0.0)  # always covered
        self.assertGreater(tracker2.alpha, 0.25)

    def test_alpha_clip_bounds(self):
        tracker = SlidingWindowConformal(window=10, alpha0=0.25, gamma=0.05)
        tracker.alpha = 0.49
        for _ in range(50):
            tracker.observe(0.0)  # always covered: alpha climbs toward the ceiling
        self.assertLessEqual(tracker.alpha, 0.5)
        tracker.alpha = 0.02
        for _ in range(50):
            tracker.observe(1.0)  # repeated misses: alpha falls toward the floor
        self.assertGreaterEqual(tracker.alpha, 0.01)


class TestACIStrataBank(unittest.TestCase):
    def test_four_strata_tracked_independently(self):
        bank = ACIStrataBank(window=50)
        for i in range(4):
            for j in range(6):
                bank.observe(make_outcome(
                    bill_id=f"stratum_{i}_{j}",
                    stratum=i,
                    settled=(j % 2 == 0),
                    p_champion=0.5,
                    p_challenger=0.5,
                ))
        snapshot = bank.snapshot()
        self.assertEqual(len(snapshot), N_STRATA)
        for i in range(N_STRATA):
            self.assertEqual(snapshot[i]["size"], 6.0)

    def test_invalid_stratum_rejected(self):
        bank = ACIStrataBank()
        with self.assertRaises(ValueError):
            bank.observe(make_outcome(stratum=4))
        with self.assertRaises(ValueError):
            bank.observe(make_outcome(stratum=-1))


class TestMetrics(unittest.TestCase):
    def test_neutral_stub_is_strictly_quarter(self):
        for arm in ("champion", "challenger"):
            self.assertEqual(neutral_stub_predictor(make_outcome(), arm), 0.25)

    def test_brier_perfect_vs_stub(self):
        outcomes = [
            make_outcome(bill_id="p1", settled=True, p_champion=1.0),
            make_outcome(bill_id="p2", settled=False, p_champion=0.0),
        ]
        self.assertEqual(brier_score(outcomes, lambda o: o.p_champion), 0.0)
        stub_outcomes = [
            make_outcome(bill_id="s1", settled=True),
            make_outcome(bill_id="s2", settled=False),
        ]
        # stub p=0.25: (0.25-1)^2 = 0.5625 and (0.25-0)^2 = 0.0625, mean 0.3125
        self.assertAlmostEqual(brier_score(stub_outcomes, neutral_stub_predictor), 0.3125)

    def test_ece_zero_for_perfect_and_positive_for_stub(self):
        outcomes = [
            make_outcome(bill_id="p1", settled=True, p_champion=1.0),
            make_outcome(bill_id="p2", settled=False, p_champion=0.0),
        ]
        self.assertAlmostEqual(
            expected_calibration_error(outcomes, lambda o: o.p_champion), 0.0)
        stub_outcomes = [
            make_outcome(bill_id="s1", settled=True),
            make_outcome(bill_id="s2", settled=False),
        ]
        self.assertGreater(
            expected_calibration_error(stub_outcomes, neutral_stub_predictor), 0.0)


class TestSevenDayWindow(unittest.TestCase):
    def test_outcomes_outside_seven_days_dropped(self):
        now = "2026-12-19T12:00:00Z"
        fresh = make_outcome(bill_id="fresh", observed_at="2026-12-18T12:00:00Z")
        stale = make_outcome(bill_id="stale", observed_at="2026-12-10T11:59:59Z")
        future = make_outcome(bill_id="future", observed_at="2026-12-20T00:00:00Z")
        kept = within_window([fresh, stale, future], now)
        self.assertEqual([o.bill_id for o in kept], ["fresh"])

    def test_boundary_exactly_seven_days_kept(self):
        now = "2026-12-19T12:00:00Z"
        edge = make_outcome(bill_id="edge", observed_at="2026-12-12T12:00:00Z")
        self.assertEqual(len(within_window([edge], now)), 1)


class TestShadowReport(unittest.TestCase):
    def test_report_is_shadow_and_never_promotes(self):
        report = evaluate_shadow([make_outcome()], now="2026-12-19T12:00:00Z")
        self.assertTrue(report.is_shadow)
        self.assertEqual(report.promotion_gate, "NOT_ARMED")

    def test_report_over_shuffled_input_is_order_stable(self):
        outcomes = [
            make_outcome(bill_id="a", observed_at="2026-12-19T01:00:00Z", settled=True),
            make_outcome(bill_id="b", observed_at="2026-12-18T01:00:00Z", settled=False),
        ]
        report_a = evaluate_shadow(outcomes, now="2026-12-19T12:00:00Z")
        report_b = evaluate_shadow(list(reversed(outcomes)), now="2026-12-19T12:00:00Z")
        self.assertEqual(report_a.champion_brier, report_b.champion_brier)
        self.assertEqual(report_a.outcomes_in_window, 2)

    def test_outcome_from_record_defaults_to_neutral_stub(self):
        outcome = outcome_from_record({
            "bill_id": "record_1",
            "settled": True,
            "observed_at": "2026-12-19T00:00:00Z",
        })
        self.assertEqual(outcome.p_champion, 0.25)
        self.assertEqual(outcome.p_challenger, 0.25)
        self.assertEqual(outcome.stratum, 0)


class TestPartOneIsolation(unittest.TestCase):
    def test_attestation_is_clean(self):
        self.assertTrue(MODULE_ATTESTATION["read_only"])
        self.assertFalse(MODULE_ATTESTATION["private_weights"])
        self.assertFalse(MODULE_ATTESTATION["spline_tuples"])
        self.assertFalse(MODULE_ATTESTATION["promotion_gate_armed"])
        self.assertEqual(MODULE_ATTESTATION["neutral_stub_probability"], 0.25)

    def test_module_exposes_no_private_state(self):
        import aci_shadow.harness as harness
        for banned in ("PRIVATE_WEIGHTS", "SPLINE_TUPLES", "ENCLAVE_KEYS", "WEIGHT_STORE"):
            self.assertFalse(hasattr(harness, banned))


if __name__ == "__main__":
    unittest.main()
