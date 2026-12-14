import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from scientific_split_engine import (  # noqa: E402
    USDC_DECIMALS,
    WLD_DECIMALS,
    allocate_deterministic_split,
    allocate_itemized_receipt,
    evaluate_psychophysics_and_ceremony,
    format_atomic_amount,
    lint_human_financial_copy,
    parse_atomic_amount,
    run_selftest,
    simplify_debt_graph,
)


class TestScientificSplitEngine(unittest.TestCase):
    def test_selftest_matrix(self) -> None:
        self.assertEqual(run_selftest(), 0)

    def test_integer_only_rule_rejects_floats_and_negatives(self) -> None:
        with self.assertRaises(TypeError):
            parse_atomic_amount(12.34)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            parse_atomic_amount(True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            parse_atomic_amount("-5.00")
        with self.assertRaises(ValueError):
            parse_atomic_amount("1.1234567", USDC_DECIMALS)

    def test_round_robin_penny_determinism_conserves_across_cycle(self) -> None:
        peers = ["p1", "p2", "p3", "p4", "p5", "p6", "p7"]
        total = parse_atomic_amount("100.00")
        acc = {p: 0 for p in peers}
        for idx in range(7):
            split = allocate_deterministic_split(total, peers, circle_id="roommates-7", split_index=idx)
            self.assertEqual(sum(split["shares_atomic"].values()), total)
            for p, v in split["shares_atomic"].items():
                acc[p] += v
        self.assertEqual(acc, {p: 100_000_000 for p in peers})

    def test_proportional_itemized_tax_and_tip(self) -> None:
        rec = allocate_itemized_receipt(
            {
                "alice": parse_atomic_amount("10.00"),
                "bob": parse_atomic_amount("30.00"),
                "carol": parse_atomic_amount("60.00"),
            },
            tax_atomic=parse_atomic_amount("8.00"),
            tip_atomic=parse_atomic_amount("12.00"),
            circle_id="bistro",
        )
        self.assertEqual(rec["totals_atomic"]["alice"], parse_atomic_amount("12.00"))
        self.assertEqual(rec["totals_atomic"]["bob"], parse_atomic_amount("36.00"))
        self.assertEqual(rec["totals_atomic"]["carol"], parse_atomic_amount("72.00"))
        self.assertEqual(rec["grand_total_atomic"], parse_atomic_amount("120.00"))

    def test_min_cash_flow_simplification_six_members(self) -> None:
        obligations = [
            {"debtor": "a", "creditor": "b", "amount_atomic": 45_000_000, "bill_id": "f1"},
            {"debtor": "b", "creditor": "c", "amount_atomic": 30_000_000, "bill_id": "f2"},
            {"debtor": "c", "creditor": "a", "amount_atomic": 15_000_000, "bill_id": "f3"},
            {"debtor": "d", "creditor": "e", "amount_atomic": 60_000_000, "bill_id": "f4"},
            {"debtor": "e", "creditor": "f", "amount_atomic": 20_000_000, "bill_id": "f5"},
            {"debtor": "f", "creditor": "d", "amount_atomic": 25_000_000, "bill_id": "f6"},
            {"debtor": "b", "creditor": "e", "amount_atomic": 10_000_000, "bill_id": "f7"},
        ]
        res = simplify_debt_graph(obligations)
        self.assertLessEqual(res["simplified_transfer_count"], 5)
        self.assertEqual(res["max_transfers_bound"], 5)
        self.assertEqual(format_atomic_amount(sum(res["net_balances_atomic"].values())), "0.00")

    def test_calibrated_positive_friction_and_copy_linter(self) -> None:
        sub_hundred = evaluate_psychophysics_and_ceremony(amount_atomic_usdc=parse_atomic_amount("99.99"))
        at_hundred = evaluate_psychophysics_and_ceremony(amount_atomic_usdc=parse_atomic_amount("100.00"))
        self.assertEqual(sub_hundred["ceremony_mode"], "instant_biometric_tap")
        self.assertEqual(at_hundred["ceremony_mode"], "tactile_hold_to_confirm")
        self.assertEqual(at_hundred["hold_duration_ms"], 1200)

        leaked_wm = "Guaranteed " + "yi" + "eld with group st" + "reaks and zero gwei!"
        bad = lint_human_financial_copy(leaked_wm)
        self.assertFalse(bad["ok"])
        cats = {item["category"] for item in bad["violations"]}
        self.assertIn("invisible_chain_leak", cats)
        self.assertIn("watermark_violation", cats)
        self.assertIn("ssot_violation", cats)

        wld_amt = parse_atomic_amount("2.75", WLD_DECIMALS)
        self.assertEqual(format_atomic_amount(wld_amt, WLD_DECIMALS), "2.75")


if __name__ == "__main__":
    unittest.main()
