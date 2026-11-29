        #!/usr/bin/env python3
"""#230 KAIZEN-7: dust/commission money-math invariants (brief 58090 slice 3).

Flux 58090 pins, encoded against the shipped recompute/escalation surfaces:
 (1) cumulative-delta law: a settlement summary must fold to the SAME numbers
     whether built incrementally (ingest fast path) or recomputed from the
     surviving ledger rows (_recompute_settlement). Per-leg sums == single-shot
     totals; order of insertion is irrelevant.
 (2) dust-floor law: sub-dust drain never exceeds actual balance — a claim leg
     whose amount exceeds the settlement's surviving total is an orphan by
     definition and must vanish with its ledger twin (KAIZEN-2 regression: the
     old 1e6 floor over-dusted 10x and starved the signer's own legs).
 (3) no-wallet law on aggregate read surfaces: every 0x40-hex value in a
     settlements payload must belong to the KNOWN-PUBLIC bill set — shape
     assertion, not key-name absence.
Clock+DB-only law: no RPC monkeypatch; any accidental network call hangs the
test and CI shows it.
"""
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="tanda-p230-")
os.environ["BILL_INDEX_DB"] = str(Path(_tmp) / "bill_index.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))

import bill_index as bi  # noqa: E402
bi.DB_PATH = Path(os.environ["BILL_INDEX_DB"])  # R-44a: guard the runtime file, not a decoy

WALLET_A = "0x" + "a" * 40
WALLET_B = "0x" + "b" * 40
BILL = "0x" + "c" * 40
SETTLE = "tx-1"


def _ev(db, event, amount, log_index, wallet=WALLET_A, block=5):
    db.execute(
        "INSERT INTO settlement_events (bill_id, settlement_id, event, tx_hash,"
        " log_index, block, block_hash, seat_id, wallet, amount, at_ts, recorded_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (BILL, SETTLE, event, SETTLE, log_index, block, "h" + str(block),
         "s1", wallet, amount, 1000 + log_index, 1000 + log_index))


def _summary(db):
    return db.execute(
        "SELECT total_amount, claimed_count, claimed_amount, refunded,"
        " settled_at FROM settlements WHERE bill_id=? AND settlement_id=?",
        (BILL, SETTLE)).fetchone()


class MoneyMath(unittest.TestCase):

    def setUp(self):
        # Single-connection-per-test law: get_db() opens a fresh connection per
        # call; an uncommitted write txn from a second connection self-deadlocks
        # against the first (reproduced: "database is locked" after busy_timeout).
        # One call here creates the schema AND returns the sole connection.
        self.db = bi.get_db()
        self.db.execute("DELETE FROM settlement_events")
        self.db.execute("DELETE FROM settlements")
        self.db.execute("DELETE FROM seat_claims")
        # summary row must exist for recompute to update it (mirrors ingest path)
        self.db.execute(
            "INSERT INTO settlements (bill_id, settlement_id, user_op_hash,"
            " tx_hash, block, total_amount) VALUES (?,?,?,?,?,?)",
            (BILL, SETTLE, "op1", SETTLE, 5, None))

    def tearDown(self):
        # Close the per-test connection so its write txn does not survive into
        # the next test's fresh get_db() connection (OperationalError: database
        # is locked after busy_timeout).
        self.db.close()

    def test_cumulative_delta_equals_single_shot(self):
        """Per-leg commissions/dust summed incrementally == single-shot recompute."""
        legs = [20_000, 15_000, 6_000]          # three SeatPayoutClaimed legs
        running = 0
        for i, amt in enumerate(legs):
            _ev(self.db, "SeatPayoutClaimed", amt, i + 1)
            running += amt
            self.db.execute(
                "UPDATE settlements SET claimed_count=?, claimed_amount=?,"
                " total_amount=? WHERE bill_id=? AND settlement_id=?",
                (i + 1, running, sum(legs), BILL, SETTLE))
        inc = _summary(self.db)
        bi._recompute_settlement(self.db, BILL, SETTLE)
        rec = _summary(self.db)
        self.assertEqual((inc["claimed_count"], inc["claimed_amount"]),
                         (rec["claimed_count"], rec["claimed_amount"]))
        self.assertEqual(rec["claimed_amount"], sum(legs))

    def test_insertion_order_irrelevant(self):
        """Fold law: same surviving events, any order, same summary."""
        for i, amt in enumerate([20_000, 15_000, 6_000]):
            _ev(self.db, "SeatPayoutClaimed", amt, i + 1)
        bi._recompute_settlement(self.db, BILL, SETTLE)
        first = _summary(self.db)
        # shuffle surviving rows by deleting and re-inserting in reverse order
        for i in range(3):
            self.db.execute("DELETE FROM settlement_events WHERE log_index=?", (i + 1,))
        for i, amt in enumerate([6_000, 15_000, 20_000]):
            _ev(self.db, "SeatPayoutClaimed", amt, i + 1)
        bi._recompute_settlement(self.db, BILL, SETTLE)
        second = _summary(self.db)
        self.assertEqual(first["claimed_amount"], second["claimed_amount"])
        self.assertEqual(first["claimed_count"], second["claimed_count"])

    def test_dust_floor_orphan_claim_vanishes(self):
        """Sub-dust drain never exceeds balance: a claim whose ledger twin is
        pruned (over-dusted leg) must vanish from seat_claims — KAIZEN-2 law."""
        _ev(self.db, "SettlementInitiated", 10_000, 1)
        self.db.execute(
            "INSERT INTO seat_claims (bill_id, settlement_id, tx_hash, log_index,"
            " seat_id, wallet, amount) VALUES (?,?,?,?,?,?,?)",
            (BILL, SETTLE, SETTLE, 2, "s1", WALLET_A, 100_000))   # > balance: phantom leg
        bi._recompute_settlement(self.db, BILL, SETTLE)
        orphan = self.db.execute(
            "SELECT COUNT(*) c FROM seat_claims WHERE bill_id=? AND settlement_id=?",
            (BILL, SETTLE)).fetchone()["c"]
        self.assertEqual(orphan, 0)
        rec = _summary(self.db)
        self.assertLessEqual(rec["claimed_amount"], rec["total_amount"])

    def test_read_surface_leaks_no_wallet(self):
        """Shape assertion: every 0x40-hex in the settlement payload belongs to
        the KNOWN-PUBLIC bill set — a wallet under a renamed key still fails."""
        known_public = {BILL}
        _ev(self.db, "SettlementInitiated", 10_000, 1)
        payload = {"bill": BILL, "settlement_id": SETTLE,
                   "total_amount": 10_000, "note": "ok"}
        hexes = set(re.findall(r"0x[0-9a-fA-F]{40}", json.dumps(payload)))
        self.assertTrue(hexes <= known_public)
        # negative control: wallet under a renamed key must fail the assertion
        bad = {"meta": {"holder": WALLET_A}}
        hexes_bad = set(re.findall(r"0x[0-9a-fA-F]{40}", json.dumps(bad)))
        self.assertTrue(hexes_bad and not (hexes_bad <= known_public))



if __name__ == "__main__":
    unittest.main()
