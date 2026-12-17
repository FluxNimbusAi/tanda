#!/usr/bin/env python3
"""CSO-P0-02b regression tests for services/bill_index.py:
- global 1:1 human_nullifier_bindings enforcement across bills
- 30-day wallet rotation cooldown (429)
- max 2 rotations per 365-day window (429) + window reset after 365d
- sticky quarantine & default count propagation across rotated wallets via /api/human-verified
- cross-human wallet collision rejection (409) & legacy seat_grants fallback
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_tmp_init = tempfile.mkdtemp(prefix="tanda-cso-hnb-init-")
os.environ.setdefault("BILL_INDEX_DB", str(Path(_tmp_init) / "bill_index.db"))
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


class CsoGlobalNullifierBindingTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.mkdtemp(prefix="tanda-cso-hnb-")
        self._prev_db = bi.DB_PATH
        self._prev_key = os.environ.get("INDEX_WRITE_KEY")
        bi.DB_PATH = Path(self._tmpdir) / "bill_index.db"
        os.environ["INDEX_WRITE_KEY"] = "cso-test-write-secret-key"

    def tearDown(self):
        bi.DB_PATH = self._prev_db
        if self._prev_key is None:
            os.environ.pop("INDEX_WRITE_KEY", None)
        else:
            os.environ["INDEX_WRITE_KEY"] = self._prev_key
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def test_cross_bill_binding_30d_cooldown_and_max_2_per_year(self):
        auth = {"Host": "127.0.0.1:8096", "Authorization": "Bearer cso-test-write-secret-key"}
        bill1 = "0x" + "10" * 20
        bill2 = "0x" + "20" * 20
        bill3 = "0x" + "30" * 20
        w1 = "0x" + "aa" * 20
        w2 = "0x" + "bb" * 20
        w3 = "0x" + "cc" * 20
        w4 = "0x" + "dd" * 20
        nul1 = "0x" + "11" * 32
        nul2 = "0x" + "22" * 32

        t0 = 1_800_000_000
        with mock.patch.object(bi.time, "time", return_value=t0):
            # Initial grant on bill1 -> bound to w1
            r1 = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "01" * 32,
                    "nullifier": nul1,
                    "wallet_address": w1,
                    "bill_address": bill1,
                    "signal": f"{bill1}:{w1}",
                },
                auth,
            )
            self.assertEqual(r1["code"], 200)
            self.assertEqual(r1["obj"]["status"], "granted")

            # Same nullifier with SAME wallet w1 on bill2 succeeds immediately
            r2 = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "02" * 32,
                    "nullifier": nul1,
                    "wallet_address": w1,
                    "bill_address": bill2,
                    "signal": f"{bill2}:{w1}",
                },
                auth,
            )
            self.assertEqual(r2["code"], 200)
            self.assertEqual(r2["obj"]["status"], "granted")

            # Different human nullifier attempting w1 on a brand-new bill3 gets 409
            r_col = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "03" * 32,
                    "nullifier": nul2,
                    "wallet_address": w1,
                    "bill_address": bill3,
                    "signal": f"{bill3}:{w1}",
                },
                auth,
            )
            self.assertEqual(r_col["code"], 409)

        # +29 days is rejected by 30d cooldown
        with mock.patch.object(bi.time, "time", return_value=t0 + 29 * 86400):
            r_early = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "04" * 32,
                    "nullifier": nul1,
                    "wallet_address": w2,
                    "bill_address": bill2,
                    "signal": f"{bill2}:{w2}",
                },
                auth,
            )
            self.assertEqual(r_early["code"], 429)
            self.assertIn("cooldown", r_early["obj"]["error"])

        # Rotation #1 at +30 days succeeds
        with mock.patch.object(bi.time, "time", return_value=t0 + 30 * 86400):
            r_rot1 = _drive_post(
                "/grants",
                {
                    "rp_id": "rp_test123",
                    "nonce": "0x" + "05" * 32,
                    "nullifier": nul1,
                    "wallet_address": w2,
                    "bill_address": bill2,
                    "signal": f"{bill2}:{w2}",
                },
                auth,
            )
            self.assertEqual(r_rot1["code"], 200)
            self.assertEqual(r_rot1["obj"]["status"], "rotated")

        # Old wallet w1 now reports rotated_away=True and verified_human=False on /api/human-verified
        hv_old = _drive_get(f"/api/human-verified?wallet={w1}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(hv_old["code"], 200)
        self.assertFalse(hv_old["obj"]["verified_human"])
        self.assertFalse(hv_old["obj"]["active_binding"])
        self.assertTrue(hv_old["obj"]["rotated_away"])
        self.assertEqual(hv_old["obj"]["seat_grant_count"], 1)

        # Active wallet w2 reports verified_human=True
        hv_w2 = _drive_get(f"/api/human-verified?wallet={w2}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(hv_w2["code"], 200)
        self.assertTrue(hv_w2["obj"]["verified_human"])
        self.assertTrue(hv_w2["obj"]["active_binding"])
        self.assertEqual(hv_w2["obj"]["rotations_in_window"], 1)
        self.assertEqual(hv_w2["obj"]["seat_grant_count"], 1)

        # Rotation #2 at +61 days succeeds
        db = bi.get_db()
        code2, res2 = bi.bind_or_rotate_global_nullifier(db, nul1, w3, now_ts=t0 + 61 * 86400)
        self.assertEqual(code2, 200)
        self.assertEqual(res2["status"], "rotated")
        self.assertEqual(res2["rotations_in_window"], 2)

        # Rotation #3 at +95 days (within 365d window) blocked by max 2/yr
        code3, res3 = bi.bind_or_rotate_global_nullifier(db, nul1, w4, now_ts=t0 + 95 * 86400)
        self.assertEqual(code3, 429)
        self.assertIn("max 2/yr", res3["error"])

        # Rotation #3 after +366 days (>= 365d window reset) succeeds and resets counter to 1
        code4, res4 = bi.bind_or_rotate_global_nullifier(db, nul1, w4, now_ts=t0 + 366 * 86400)
        self.assertEqual(code4, 200)
        self.assertEqual(res4["status"], "rotated")
        self.assertEqual(res4["rotations_in_window"], 1)

    def test_sticky_quarantine_and_defaults_propagate_and_bad_wallet_rejected(self):
        w1 = "0x" + "12" * 20
        w2 = "0x" + "34" * 20
        nul1 = "0x" + "55" * 32
        t0 = 1_800_000_000
        db = bi.get_db()
        self.assertEqual(bi.bind_or_rotate_global_nullifier(db, nul1, w1, now_ts=t0)[0], 200)
        self.assertTrue(bi.flag_nullifier_standing(db, w1, quarantined=True, add_defaults=2, reason="wash_default"))
        # Rotating to w2 preserves sticky quarantine & default count
        code, res = bi.bind_or_rotate_global_nullifier(db, nul1, w2, now_ts=t0 + 35 * 86400)
        self.assertEqual(code, 200)
        self.assertTrue(res["sticky_quarantined"])
        self.assertEqual(res["sticky_defaults"], 2)

        hv_active = _drive_get(f"/api/human-verified?wallet={w2}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(hv_active["code"], 200)
        self.assertFalse(hv_active["obj"]["verified_human"])
        self.assertTrue(hv_active["obj"]["active_binding"])
        self.assertTrue(hv_active["obj"]["sticky_quarantined"])
        self.assertEqual(hv_active["obj"]["sticky_defaults"], 2)
        self.assertEqual(hv_active["obj"]["sticky_reason"], "wash_default")

        hv_prev = _drive_get(f"/api/human-verified?wallet={w1}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(hv_prev["code"], 200)
        self.assertFalse(hv_prev["obj"]["verified_human"])
        self.assertTrue(hv_prev["obj"]["rotated_away"])
        self.assertTrue(hv_prev["obj"]["sticky_quarantined"])
        self.assertEqual(hv_prev["obj"]["sticky_defaults"], 2)

        bad = _drive_get("/api/human-verified?wallet=not-an-address", {"Host": "127.0.0.1:8096"})
        self.assertEqual(bad["code"], 400)

    def test_legacy_seat_grants_fallback_without_global_row(self):
        bill = "0x" + "77" * 20
        wallet = "0x" + "88" * 20
        nul = "0x" + "99" * 32
        db = bi.get_db()
        db.execute(
            "INSERT INTO seat_grants (bill_address, nullifier, wallet_address, signal) VALUES (?,?,?,?)",
            (bill, nul, wallet, f"{bill}:{wallet}"),
        )
        db.commit()
        hv = _drive_get(f"/api/human-verified?wallet={wallet}", {"Host": "127.0.0.1:8096"})
        self.assertEqual(hv["code"], 200)
        self.assertTrue(hv["obj"]["verified_human"])
        self.assertTrue(hv["obj"]["active_binding"])
        self.assertFalse(hv["obj"]["rotated_away"])
        self.assertFalse(hv["obj"]["sticky_quarantined"])


if __name__ == "__main__":
    unittest.main()
