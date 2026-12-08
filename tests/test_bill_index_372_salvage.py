# Salvage from superseded #367 (issue #372):
#  1) Chain-480 canonical TandaBillFactory (0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691)
#     present in FACTORIES while preserving legacy index anchors (FACTORIES[0], FACTORIES[-1]).
#  2) Creator-OR clause in /api/bills-for settlements query so creator-owned settled or
#     refunded bills appear with amount_units + tx_hash even without a seat_grants row.
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_tmp = tempfile.mkdtemp()
os.environ.setdefault("BILL_INDEX_DB", str(Path(_tmp) / "bill_index_372.db"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
import bill_index as bi  # noqa: E402

FACTORY_480 = "0x0eb13774afc2583bb75126a8f7edbd53b9eb3691"
UNLISTED_FACTORY = "0x9999999999999999999999999999999999999999"
USDC_480 = "0x79a02482a880bce3f13e09da970dc34db4cd24d1"


def _pad_addr(addr: str) -> str:
    return "0x" + ("0" * 24) + addr.lower().removeprefix("0x")


def _pad_u256(val: int) -> str:
    return hex(val)[2:].rjust(64, "0")


def _call_get(path: str):
    out = {}

    class _FakeHandler(bi.Handler):
        def __init__(self, req_path):
            self.path = req_path
            self.wfile = io.BytesIO()

        def _json(self, code, obj):
            out["code"] = code
            out["body"] = obj

    _FakeHandler(path).do_GET()
    return out["code"], out["body"]


def _call_post(path: str, payload: dict):
    raw = json.dumps(payload).encode("utf-8")
    out = {}

    class _FakeHandler(bi.Handler):
        def __init__(self, req_path):
            self.path = req_path
            self.headers = {"Content-Length": str(len(raw))}
            self.rfile = io.BytesIO(raw)
            self.wfile = io.BytesIO()

        def _json(self, code, obj):
            out["code"] = code
            out["body"] = obj

    _FakeHandler(path).do_POST()
    return out["code"], out["body"]


class Salvage372Tests(unittest.TestCase):
    CREATOR = "0x3720000000000000000000000000000000000001"
    OTHER = "0x3720000000000000000000000000000000000002"
    BILL_SETTLED = "0x37200000000000000000000000000000000000a1"
    BILL_PENDING = "0x37200000000000000000000000000000000000a2"
    BILL_OTHER = "0x37200000000000000000000000000000000000a3"
    BILL_TX480 = "0x37200000000000000000000000000000000000a4"

    def setUp(self):
        self._prev_overlay = bi.OVERLAY_ENABLED
        bi.OVERLAY_ENABLED = False
        self._clean()

    def tearDown(self):
        self._clean()
        bi.OVERLAY_ENABLED = self._prev_overlay

    def _clean(self):
        db = bi.get_db()
        try:
            for b in (
                self.BILL_SETTLED,
                self.BILL_PENDING,
                self.BILL_OTHER,
                self.BILL_TX480,
            ):
                db.execute("DELETE FROM settlements WHERE bill_id=?", (b,))
                db.execute("DELETE FROM settlement_events WHERE bill_id=?", (b,))
                db.execute("DELETE FROM seat_grants WHERE bill_address=?", (b,))
                db.execute("DELETE FROM bill_index WHERE bill_address=?", (b,))
            db.commit()
        finally:
            db.close()

    def test_480_factory_allowlisted_and_legacy_anchors_preserved(self):
        self.assertIn(FACTORY_480, bi.FACTORIES)
        self.assertEqual(bi.FACTORIES[0], "0x96b6ebc35ad760561d26a6c57d5b3f491b524332")
        self.assertEqual(bi.FACTORY, "0x70a5dc7ea69d19618335d89d84a32c2a605c2ac6")
        self.assertEqual(bi.FACTORIES[-1], bi.FACTORY)

    def test_tx_lane_accepts_480_factory_and_rejects_unlisted_factory(self):
        tx_good = "0x" + "71" * 32
        tx_bad = "0x" + "72" * 32
        good_receipt = {
            "status": "0x1",
            "blockNumber": hex(38589365),
            "logs": [{
                "address": FACTORY_480,
                "topics": [
                    bi.BILLCREATED_TOPIC0,
                    _pad_addr(self.BILL_TX480),
                    _pad_addr(self.CREATOR),
                    _pad_addr(USDC_480),
                ],
                "data": "0x" + _pad_u256(2),
                "logIndex": "0x0",
            }],
        }
        bad_receipt = {
            "status": "0x1",
            "blockNumber": hex(38589366),
            "logs": [{
                "address": UNLISTED_FACTORY,
                "topics": [
                    bi.BILLCREATED_TOPIC0,
                    _pad_addr(self.BILL_TX480),
                    _pad_addr(self.CREATOR),
                    _pad_addr(USDC_480),
                ],
                "data": "0x" + _pad_u256(2),
                "logIndex": "0x0",
            }],
        }
        with mock.patch.object(bi, "_rpc", return_value=good_receipt):
            code, body = _call_post("/bills/tx", {"tx_hash": tx_good})
        self.assertEqual(code, 201)
        self.assertEqual(body["bill_address"].lower(), self.BILL_TX480)
        self.assertEqual(body["seat_count"], 2)

        # Negative half: unlisted factory must NOT ingest via tx lane
        with mock.patch.object(bi, "_rpc", return_value=bad_receipt):
            code_bad, body_bad = _call_post("/bills/tx", {"tx_hash": tx_bad})
        self.assertEqual(code_bad, 422)
        self.assertIn("no BillCreated", body_bad["error"])

    def test_bills_for_creator_or_clause_positive_and_negative(self):
        # Creator-owned settled bill WITHOUT any seat_grants row -> must return
        # executed settlement with full amount_units + tx_hash (positive).
        tx_settled = "0x" + "a1" * 32
        tx_pending = "0x" + "a2" * 32
        tx_other = "0x" + "a3" * 32
        db = bi.get_db()
        try:
            db.execute(
                "INSERT INTO bill_index (user_op_hash, tx_hash, bill_address, creator, token, seat_count, chain_id, status)"
                " VALUES (?,?,?,?,?,2,480,'success')",
                ("0x" + "b1" * 32, tx_settled, self.BILL_SETTLED, self.CREATOR, USDC_480),
            )
            db.execute(
                "INSERT INTO settlements (bill_id, settlement_id, total_amount, settled_at, refunded, tx_hash)"
                " VALUES (?,0,500000,1796514369,0,?)",
                (self.BILL_SETTLED, tx_settled),
            )
            # Negative 1: creator's non-'success' (pending) bill row must NOT expose
            # a synthetic settlement via the creator-OR clause.
            db.execute(
                "INSERT INTO bill_index (user_op_hash, tx_hash, bill_address, creator, token, seat_count, chain_id, status)"
                " VALUES (?,?,?,?,?,2,480,'pending')",
                ("0x" + "b2" * 32, tx_pending, self.BILL_PENDING, self.CREATOR, USDC_480),
            )
            db.execute(
                "INSERT INTO settlements (bill_id, settlement_id, total_amount, settled_at, refunded, tx_hash)"
                " VALUES (?,0,999999,1796514399,0,?)",
                (self.BILL_PENDING, tx_pending),
            )
            # Negative 2: another creator's bill without seat_grants must NOT leak.
            db.execute(
                "INSERT INTO bill_index (user_op_hash, tx_hash, bill_address, creator, token, seat_count, chain_id, status)"
                " VALUES (?,?,?,?,?,2,480,'success')",
                ("0x" + "b3" * 32, tx_other, self.BILL_OTHER, self.OTHER, USDC_480),
            )
            db.execute(
                "INSERT INTO settlements (bill_id, settlement_id, total_amount, settled_at, refunded, tx_hash)"
                " VALUES (?,0,200000,1796514400,0,?)",
                (self.BILL_OTHER, tx_other),
            )
            db.commit()
        finally:
            db.close()

        code, body = _call_get(f"/api/bills-for?address={self.CREATOR}")
        self.assertEqual(code, 200)
        self.assertEqual(body["count"], 1)
        self.assertEqual(len(body["bills"]), 1)
        row = body["bills"][0]
        self.assertEqual(row["bill_id"], self.BILL_SETTLED)
        self.assertEqual(row["status"], "executed")
        self.assertEqual(row["amount_units"], 500000)
        self.assertEqual(row["tx_hash"], tx_settled)


if __name__ == "__main__":
    unittest.main()
