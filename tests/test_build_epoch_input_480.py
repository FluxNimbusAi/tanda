import json
import pathlib
import sys
import tempfile
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_epoch_input_480 import (  # noqa: E402
    CANONICAL_USDC_480,
    CANONICAL_WLD_480,
    FOUNDER_WALLET,
    build_epoch_input_from_sources,
    main as build_epoch_cli_main,
)
from river_epoch_ledger import build_shadow_epoch_ledger  # noqa: E402


class TestBuildEpochInput480(unittest.TestCase):
    def test_positive_480_token_filter_founder_exclusion_and_dedupe(self) -> None:
        alice = "0x1111111111111111111111111111111111111111"
        bob = "0x2222222222222222222222222222222222222222"
        carol = "0x3333333333333333333333333333333333333333"
        foreign_token = "0x9999999999999999999999999999999999999999"

        snapshot = {
            "verifications": [
                {"wallet_address": alice, "verified_at": "2026-12-01T00:00:00Z"},
                {"wallet_address": bob, "verified_at": "2026-12-01T00:00:00Z"},
            ],
            "bills": [
                {
                    "bill_address": "0xaaaa000000000000000000000000000000000001",
                    "status": "executed",
                    "token": CANONICAL_USDC_480,
                    "creator": alice,
                    "usdc_equiv": "inf",  # HI-05: untrusted usdc_equiv override MUST be ignored
                    "legs": [
                        {"what": "seat 0", "who": alice},
                        {"what": "seat 1", "who": bob},
                    ],
                },
                {
                    "bill_address": "0xaaaa000000000000000000000000000000000002",
                    "status": "executed",
                    "token": foreign_token,
                    "creator": alice,
                    "legs": [
                        {"what": "seat 0", "who": alice},
                        {"what": "seat 1", "who": bob},
                    ],
                    "amount_units": "5000000",
                },
                {
                    "bill_address": "0xaaaa000000000000000000000000000000000003",
                    "status": "executed",
                    "token": CANONICAL_WLD_480,
                    "creator": FOUNDER_WALLET,
                    "legs": [
                        {"what": "seat 0", "who": FOUNDER_WALLET},
                        {"what": "seat 1", "who": bob},
                    ],
                    "amount_units": str(2 * 10**18),
                },
                {
                    # Legitimate 3rd-party >= $5 rescue (creator=alice, rescuer=carol, $6.00 USDC)
                    "bill_address": "0xaaaa000000000000000000000000000000000004",
                    "status": "refunded",
                    "token": CANONICAL_USDC_480,
                    "creator": alice,
                    "rescuer": carol,
                    "amount_units": "6000000",
                },
                {
                    # HI-05: Self-rescue farming (rescuer == creator) MUST be blocked
                    "bill_address": "0xaaaa000000000000000000000000000000000005",
                    "status": "refunded",
                    "token": CANONICAL_USDC_480,
                    "creator": carol,
                    "rescuer": carol,
                    "amount_units": "10000000",
                },
                {
                    # HI-05: < $5 dust rescue farming MUST be blocked
                    "bill_address": "0xaaaa000000000000000000000000000000000006",
                    "status": "refunded",
                    "token": CANONICAL_USDC_480,
                    "creator": alice,
                    "rescuer": carol,
                    "amount_units": "4999999",
                },
            ],
            "settlements": [
                {
                    "bill_id": "0xaaaa000000000000000000000000000000000001",
                    "total_amount": 1_500_000,
                    "refunded": 0,
                    "settled_at": 1796000000,
                }
            ],
        }
        contrib = {
            "schema": "tanda-contributions/v1",
            "contributions": [
                {
                    "category": "code-security",
                    "wallet": alice,
                    "status": "verified",
                    "evidence_sha256": "a" * 64,
                },
                {
                    "category": "ux-feedback",
                    "wallet": bob,
                    "status": "pending",
                    "evidence_sha256": "b" * 64,
                },
                {
                    "category": "code-security",
                    "wallet": FOUNDER_WALLET,
                    "status": "verified",
                    "evidence_sha256": "c" * 64,
                },
            ],
        }

        epoch_in, newly_credited = build_epoch_input_from_sources(
            epoch_id=4,
            snapshot=snapshot,
            contributions=contrib,
        )
        self.assertEqual(epoch_in["epoch_id"], 4)
        self.assertNotIn(FOUNDER_WALLET, epoch_in["participants"])
        self.assertEqual(len(epoch_in["directed_flows_4wk"]), 1)
        self.assertEqual(epoch_in["directed_flows_4wk"][0]["usdc"], 1.5)
        self.assertEqual(len(epoch_in["stewardship_actions"]), 2)
        self.assertEqual(epoch_in["participants"][alice]["role_class"], "verified_human")
        self.assertEqual(epoch_in["participants"][carol]["role_class"], "bistander")

        ledger = build_shadow_epoch_ledger(epoch_in, include_proofs=True)
        self.assertTrue(ledger["founder_excluded_verified"])
        self.assertEqual(len(ledger["verified_leaves"]), 2)

        # Replay with prior_credited_ids must yield zero duplicate flows or stewardship actions
        epoch_replay, replay_new = build_epoch_input_from_sources(
            epoch_id=5,
            snapshot=snapshot,
            contributions=contrib,
            prior_credited_ids=set(newly_credited),
        )
        self.assertEqual(epoch_replay["directed_flows_4wk"], [])
        self.assertEqual(epoch_replay["stewardship_actions"], [])
        self.assertEqual(replay_new, [])

    def test_hi05_prev_ledger_and_prior_ids_out_cli_chaining(self) -> None:
        alice = "0x1111111111111111111111111111111111111111"
        bob = "0x2222222222222222222222222222222222222222"
        prev_ledger = {
            "epoch_id": 0,
            "reserve_after_tanda": 32_339_500.0,
            "verified_leaves": [
                {"entity_id": alice, "ascent_bitmap_after": 0x04, "credit_units": str(10**18)}
            ],
            "carryover_trickles": [
                {"entity_id": alice, "due_epoch": 1, "amount_tanda": 2.5}
            ],
        }
        snap = {
            "verified_wallets": [alice, bob],
            "bills": [
                {
                    "bill_address": "0xbbbb000000000000000000000000000000000001",
                    "status": "executed",
                    "token": CANONICAL_USDC_480,
                    "creator": alice,
                    "counterparty": bob,
                    "amount_units": "10000000",
                }
            ],
        }
        with tempfile.TemporaryDirectory(prefix="epoch480_chain_") as td:
            p = pathlib.Path(td)
            snap_file = p / "snap.json"
            prev_file = p / "prev.json"
            out_file = p / "epoch1_in.json"
            ids_out = p / "credited_ids.json"
            snap_file.write_text(json.dumps(snap), encoding="utf-8")
            prev_file.write_text(json.dumps(prev_ledger), encoding="utf-8")

            rc = build_epoch_cli_main([
                "--epoch", "1",
                "--snapshot", str(snap_file),
                "--prev-ledger", str(prev_file),
                "--out", str(out_file),
                "--prior-ids-out", str(ids_out),
            ])
            self.assertEqual(rc, 0)
            loaded = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(loaded["reserve_tanda"], 32_339_500.0)
            self.assertEqual(loaded["participants"][alice]["ascent_bitmap"], 0x04)
            self.assertEqual(len(loaded["carryover_trickles"]), 1)
            saved_ids = json.loads(ids_out.read_text(encoding="utf-8"))
            self.assertIn("bill:0xbbbb000000000000000000000000000000000001", saved_ids)


if __name__ == "__main__":
    unittest.main()
