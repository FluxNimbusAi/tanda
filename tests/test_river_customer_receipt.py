import json
import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from river_customer_receipt import (  # noqa: E402
    ASCENT_MILESTONES,
    CANARY_HBAS,
    FOUNDER_WALLET,
    build_customer_river_receipt,
    claim_epoch_selector,
    encode_claim_epoch_calldata,
)
from river_epoch_ledger import build_shadow_epoch_ledger, mainnet_seed_epoch_input  # noqa: E402


class TestRiverCustomerReceipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.seed_ledger = build_shadow_epoch_ledger(mainnet_seed_epoch_input(), include_proofs=True)

    def test_founder_wallet_hard_excluded(self) -> None:
        receipt = build_customer_river_receipt(FOUNDER_WALLET.upper(), self.seed_ledger)
        self.assertEqual(receipt["status"], "founder_excluded")
        self.assertFalse(receipt["eligible_to_claim"])
        self.assertIsNone(receipt["claim_epoch_calldata"])
        self.assertEqual(receipt["credit_units"], "0")
        self.assertEqual(receipt["utility"]["sacred_checkout_tanda_required"], 0)

    def test_ascent_milestones_and_canary_hbas_hard_excluded(self) -> None:
        self.assertEqual(
            [m["daily_bureau_lookup_allowance"] for m in ASCENT_MILESTONES],
            [120, 400, 1000, 2500],
        )
        for hba in CANARY_HBAS:
            r = build_customer_river_receipt(hba.lower(), self.seed_ledger)
            self.assertEqual(r["status"], "canary_hba_excluded")
            self.assertFalse(r["eligible_to_claim"])
            self.assertEqual(r["credit_units"], "0")
            self.assertEqual(r["credit_tanda"], 0.0)
            self.assertIsNone(r["claim_epoch_calldata"])

    def test_verified_human_leaf_proof_and_abi_calldata(self) -> None:
        leaf = self.seed_ledger["verified_leaves"][0]
        receipt = build_customer_river_receipt(leaf["entity_id"], self.seed_ledger)
        self.assertEqual(receipt["status"], "verified_human_leaf")
        self.assertTrue(receipt["eligible_to_claim"])
        self.assertTrue(receipt["proof_verified"])
        call_info = receipt["claim_epoch_calldata"]
        self.assertIsNotNone(call_info)
        self.assertEqual(call_info["function_signature"], "claimEpoch(uint256,uint256,uint256,bytes32[])")
        self.assertEqual(call_info["selector"], claim_epoch_selector())
        calldata_hex = call_info["calldata"]
        self.assertTrue(calldata_hex.startswith(claim_epoch_selector()))
        raw = bytes.fromhex(calldata_hex[2:])
        # 4-byte selector + 4 head words + 1 length word + N bytes32 proof words
        self.assertEqual(len(raw), 4 + (4 + 1 + len(leaf["evm_merkle_proof"])) * 32)
        self.assertEqual(int.from_bytes(raw[4 + 3 * 32 : 4 + 4 * 32], "big"), 128)
        self.assertEqual(
            int.from_bytes(raw[4 + 4 * 32 : 4 + 5 * 32], "big"),
            len(leaf["evm_merkle_proof"]),
        )

    def test_provisional_bistander_hold_verified(self) -> None:
        hold = self.seed_ledger["provisional_bistander_holds"][0]
        receipt = build_customer_river_receipt(hold["entity_id"], self.seed_ledger)
        self.assertEqual(receipt["status"], "provisional_bistander_hold")
        self.assertFalse(receipt["eligible_to_claim"])
        self.assertTrue(receipt["proof_verified"])
        self.assertIsNone(receipt["claim_epoch_calldata"])
        self.assertGreater(int(receipt["provisional_units"]), 0)

    def test_cold_start_welcome_and_tamper_fail_closed(self) -> None:
        cold = build_customer_river_receipt("0x000000000000000000000000000000000000cafe", self.seed_ledger)
        self.assertEqual(cold["status"], "cold_start_welcome")
        self.assertEqual(cold["credit_units"], "0")
        self.assertEqual(cold["ascent"]["total_possible_ascent_tanda"], 480)

        tampered = json.loads(json.dumps(self.seed_ledger))
        tampered["verified_leaves"][0]["ascent_bitmap_after"] = 4
        with self.assertRaises(ValueError):
            build_customer_river_receipt(tampered["verified_leaves"][0]["entity_id"], tampered)

    def test_encode_calldata_rejects_invalid_ascent_mask(self) -> None:
        with self.assertRaises(ValueError):
            encode_claim_epoch_calldata(epoch_id=0, credit_units=100, ascent_bitmap_after=0x03, proof=[])
        with self.assertRaises(ValueError):
            build_customer_river_receipt("not-an-address", self.seed_ledger)

    def test_domain_separated_vault_address_and_wrong_domain_rejected(self) -> None:
        vault_addr = "0x1234567890abcdef1234567890abcdef12345678"
        domain_ledger = build_shadow_epoch_ledger(
            mainnet_seed_epoch_input(),
            include_proofs=True,
            chain_id=480,
            vault_address=vault_addr,
        )
        wallet = domain_ledger["verified_leaves"][0]["entity_id"]
        ok_receipt = build_customer_river_receipt(
            wallet,
            domain_ledger,
            chain_id=480,
            vault_address=vault_addr,
        )
        self.assertEqual(ok_receipt["status"], "verified_human_leaf")
        self.assertTrue(ok_receipt["proof_verified"])

        with self.assertRaises(ValueError):
            build_customer_river_receipt(
                wallet,
                domain_ledger,
                chain_id=480,
                vault_address="0x9999999999999999999999999999999999999999",
            )
        with self.assertRaises(ValueError):
            build_customer_river_receipt(
                wallet,
                domain_ledger,
                chain_id=1,
                vault_address=vault_addr,
            )


if __name__ == "__main__":
    unittest.main()
