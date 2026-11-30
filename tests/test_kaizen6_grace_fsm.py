#!/usr/bin/env python3
"""KAIZEN-6 (#229): grace/retry FSM invariants for the recurring-bill lane.

State law (SubBase-derived, clock+DB only, zero RPC — stricter than the
reorg sweep which needs canonical-block reads):
  Active    : now < max_hold_until, latch=0
  PastDue   : now >= max_hold_until, latch=0 -> escalates once
  Suspended : escalated=1 terminal (mirrors TandaBillV2.sol:342 NoActiveSeats
              gate — no re-escalation on a terminal state)

Invariants tested against the real _timeout_sweep implementation:
 (a) monotonic latch: escalation fires EXACTLY ONCE, forever, under replay;
 (b) terminal Suspended: settled/refunded rows can never escalate at
     escalation time even if tracked earlier;
 (c) latch is per-(bill_id, settlement_id) — UNIQUE key law; a second
     settlement on the same bill escalates independently, once;
 (d) clock boundary now == max_hold_until does NOT escalate (strict <);
     clock regression cannot un-suspend a Suspended row.
"""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="tanda-kaizen6-")
os.environ["BILL_INDEX_DB"] = str(Path(_tmp) / "default.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))

import bill_index as bi  # noqa: E402
# House idiom (test_timeout_escalation.py): canonical indexer is
# services/bill_index.py — the root copy is gitignored (stray pre-W10).
# DB_PATH binds at import time (bill_index.py L26), so env set later cannot
# redirect it. Isolation law (same class as #230/#239): rebind bi.DB_PATH to
# a fresh temp file per test AND close the connection in tearDown — otherwise
# every test writes the repo-root LIVE indexer DB and deadlocks the :8096
# watcher's lock. Never touch the live DB from tests.

W1 = "0x" + "11" * 20
B1 = "0x" + "22" * 20
H80 = int(time.time()) - 80 * 3600   # > MAX_HOLD (72h)


def seed(db, bill, creator):
    db.execute("INSERT OR IGNORE INTO bill_index (bill_address, creator, token)"
               " VALUES (?,?, '0xtoken')", (bill, creator))


def settle(db, bill, sid, tx, initiated_at):
    db.execute("INSERT OR REPLACE INTO settlements (bill_id, settlement_id,"
               " tx_hash, block, total_amount, settled_at, refunded)"
               " VALUES (?,?,?, 100, 12500000, NULL, 0)", (bill, sid, tx))
    db.execute("INSERT OR IGNORE INTO settlement_events (bill_id, settlement_id,"
               " event, tx_hash, log_index, block, at_ts)"
               " VALUES (?,?,'SettlementInitiated',?, 1000, 90, ?)",
               (bill, sid, tx + "i", initiated_at))


def events_for(db, bill):
    return db.execute("SELECT count(*) c FROM app_events WHERE bill_id=?",
                      (bill,)).fetchone()["c"]


class TestGraceFSM(unittest.TestCase):

    def setUp(self):
        name = self.id().split(".")[-1]
        bi.DB_PATH = Path(_tmp) / f"t{name}.db"  # import-time binding override
        self.db = bi.get_db()

    def tearDown(self):
        try:
            self.db.close()
        finally:
            bi.DB_PATH = Path(_tmp) / "default.db"

    def test_fsm_states_and_single_escalation(self):
        # Active -> PastDue -> Suspended, exactly once.
        seed(self.db, B1, W1)
        settle(self.db, B1, 1, "0x" + "aa" * 32, H80)
        r = bi._timeout_sweep(self.db, now_ts=H80 + 80 * 3600)  # PastDue
        self.assertEqual(r["tracked"], 1)
        self.assertEqual(r["escalated"], 1)
        self.assertEqual(events_for(self.db, B1), 1)
        # Replay: Suspended terminal, no double event (monotonic latch).
        r2 = bi._timeout_sweep(self.db, now_ts=int(time.time()))
        self.assertEqual(r2["escalated"], 0)
        self.assertEqual(events_for(self.db, B1), 1)

    def test_active_before_boundary_and_strict_boundary(self):
        seed(self.db, B1, W1)
        settle(self.db, B1, 1, "0x" + "bb" * 32, H80)
        r = bi._timeout_sweep(self.db, now_ts=H80 + 71 * 3600)  # Active
        self.assertEqual(r["escalated"], 0)
        # Exact boundary now == max_hold_until does NOT escalate (strict <).
        r = bi._timeout_sweep(self.db, now_ts=H80 + bi.MAX_HOLD_SECONDS)
        self.assertEqual(r["escalated"], 0)
        # Crossing boundary: PastDue -> Suspended once.
        r = bi._timeout_sweep(self.db, now_ts=H80 + bi.MAX_HOLD_SECONDS + 1)
        self.assertEqual(r["escalated"], 1)

    def test_per_pair_latch_and_terminal_exemptions(self):
        seed(self.db, B1, W1)
        settle(self.db, B1, 1, "0x" + "cc" * 32, H80)
        r = bi._timeout_sweep(self.db, now_ts=int(time.time()))
        self.assertEqual(r["escalated"], 1)
        # Terminal exemption at escalation time: settle the row -> no re-escalate.
        self.db.execute("UPDATE settlements SET settled_at=? WHERE bill_id=? AND settlement_id=?",
                        (int(time.time()), B1, 1))
        r = bi._timeout_sweep(self.db, now_ts=int(time.time()))
        self.assertEqual(r["escalated"], 0)
        # Second settlement on same bill: independent latch, escalates once.
        settle(self.db, B1, 2, "0x" + "dd" * 32, H80)
        r = bi._timeout_sweep(self.db, now_ts=int(time.time()))
        self.assertEqual(r["escalated"], 1)
        # Refunded exemption at escalation time.
        self.db.execute("UPDATE settlements SET refunded=1 WHERE bill_id=? AND settlement_id=?",
                        (B1, 2))
        r = bi._timeout_sweep(self.db, now_ts=int(time.time()) + 3600)
        self.assertEqual(r["escalated"], 0)

    def test_no_backward_transition(self):
        # Clock regression cannot un-suspend a Suspended row.
        seed(self.db, B1, W1)
        settle(self.db, B1, 1, "0x" + "ee" * 32, H80)
        bi._timeout_sweep(self.db, now_ts=int(time.time()))
        r = bi._timeout_sweep(self.db, now_ts=H80 + 1)  # clock moved backward
        self.assertEqual(r["escalated"], 0)
        row = self.db.execute("SELECT escalated FROM settlement_deadlines"
                              " WHERE bill_id=? AND settlement_id=?",
                              (B1, 1)).fetchone()
        self.assertEqual(row["escalated"], 1)


    def test_boundary_strict_less_than(self):
        # Boundary pin for #229: now == max_hold_until does NOT escalate
        # (strict < law in _timeout_sweep); crossing it escalates exactly once,
        # and replay on a Suspended row stays silent (monotonic latch).
        seed(self.db, B1, W1)
        settle(self.db, B1, 1, "0x" + "bb" * 32, H80)
        r = bi._timeout_sweep(self.db, now_ts=H80 + bi.MAX_HOLD_SECONDS)      # == boundary
        self.assertEqual(r["escalated"], 0)
        self.assertEqual(events_for(self.db, B1), 0)
        r = bi._timeout_sweep(self.db, now_ts=H80 + bi.MAX_HOLD_SECONDS + 1)  # crossed
        self.assertEqual(r["escalated"], 1)
        self.assertEqual(events_for(self.db, B1), 1)
        r = bi._timeout_sweep(self.db, now_ts=H80 + bi.MAX_HOLD_SECONDS + 2)  # replay
        self.assertEqual(r["escalated"], 0)
        self.assertEqual(events_for(self.db, B1), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

    def test_boundary_strict_less_than(self):
        # now == max_hold_until must NOT escalate (strict < law in _timeout_sweep);
        # one tick later it does. Pin the boundary explicitly for #229.
        self._track_and_escalate(now=self.init_ts + MAX_HOLD_SECONDS)  # == boundary
        d = self.db.execute("SELECT escalated FROM settlement_deadlines").fetchone()
        self.assertEqual(d["escalated"], 0, "boundary must not escalate (strict <)")
        ev = self.db.execute("SELECT count(*) c FROM app_events").fetchone()["c"]
        self.assertEqual(ev, 0)
        n = self._track_and_escalate(now=self.init_ts + MAX_HOLD_SECONDS + 1)
        self.assertEqual(n["escalated"], 1)
        d = self.db.execute("SELECT escalated FROM settlement_deadlines").fetchone()
        self.assertEqual(d["escalated"], 1)
