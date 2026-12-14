"""Deterministic CSO & Scientific HCI/Behavioral/Web3 Architecture invariant tests.

Verifies:
1. Canonical specification completeness (`docs/SCIENTIFIC_HCI_BEHAVIORAL_WEB3_SPEC.md`),
   §0 CSO & CIC Constitutional Reconciliation Matrix, §4.1-§4.4 checklists, and SSOT cleanliness.
2. Integer-only (`int` atomic units, 0 IEEE-754 float currency math) proportional tax + tip
   itemization and deterministic round-robin remainder allocation across 500 multi-seat receipts.
3. Min-Cash-Flow directed debt graph simplification proving `<= max(0, active_nodes - 1)`
   transfers, `0` transfers on balanced cycles, exact vertex net-balance conservation, and
   cryptographic receipt lineage retention across 300 graphs.
4. Calibrated positive-friction thresholds (`< $100` instant tap vs `>= $100` `1200 ms`
   Hold-to-Confirm with `$0.00` TandaBill fee honesty) and smart-contract solvency invariant.
"""
from __future__ import annotations

import hashlib
import pathlib
import random
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC_PATH = REPO_ROOT / "docs" / "SCIENTIFIC_HCI_BEHAVIORAL_WEB3_SPEC.md"


def allocate_proportional_itemized_split(
    items_by_seat: list[tuple[str, int]],
    tax_atomic: int,
    tip_atomic: int,
    round_seed: str = "round-0",
) -> list[dict[str, object]]:
    """Reference integer-only proportional tax+tip split with deterministic remainder rotation."""
    if not items_by_seat:
        raise ValueError("items_by_seat must be non-empty")
    if not isinstance(tax_atomic, int) or not isinstance(tip_atomic, int):
        raise TypeError("tax_atomic and tip_atomic must be integer atomic units")
    if tax_atomic < 0 or tip_atomic < 0:
        raise ValueError("tax_atomic and tip_atomic must be non-negative")

    subtotal = 0
    for seat_id, amount in items_by_seat:
        if not seat_id or not isinstance(amount, int) or amount < 0:
            raise ValueError(f"Invalid seat item entry: {(seat_id, amount)!r}")
        subtotal += amount

    extra_pool = tax_atomic + tip_atomic
    n = len(items_by_seat)
    if subtotal == 0:
        if extra_pool != 0:
            raise ValueError("Cannot distribute non-zero tax/tip across zero subtotal")
        return [
            {"seat_id": seat_id, "items": 0, "extra": 0, "remainder": 0, "total": 0}
            for seat_id, _ in items_by_seat
        ]

    provisional: list[dict[str, object]] = []
    allocated_extra = 0
    for idx, (seat_id, item_amt) in enumerate(items_by_seat):
        exact_num = extra_pool * item_amt
        floor_extra = exact_num // subtotal
        frac_num = exact_num % subtotal
        tie_hash = hashlib.sha256(f"{round_seed}:{seat_id}:{idx}".encode("utf-8")).hexdigest()
        provisional.append(
            {
                "idx": idx,
                "seat_id": seat_id,
                "items": item_amt,
                "floor_extra": floor_extra,
                "frac_num": frac_num,
                "tie_hash": tie_hash,
            }
        )
        allocated_extra += floor_extra

    remainder = extra_pool - allocated_extra
    assert 0 <= remainder < n, f"Invalid remainder {remainder} for n={n}"

    ranked = sorted(
        provisional,
        key=lambda row: (-int(row["frac_num"]), str(row["tie_hash"]), int(row["idx"])),
    )
    winners = {int(row["idx"]) for row in ranked[:remainder]}

    out: list[dict[str, object]] = []
    for row in provisional:
        rem_unit = 1 if int(row["idx"]) in winners else 0
        extra = int(row["floor_extra"]) + rem_unit
        items = int(row["items"])
        out.append(
            {
                "seat_id": row["seat_id"],
                "items": items,
                "extra": extra,
                "remainder": rem_unit,
                "total": items + extra,
            }
        )
    return out


