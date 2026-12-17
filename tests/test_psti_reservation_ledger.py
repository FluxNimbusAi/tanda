#!/usr/bin/env python3
"""TandaHBS v1.0 Phase-1 PSTI reservation ledger regression suite (card t_9d121281).

Covers the gpo_hbs_trust Spec t_9d121280 Cornerstone A invariants in
services/bill_index.py:
(a) sleeper burst rejection — >1 concurrent above-B1 reservation per human
    lineage per Chain-480 block -> CONCURRENT_BLOCK_TRANCHE_LOCKED
(b) sub-$10 dust never qualifies (DUST_BELOW_QUALIFYING_FLOOR) and >2
    qualifying settlements per counterparty pair per 7d epoch wash-net
    (PAIR_VELOCITY_CAP_EXCEEDED), with the epoch window rolling clean
(c) 72h exit immunity under an ACTIVE reservation lock — refundExpired() /
    claimSettlement() exits are unconditional, Delta_rescue = 0, never
    trust-gated
(d) strict read-only compatibility under state.db freeze + TRAIN-2 / Canary
    HBA $0 HOLD NO-GO posture
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

_tmp_init = tempfile.mkdtemp(prefix="tanda-psti-init-")
os.environ.setdefault("BILL_INDEX_DB", str(Path(_tmp_init) / "bill_index.db"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))

import bill_index as bi  # noqa: E402

T0 = 1_700_000_000  # deterministic epoch anchor (never trust wall-clock)


class PstiReservationLedgerTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.mkdtemp(prefix="tanda-psti-")
        self._prev_db = bi.DB_PATH
        bi.DB_PATH = Path(self._tmpdir) / "bill_index.db"
        bi.get_db().close()  # materialize schema on the fresh temp DB

    def tearDown(self):
        bi.DB_PATH = self._prev_db

    def _reserve(self, lineage, counterparty, amount, block=None, **kw):
        return bi.reserve_lineage_exposure(lineage, counterparty, amount,
                                           block=block, now_ts=T0, **kw)

    def _status(self, reservation_id):
        db = bi.get_db()
        try:
            row = db.execute("SELECT status FROM lineage_reservations"
                             " WHERE reservation_id=?", (reservation_id,)).fetchone()
            return row["status"] if row else None
        finally:
            db.close()

    # (a) sleeper burst: >1 concurrent above-B1 reservation per lineage/block
    def test_a_sleeper_burst_rejection(self):
        r1 = self._reserve("lin-alpha", "lin-beta", 25_000_000, block=100)
        self.assertTrue(r1["ok"], r1)
        # second concurrent above-B1 reservation, SAME lineage, SAME block -> locked
        r2 = self._reserve("lin-alpha", "lin-gamma", 30_000_000, block=100)
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["code"], "CONCURRENT_BLOCK_TRANCHE_LOCKED")
        # a B1 reservation never consumes the above-B1 per-block slot
        rb = self._reserve("lin-alpha", "lin-delta", 25_000_000, block=100, band="B1")
        self.assertTrue(rb["ok"], rb)
        # a different block releases the lock (distinct pair to isolate the axis)
        r3 = self._reserve("lin-alpha", "lin-epsilon", 25_000_000, block=101)
        self.assertTrue(r3["ok"], r3)
        # releasing the holder frees the slot for a new above-B1 reservation
        self.assertTrue(bi.release_lineage_exposure(r1["reservation_id"])["ok"])
        r4 = self._reserve("lin-alpha", "lin-beta", 25_000_000, block=100)
        self.assertTrue(r4["ok"], r4)

    # (b) dust + pair velocity wash netting
    def test_b_dust_and_pair_velocity(self):
        # sub-$10 dust never qualifies and never counts toward headroom
        d = self._reserve("lin-dust", "lin-x", 9_999_999, block=200)
        self.assertFalse(d["ok"])
        self.assertEqual(d["code"], "DUST_BELOW_QUALIFYING_FLOOR")
        # exactly $10.00 (10_000_000 micro-USDC) qualifies
        q1 = self._reserve("lin-q", "lin-r", 10_000_000, block=201)
        self.assertTrue(q1["ok"], q1)
        self.assertEqual(q1["qualifying"], 1)
        q2 = self._reserve("lin-q", "lin-r", 10_000_000, block=202)
        self.assertTrue(q2["ok"], q2)
        # 3rd qualifying settlement on the same pair within 7d -> wash-net reject
        q3 = self._reserve("lin-q", "lin-r", 10_000_000, block=203)
        self.assertFalse(q3["ok"])
        self.assertEqual(q3["code"], "PAIR_VELOCITY_CAP_EXCEEDED")
        # dust left the pair counter at zero: a qualifying reservation still fits
        dq = self._reserve("lin-dust", "lin-x", 10_000_000, block=204)
        self.assertTrue(dq["ok"], dq)
        # the 7d epoch rolls: past the window the pair counter resets
        v1 = self._reserve("lin-v", "lin-w", 10_000_000, block=500)
        v2 = self._reserve("lin-v", "lin-w", 10_000_000, block=501)
        self.assertTrue(v1["ok"] and v2["ok"])
        v3 = bi.reserve_lineage_exposure("lin-v", "lin-w", 10_000_000,
                                         block=502, now_ts=T0 + bi.PSTI_EPOCH_SECONDS + 1)
        self.assertTrue(v3["ok"], v3)

    # (c) 72h exit immunity under an active reservation lock
    def test_c_exit_immunity_under_active_lock(self):
        r = self._reserve("lin-exit", "lin-claim", 50_000_000, block=300)
        self.assertTrue(r["ok"], r)
        rid = r["reservation_id"]
        self.assertEqual(self._status(rid), "active")  # lock held
        # grace active at reservation time and through the 72h boundary
        self.assertTrue(bi.exit_grace_active(rid, now_ts=T0))
        self.assertTrue(bi.exit_grace_active(rid, now_ts=T0 + bi.PSTI_EXIT_GRACE_SECONDS))
        self.assertFalse(bi.exit_grace_active(rid, now_ts=T0 + bi.PSTI_EXIT_GRACE_SECONDS + 1))
        # claimSettlement() exit: unconditional under the active lock, never trust-gated
        exit_res = bi.claim_settlement_exit(rid, now_ts=T0)
        self.assertTrue(exit_res["ok"], exit_res)
        self.assertFalse(exit_res["trust_gated"])
        self.assertEqual(exit_res["delta_rescue"], 0)
        # the exit does NOT consume the reservation lock
        self.assertEqual(self._status(rid), "active")
        # refundExpired() is the post-grace rescue: not before the boundary
        early = bi.refund_expired_lineage(rid, now_ts=T0)
        self.assertFalse(early["ok"])
        self.assertEqual(early["code"], "REFUND_GRACE_NOT_REACHED")
        # past the boundary: rescue available, Delta_rescue = 0, never trust-gated
        late = bi.refund_expired_lineage(rid, now_ts=T0 + bi.PSTI_EXIT_GRACE_SECONDS + 1)
        self.assertTrue(late["ok"], late)
        self.assertEqual(late["delta_rescue"], 0)
        self.assertFalse(late["trust_gated"])
        self.assertEqual(self._status(rid), "expired")

    # (d) freeze read-only + TRAIN-2 / Canary NO-GO posture
    def test_d_freeze_readonly_and_no_go(self):
        # pre-freeze reservation (for the read-only rescue verdict)
        r_pre = self._reserve("lin-pre", "lin-pre2", 25_000_000, block=399)
        self.assertTrue(r_pre["ok"], r_pre)
        db = bi.get_db()
        try:
            bi._meta_set(db, "state_freeze", "1")
        finally:
            db.close()
        # freeze active: mutations strictly read-only (no ledger write)
        r = self._reserve("lin-f", "lin-g", 25_000_000, block=400)
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "STATE_DB_FROZEN_READONLY")
        rel = bi.release_lineage_exposure(r_pre["reservation_id"])
        self.assertFalse(rel["ok"])
        self.assertEqual(rel["code"], "STATE_DB_FROZEN_READONLY")
        sweep = bi.expire_lineage_reservations(now_ts=T0)
        self.assertFalse(sweep["ok"])
        self.assertEqual(sweep["code"], "STATE_DB_FROZEN_READONLY")
        # reads stay live under freeze; the unconditional rescue VERDICT survives
        # (read-only verdict, no write) while the lock is untouched
        self.assertEqual(len(bi.list_lineage_reservations()), 1)
        self.assertFalse(bi.exit_grace_active("lr-nope"))
        rescue = bi.refund_expired_lineage(r_pre["reservation_id"],
                                           now_ts=T0 + bi.PSTI_EXIT_GRACE_SECONDS + 1)
        self.assertTrue(rescue["ok"], rescue)
        self.assertTrue(rescue["read_only"])
        self.assertFalse(rescue["written"])
        self.assertEqual(rescue["delta_rescue"], 0)
        self.assertEqual(self._status(r_pre["reservation_id"]), "active")  # no write
        # unfreeze: writes resume
        db = bi.get_db()
        try:
            bi._meta_set(db, "state_freeze", "0")
        finally:
            db.close()
        r3 = self._reserve("lin-f", "lin-g", 25_000_000, block=400)
        self.assertTrue(r3["ok"], r3)
        # TRAIN-2 PAUSED / NO-GO + Canary HBA $0 HOLD / NO-GO
        t = self._reserve("lin-t", "lin-u", 25_000_000, block=402, lane="train-2")
        self.assertFalse(t["ok"])
        self.assertEqual(t["code"], "TRAIN2_PAUSED_NO_GO")
        c = self._reserve(bi.CANARY_HBA_ADDRESSES[0], "lin-v", 25_000_000, block=403)
        self.assertFalse(c["ok"])
        self.assertEqual(c["code"], "CANARY_HBA_HOLD_NO_GO")
        # posture surface
        posture = bi.psti_posture()
        self.assertEqual(posture["train2"], "PAUSED_NO_GO")
        self.assertEqual(posture["canary_hba"], "HOLD_NO_GO")
        self.assertFalse(posture["exit_trust_gated"])
        self.assertEqual(posture["delta_rescue"], 0)


if __name__ == "__main__":
    unittest.main()