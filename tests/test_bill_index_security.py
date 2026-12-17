#!/usr/bin/env python3
"""ENDP-007 & OPS-3 regression tests for services/bill_index.py:
 - constant-time hmac.compare_digest bearer token verification
 - localhost DNS-rebinding protection on Host header (+ BILL_INDEX_ALLOW_HOST override)
 - cross-origin browser POST rejection when Origin header is present without valid bearer auth
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="tanda-bi-sec-")
os.environ.setdefault("BILL_INDEX_DB", str(Path(_tmp) / "bill_index.db"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))

import bill_index as bi  # noqa: E402


def _drive_get(path, headers=None):
    h = bi.Handler.__new__(bi.Handler)
    h.path = path
    h.headers = dict(headers or {})  # type: ignore[assignment]
    sent = {}
    h._json = lambda code, obj: sent.update(code=code, obj=obj)
    bi.Handler.do_GET(h)
    return sent


def _drive_post(path, body, headers=None):
    h = bi.Handler.__new__(bi.Handler)
    h.path = path
    raw = json.dumps(body).encode("utf-8")
    h.rfile = io.BytesIO(raw)
    hdrs = {"Content-Length": str(len(raw))}
    if headers:
        hdrs.update(headers)
    h.headers = hdrs  # type: ignore[assignment]
    sent = {}
    h._json = lambda code, obj: sent.update(code=code, obj=obj)
    bi.Handler.do_POST(h)
    return sent


class BillIndexSecurityTests(unittest.TestCase):
    def setUp(self):
        self._prev_key = os.environ.get("INDEX_WRITE_KEY")
        self._prev_allow = os.environ.get("BILL_INDEX_ALLOW_HOST")
        os.environ["INDEX_WRITE_KEY"] = "cso-test-write-secret-key"
        os.environ.pop("BILL_INDEX_ALLOW_HOST", None)

    def tearDown(self):
        if self._prev_key is None:
            os.environ.pop("INDEX_WRITE_KEY", None)
        else:
            os.environ["INDEX_WRITE_KEY"] = self._prev_key
        if self._prev_allow is None:
            os.environ.pop("BILL_INDEX_ALLOW_HOST", None)
        else:
            os.environ["BILL_INDEX_ALLOW_HOST"] = self._prev_allow

    def test_loopback_hosts_accepted(self):
        for host in (
            "127.0.0.1",
            "127.0.0.1:8096",
            "localhost",
            "localhost:8096",
            "LOCALHOST:8096",
            "[::1]",
            "[::1]:8096",
        ):
            r = _drive_get("/health", {"Host": host})
            self.assertEqual(r["code"], 200, f"expected 200 for Host={host}, got {r}")

    def test_dns_rebinding_hosts_rejected_on_get_and_post(self):
        for bad_host in (
            "attacker.rebind.example",
            "attacker.rebind.example:8096",
            "127.0.0.1.evil.example:8096",
            "localhost.evil.example",
            "",
        ):
            rg = _drive_get("/health", {"Host": bad_host})
            self.assertEqual(rg["code"], 403, f"GET should 403 for Host={bad_host!r}")
            rp = _drive_post(
                "/api/track",
                {"kind": "open", "source": "organic"},
                {"Host": bad_host, "Authorization": "Bearer cso-test-write-secret-key"},
            )
            self.assertEqual(rp["code"], 403, f"POST should 403 for Host={bad_host!r}")

    def test_bill_index_allow_host_env_override(self):
        os.environ["BILL_INDEX_ALLOW_HOST"] = "indexer.internal:8096"
        self.assertEqual(_drive_get("/health", {"Host": "indexer.internal:8096"})["code"], 200)
        self.assertEqual(_drive_get("/health", {"Host": "evil.example:8096"})["code"], 403)

    def test_cross_origin_post_rejected_unless_bearer_authenticated(self):
        # Unauthenticated browser POST to /bills (which is unauthenticated for server-to-server) MUST 403
        r_unauth = _drive_post(
            "/bills",
            {"user_op_hash": "0x" + "12" * 32},
            {"Host": "127.0.0.1:8096", "Origin": "https://evil.example"},
        )
        self.assertEqual(r_unauth["code"], 403)

        # Wrong bearer token with Origin header MUST also 403
        r_bad_key = _drive_post(
            "/bills",
            {"user_op_hash": "0x" + "12" * 32},
            {
                "Host": "127.0.0.1:8096",
                "Origin": "https://evil.example",
                "Authorization": "Bearer wrong-key",
            },
        )
        self.assertEqual(r_bad_key["code"], 403)

        # Properly bearer-authenticated POST with Origin header is permitted
        r_authed = _drive_post(
            "/api/track",
            {"kind": "open", "source": "organic"},
            {
                "Host": "127.0.0.1:8096",
                "Origin": "https://app.tandabill.world",
                "Authorization": "Bearer cso-test-write-secret-key",
            },
        )
        self.assertEqual(r_authed["code"], 201)

    def test_bearer_hmac_compare_digest_rejects_non_bearer_and_wrong_secret(self):
        r_basic = _drive_post(
            "/api/track",
            {"kind": "open", "source": "organic"},
            {"Authorization": "Basic cso-test-write-secret-key"},
        )
        self.assertEqual(r_basic["code"], 401)

        r_wrong = _drive_post(
            "/api/track",
            {"kind": "open", "source": "organic"},
            {"Authorization": "Bearer cso-test-write-secret-kez"},
        )
        self.assertEqual(r_wrong["code"], 401)

    def test_md02_cross_site_get_rejected_and_unknown_userop_neither_blocks_nor_inserts(self):
        r_cs = _drive_get("/health", {"Host": "127.0.0.1:8096", "Sec-Fetch-Site": "cross-site"})
        self.assertEqual(r_cs["code"], 403)

        unknown_hash = "0x" + "fa" * 32
        r_miss = _drive_get(f"/bills/by-userop/{unknown_hash}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(r_miss["code"], 404)
        db = bi.get_db()
        cnt = db.execute("SELECT COUNT(*) FROM bill_index WHERE user_op_hash=?", (unknown_hash,)).fetchone()[0]
        self.assertEqual(cnt, 0)

    def test_md02_post_content_length_cap_and_malformed_header(self):
        auth = {"Host": "127.0.0.1:8096", "Authorization": "Bearer cso-test-write-secret-key"}
        for path in ("/bills", "/bills/tx", "/grants"):
            r_bad_cl = _drive_post(path, {}, {**auth, "Content-Length": "not-an-int"})
            self.assertEqual(r_bad_cl["code"], 400)
            r_huge = _drive_post(path, {}, {**auth, "Content-Length": "70000"})
            self.assertEqual(r_huge["code"], 413)

    def test_md02_overlay_sparse_seat_dense_rank_payout_and_grant_wallet_rotation(self):
        # Seat 1 removed -> expected_mask = 0b101 (seats 0 and 2), payouts has length 2
        bill = "0x" + "ab" * 20
        probe = {
            "escrow_balance": 0,
            "truncated": False,
            "settlements": [
                {
                    "settlement_id": 0,
                    "total_amount": 1_000_000,
                    "settled_at": 1796000000,
                    "fully_confirmed_at": 1795999900,
                    "refunded": False,
                    "expected_mask": 0b101,
                    "claimed_mask": 0b100,
                    "claimed_count": 1,
                    "claimed_seats": [2],
                    "payouts": [400_000, 600_000],
                }
            ],
        }
        rows = bi._chain_rows(bill, probe)
        claims = bi._chain_claims(bill, probe)
        self.assertEqual(rows[0]["claimed_amount"], 600_000)
        self.assertEqual(claims[0]["seat_id"], 2)
        self.assertEqual(claims[0]["amount"], 600_000)

        # Deterministic World ID nullifier wallet rotation in POST /grants
        auth = {"Host": "127.0.0.1:8096", "Authorization": "Bearer cso-test-write-secret-key"}
        w1 = "0x" + "11" * 20
        w2 = "0x" + "22" * 20
        nul1 = "0x" + "aa" * 32
        nul2 = "0x" + "bb" * 32

        r1 = _drive_post(
            "/grants",
            {
                "rp_id": "rp_test123",
                "nonce": "0x" + "01" * 32,
                "nullifier": nul1,
                "wallet_address": w1,
                "bill_address": bill,
                "signal": f"{bill}:{w1}",
            },
            auth,
        )
        self.assertEqual(r1["code"], 200)
        self.assertEqual(r1["obj"]["status"], "granted")

        # Immediate < 30d rotation for same human nullifier is rejected fail-closed (429)
        r_cool = _drive_post(
            "/grants",
            {
                "rp_id": "rp_test123",
                "nonce": "0x" + "02" * 32,
                "nullifier": nul1,
                "wallet_address": w2,
                "bill_address": bill,
                "signal": f"{bill}:{w2}",
            },
            auth,
        )
        self.assertEqual(r_cool["code"], 429)

        # Advancing clock >= 30d allows deterministic rotation to w2 (200)
        import unittest.mock
        future_ts = int(bi.time.time()) + 31 * 86400
        with unittest.mock.patch.object(bi.time, "time", return_value=future_ts):
            r_rot = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "04" * 32,
                    "nullifier": nul1,
                    "wallet_address": w2,
                    "bill_address": bill,
                    "signal": f"{bill}:{w2}",
                },
                auth,
            )
        self.assertEqual(r_rot["code"], 200)
        self.assertEqual(r_rot["obj"]["status"], "rotated")
        self.assertEqual(r_rot["obj"]["wallet"], w2)

        # Different human nullifier attempting to claim w2 still gets 409
        r_conflict = _drive_post(
            "/grants",
            {
                "rp_id": "rp_test123",
                "nonce": "0x" + "03" * 32,
                "nullifier": nul2,
                "wallet_address": w2,
                "bill_address": bill,
                "signal": f"{bill}:{w2}",
            },
            auth,
        )
        self.assertEqual(r_conflict["code"], 409)


if __name__ == "__main__":
    unittest.main()