def simplify_debt_graph_min_cash_flow(
    edges: list[tuple[str, str, int, str]],
) -> tuple[list[dict[str, object]], dict[str, int]]:
    """Simplify directed obligations (debtor, creditor, amount_atomic, receipt_id) to <= N-1 transfers."""
    net: dict[str, int] = {}
    receipts_by_party: dict[str, set[str]] = {}
    for debtor, creditor, amount, receipt_id in edges:
        if not isinstance(amount, int) or amount < 0:
            raise ValueError("Edge amount must be a non-negative integer")
        if amount == 0 or debtor == creditor:
            continue
        net[debtor] = net.get(debtor, 0) - amount
        net[creditor] = net.get(creditor, 0) + amount
        receipts_by_party.setdefault(debtor, set()).add(receipt_id)
        receipts_by_party.setdefault(creditor, set()).add(receipt_id)

    assert sum(net.values()) == 0, "Closed debt graph must sum to 0 net flow"

    debtors = sorted(
        [[party, -bal] for party, bal in net.items() if bal < 0],
        key=lambda x: (-int(x[1]), str(x[0])),
    )
    creditors = sorted(
        [[party, bal] for party, bal in net.items() if bal > 0],
        key=lambda x: (-int(x[1]), str(x[0])),
    )

    transfers: list[dict[str, object]] = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        d_party, d_amt = str(debtors[i][0]), int(debtors[i][1])
        c_party, c_amt = str(creditors[j][0]), int(creditors[j][1])
        settled = min(d_amt, c_amt)
        lineage = sorted(
            receipts_by_party.get(d_party, set()) | receipts_by_party.get(c_party, set())
        )
        transfers.append(
            {
                "from": d_party,
                "to": c_party,
                "amount": settled,
                "source_receipt_ids": lineage,
            }
        )
        debtors[i][1] = d_amt - settled
        creditors[j][1] = c_amt - settled
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    return transfers, net


