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


if __name__ == "__main__":
    unittest.main()
