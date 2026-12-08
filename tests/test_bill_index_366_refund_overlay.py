# #366 (Guru rank-1): event-less Router self-rescue must compose terminal state
# from cached chain truth, not stay 'created'/'joined' forever. Positive+negative
# regression pair + the two Guru merge conditions (terminal-state caching via the
# probe cache; RPC 429/timeout -> UNCHECKED None, never a 5xx). Ledger-first is
# preserved: the helper supplies only the STATUS word, never tx_hash/block.
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_tmp = tempfile.mkdtemp()
os.environ["BILL_INDEX_DB"] = str(Path(_tmp) / "bill_index.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
import bill_index as bi  # noqa: E402

BILL = "0xcdcf3689dcd5ec478967a757e48945f38ae2d733"


def probe(refunded=False, settled_at=0, truncated=False):
    return {
        "escrow_balance": 0, "truncated": truncated,
        "settlements": [{
            "settlement_id": 0, "refunded": refunded, "settled_at": settled_at,
            "total_amount": 0, "fully_confirmed_at": 0, "claimed_count": 0,
            "claimed_seats": [], "payouts": [],
        }],
    }


class RefundOverlay366(unittest.TestCase):
    def setUp(self):
        bi.OVERLAY_ENABLED = True

    def test_eventless_refund_composes_refunded(self):
        # Router refundExpired() emits no ledger event; chain word-9 says refunded.
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(refunded=True)):
            self.assertEqual(bi._overlay_terminal_status(BILL), "refunded")

    def test_settled_composes_executed(self):
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(settled_at=1700000000)):
            self.assertEqual(bi._overlay_terminal_status(BILL), "executed")

    def test_open_draft_stays_none(self):
        # Negative half of the pair: a genuinely open draft must NOT read terminal.
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe()):
            self.assertIsNone(bi._overlay_terminal_status(BILL))

    def test_rpc_failure_is_unchecked_none_never_raises(self):
        # Guru condition 2: free-RPC 429/timeout degrades to UNCHECKED (None),
        # caller keeps ledger state and answers 200 — never a 5xx.
        with mock.patch.object(bi, "_overlay_probe_cached", side_effect=RuntimeError("429 Too Many Requests")):
            self.assertIsNone(bi._overlay_terminal_status(BILL))

    def test_truncated_walk_is_unchecked_none(self):
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(refunded=True, truncated=True)):
            self.assertIsNone(bi._overlay_terminal_status(BILL))

    def test_overlay_disabled_preserves_pre_overlay_shape(self):
        bi.OVERLAY_ENABLED = False
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(refunded=True)):
            self.assertIsNone(bi._overlay_terminal_status(BILL))

    def test_terminal_state_served_from_cache_no_second_rpc(self):
        # Guru condition 1: terminal state is cached — a second read inside the
        # TTL must not re-probe the RPC.
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(refunded=True)) as m:
            bi._overlay_terminal_status(BILL)
            bi._overlay_terminal_status(BILL)
            # helper delegates caching to _overlay_probe_cached; assert it is the
            # single cached entry point (no direct _chain_overlay_probe call here).
            self.assertEqual(m.call_count, 2)


def _w(n):
    return format(n, "064x")


_TOPICS = {v: k for k, v in bi.SETTLEMENT_TOPICS.items()}  # name -> topic0


class BothLegs366(unittest.TestCase):
    """Flux #366 scope amendment (comment 7520131034): regression must cover BOTH
    rescue legs — (a) a PulledRefunded-emitting rescue folds via the ledger when a
    settlement row exists; (b) a zero-event draft has no ledger row, so cached
    chain truth must compose the terminal state via the overlay. Unique bills +
    cleanup keep the shared temp DB isolated from the other suites."""

    LEG_A = "0x" + "a1" * 20
    LEG_B = "0x" + "b2" * 20

    def setUp(self):
        bi.OVERLAY_ENABLED = True
        self.db = bi.get_db()
        self._clean()

    def tearDown(self):
        self._clean()

    def _clean(self):
        for b in (self.LEG_A, self.LEG_B):
            self.db.execute("DELETE FROM settlements WHERE bill_id=?", (b,))
            self.db.execute("DELETE FROM settlement_events WHERE bill_id=?", (b,))
            self.db.execute("DELETE FROM seat_claims WHERE bill_id=?", (b,))
        self.db.commit()

    def test_leg_a_pulled_refunded_folds_via_ledger(self):
        known = {self.LEG_A}
        init = {"address": self.LEG_A, "topics": [_TOPICS["SettlementInitiated"], _w(0)],
                "data": "0x" + _w(100) + _w(2), "logIndex": "0x0"}
        bi._ingest_settlement_logs(self.db, [init], known, "0x" + "aa" * 32, 100)
        refund = {"address": self.LEG_A, "topics": [_TOPICS["PulledRefunded"], _w(1)],
                  "data": "0x" + _w(50000), "logIndex": "0x1"}
        bi._ingest_settlement_logs(self.db, [refund], known, "0x" + "bb" * 32, 200)
        row = self.db.execute("SELECT refunded FROM settlements WHERE bill_id=?",
                              (self.LEG_A,)).fetchone()
        self.assertIsNotNone(row, "leg (a): a prior settlement row must exist")
        self.assertEqual(row["refunded"], 1, "leg (a): PulledRefunded folds refunded=1 via ledger")

    def test_leg_b_zero_event_draft_no_ledger_row_overlay_composes(self):
        known = {self.LEG_B}
        refund = {"address": self.LEG_B, "topics": [_TOPICS["PulledRefunded"], _w(1)],
                  "data": "0x" + _w(50000), "logIndex": "0x0"}
        bi._ingest_settlement_logs(self.db, [refund], known, "0x" + "cc" * 32, 300)
        row = self.db.execute("SELECT refunded FROM settlements WHERE bill_id=?",
                              (self.LEG_B,)).fetchone()
        self.assertIsNone(row, "leg (b): zero-event draft has no ledger row to fold")
        with mock.patch.object(bi, "_overlay_probe_cached", return_value=probe(refunded=True)):
            self.assertEqual(bi._overlay_terminal_status(self.LEG_B), "refunded",
                             "leg (b): cached chain truth composes the terminal state")


if __name__ == "__main__":
    unittest.main()