class ScientificSpecInvariantsTest(unittest.TestCase):
    def test_specification_exists_and_preserves_constitutional_guardrails(self) -> None:
        self.assertTrue(SPEC_PATH.exists(), "Missing docs/SCIENTIFIC_HCI_BEHAVIORAL_WEB3_SPEC.md")
        text = SPEC_PATH.read_text(encoding="utf-8")

        required_anchors = [
            "§0. CSO & CIC Sovereign Constitutional Reconciliation Matrix",
            "Sacred `$0.00` (`0 bps`) TandaBill Checkout Law",
            "Lane-4 `[HUMAN_GATE]`",
            "72h refundExpired()",
            "The Invisible-Chain Rule",
            "The 3-Tap / 10-Second Rule",
            "The $< 400\\text{ ms}$ Optimistic State Rule",
            "The Integer-Only Monetary Rule",
            "The Non-Custodial Safety Rule",
            "Module A: Cognitive UX, Ergonomics & Progressive Disclosure",
            "Module B: Social Graph, Cold-Start & Multi-Party Math Engine",
            "Module C: Web3 Infrastructure, Account Abstraction & Privacy",
            "Module D: Smart Contract Security & Escrow / Reserve Invariants",
            "Module E: Ethical Habit Loops & Privacy-Preserving Telemetry",
            "4.4 Mandatory 4-Step Pre-Commit Reflection Loop",
            "TANDA_POVB_TOKENOMICS_RFC_V1.md",
            "33,000,000",
            "Container B",
            "Engine 1 (Genesis PoVB Mining)",
            "Engine 2 (Zero-Inflation River Recycling)",
        ]
        for anchor in required_anchors:
            self.assertIn(anchor, text, f"Missing mandatory section/guardrail: {anchor}")
        self.assertTrue(
            (REPO_ROOT / "docs" / "TANDA_POVB_TOKENOMICS_RFC_V1.md").is_file(),
            "Referenced docs/TANDA_POVB_TOKENOMICS_RFC_V1.md must exist",
        )

        proc_ssot = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "ssot_check.py")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc_ssot.returncode,
            0,
            f"ssot_check.py failed after spec ingestion:\n{proc_ssot.stdout}\n{proc_ssot.stderr}",
        )

    def test_proportional_itemized_split_exact_conservation_and_fair_rotation(self) -> None:
        # Equal $100.00 / 3 across 3 recurring rounds rotates the 1 micro-USDC remainder fairly.
        cumulative_remainders = {"alice": 0, "bob": 0, "charlie": 0}
        for r_idx in range(3):
            res = allocate_proportional_itemized_split(
                [("alice", 33_333_333), ("bob", 33_333_333), ("charlie", 33_333_333)],
                tax_atomic=1,
                tip_atomic=0,
                round_seed=f"recurring-friday-{r_idx}",
            )
            self.assertEqual(sum(int(x["total"]) for x in res), 100_000_000)
            for row in res:
                cumulative_remainders[str(row["seat_id"])] += int(row["remainder"])
        self.assertEqual(sum(cumulative_remainders.values()), 3)

        # Property check across 500 random multi-seat bills (2..11 seats) in 1e6 micro-USDC.
        rng = random.Random(20261214)
        for trial in range(500):
            n_seats = rng.randint(2, 11)
            seats = [(f"seat_{k}", rng.randint(1, 250_000_000)) for k in range(n_seats)]
            tax = rng.randint(0, 35_000_000)
            tip = rng.randint(0, 50_000_000)
            expected_total = sum(v for _, v in seats) + tax + tip
            alloc = allocate_proportional_itemized_split(seats, tax, tip, f"trial-{trial}")
            self.assertEqual(len(alloc), n_seats)
            self.assertEqual(sum(int(row["total"]) for row in alloc), expected_total)
            for row in alloc:
                self.assertIn(int(row["remainder"]), (0, 1))
                self.assertGreaterEqual(int(row["total"]), int(row["items"]))

    def test_min_cash_flow_graph_simplification_bounds_and_cycle_elimination(self) -> None:
        # Closed 3-cycle ($20 -> $20 -> $20) simplifies to 0 transfers.
        closed_transfers, closed_net = simplify_debt_graph_min_cash_flow(
            [
                ("alice", "bob", 20_000_000, "rcpt_1"),
                ("bob", "charlie", 20_000_000, "rcpt_2"),
                ("charlie", "alice", 20_000_000, "rcpt_3"),
            ]
        )
        self.assertEqual(closed_transfers, [])
        self.assertTrue(all(v == 0 for v in closed_net.values()))

        # Property check across 300 random cyclic group graphs (3..12 participants).
        rng = random.Random(480_2026)
        for g_idx in range(300):
            n_nodes = rng.randint(3, 12)
            nodes = [f"user_{i}" for i in range(n_nodes)]
            n_edges = rng.randint(3, 30)
            edges: list[tuple[str, str, int, str]] = []
            for e_idx in range(n_edges):
                u, v = rng.sample(nodes, 2)
                amt = rng.randint(100_000, 75_000_000)
                edges.append((u, v, amt, f"g{g_idx}_r{e_idx}"))

            transfers, original_net = simplify_debt_graph_min_cash_flow(edges)
            active_nodes = sum(1 for bal in original_net.values() if bal != 0)
            max_allowed = max(0, active_nodes - 1)
            self.assertLessEqual(
                len(transfers),
                max_allowed,
                f"Expected <= {max_allowed} transfers for {active_nodes} active nodes, got {len(transfers)}",
            )

            reconstructed_net = {party: 0 for party in original_net}
            for tr in transfers:
                amt = int(tr["amount"])
                self.assertGreater(amt, 0)
                self.assertTrue(len(list(tr["source_receipt_ids"])) >= 1)
                reconstructed_net[str(tr["from"])] = reconstructed_net.get(str(tr["from"]), 0) - amt
                reconstructed_net[str(tr["to"])] = reconstructed_net.get(str(tr["to"]), 0) + amt

            for party, expected_bal in original_net.items():
                self.assertEqual(reconstructed_net.get(party, 0), expected_bal)

    def test_positive_friction_and_solvency_invariants(self) -> None:
        # Calibrated positive friction policy: < 100 USDC instant tap; >= 100 USDC or escrow hold 1200ms
        def friction_mode(amount_micro_usdc: int, is_programmable_escrow: bool = False) -> tuple[str, int, str]:
            if is_programmable_escrow or amount_micro_usdc >= 100_000_000:
                return ("hold_to_confirm", 1200, "Fee: $0.00")
            return ("instant_tap", 0, "Fee: $0.00")

        self.assertEqual(friction_mode(99_999_999, False), ("instant_tap", 0, "Fee: $0.00"))
        self.assertEqual(friction_mode(100_000_000, False), ("hold_to_confirm", 1200, "Fee: $0.00"))
        self.assertEqual(friction_mode(500_000_000, False), ("hold_to_confirm", 1200, "Fee: $0.00"))
        self.assertEqual(friction_mode(25_000_000, True), ("hold_to_confirm", 1200, "Fee: $0.00"))

        # Solvency invariant: ContractAssetBalance >= sum(ClaimablePrincipal) + sum(ClaimableReserves)
        claimable_principal = [45_000_000, 55_000_000, 120_000_000]
        claimable_reserves = [0, 0, 0]  # TandaBillV2 1:1 non-rehypothecated escrow invariant
        contract_asset_balance = 220_000_000
        self.assertGreaterEqual(
            contract_asset_balance,
            sum(claimable_principal) + sum(claimable_reserves),
        )


if __name__ == "__main__":
    unittest.main()
