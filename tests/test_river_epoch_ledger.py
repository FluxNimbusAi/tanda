import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from river_epoch_ledger import (  # noqa: E402
    FOUNDER_WALLET,
    build_evm_merkle_tree,
    build_shadow_epoch_ledger,
    cancel_directed_cycles_4wk,
    compute_merkle_root,
    evm_leaf_hash,
    keccak256,
    mainnet_seed_epoch_input,
    verify_evm_merkle_proof,
)


class TestRiverEpochLedger(unittest.TestCase):
    def test_founder_wallet_permanently_excluded_across_all_springs(self) -> None:
        ledger = build_shadow_epoch_ledger(mainnet_seed_epoch_input())
        self.assertTrue(ledger["founder_excluded_verified"])
        self.assertTrue(ledger["non_transferable_shadow"])
        self.assertEqual(ledger["extractable_market_usd"], 0.0)
        leaf_ids = {leaf["entity_id"] for leaf in ledger["verified_leaves"]}
        hold_ids = {h["entity_id"] for h in ledger["provisional_bistander_holds"]}
        self.assertNotIn(FOUNDER_WALLET, leaf_ids)
        self.assertNotIn(FOUNDER_WALLET, hold_ids)
        self.assertEqual(len(ledger["verified_leaves"]), 3)
        self.assertEqual(len(ledger["provisional_bistander_holds"]), 1)
        self.assertTrue(ledger["merkle_root"].startswith("0x"))
        self.assertEqual(len(ledger["merkle_root"]), 66)

    def test_4wk_cycle_netting_cancels_ring_and_forfeits_trickles(self) -> None:
        edges = [
            {"from": "0xaaa", "to": "0xbbb", "usdc": 1500.0},
            {"from": "0xbbb", "to": "0xccc", "usdc": 1500.0},
            {"from": "0xccc", "to": "0xaaa", "usdc": 1500.0},
        ]
        net, _, cycle_entities, canceled = cancel_directed_cycles_4wk(edges)
        self.assertEqual(net, {})
        self.assertEqual(canceled, 4500.0)
        self.assertEqual(cycle_entities, {"0xaaa", "0xbbb", "0xccc"})

        ledger = build_shadow_epoch_ledger({
            "epoch_id": 3,
            "participants": {
                "0xaaa": {"role_class": "verified_human", "band": 3, "hbs_score": 60.0},
                "0xbbb": {"role_class": "verified_human", "band": 3, "hbs_score": 60.0},
                "0xccc": {"role_class": "verified_human", "band": 3, "hbs_score": 60.0},
            },
            "directed_flows_4wk": edges,
            "carryover_trickles": [
                {"entity_id": "0xaaa", "due_epoch": 3, "amount_tanda": 25.0},
                {"entity_id": "0xbbb", "due_epoch": 4, "amount_tanda": 25.0},
            ],
        })
        self.assertEqual(ledger["v_net_4wk_usdc"], 0.0)
        self.assertEqual(ledger["canceled_cycle_usdc"], 4500.0)
        self.assertEqual(ledger["cycle_forfeited_trickle_tanda"], 50.0)
        self.assertEqual(ledger["verified_leaves"], [])
        self.assertEqual(ledger["carryover_trickles"], [])

    def test_atomic_ascent_bitmap_and_fifo_carryover_no_haircuts(self) -> None:
        # Small Pioneer network caps Spring-3 at 10% of ~80 TANDA (~8 TANDA),
        # so a B2 climb (15 TANDA) queues intact into FIFO without partial haircut or bit flip.
        ledger = build_shadow_epoch_ledger({
            "epoch_id": 1,
            "participants": {
                "0x111": {
                    "role_class": "verified_human",
                    "band": 2,
                    "hbs_score": 40.0,
                    "ascent_bitmap": 0,
                    "requested_ascent_band": 2,
                },
                "0x222": {"role_class": "verified_human", "band": 2, "hbs_score": 40.0},
            },
            "directed_flows_4wk": [{"from": "0x111", "to": "0x222", "usdc": 200.0}],
        })
        self.assertEqual(ledger["ascent_fifo_queue"], [{"entity_id": "0x111", "band": 2}])
        leaf_111 = next(l for l in ledger["verified_leaves"] if l["entity_id"] == "0x111")
        self.assertEqual(leaf_111["ascent_bitmap_after"], 0)
        self.assertEqual(leaf_111["breakdown"]["spring3_ascent_tanda"], 0.0)

        # Large enough network clears B2 (15.0 TANDA) atomically and flips bit (1 << 2) == 4.
        many_parts = {
            f"0x{i:040x}": {
                "role_class": "verified_human",
                "band": 2,
                "hbs_score": 45.0,
                "ascent_bitmap": 0,
                "requested_ascent_band": 2 if i == 1 else None,
            }
            for i in range(1, 21)
        }
        many_edges = [
            {"from": f"0x{i:040x}", "to": f"0x{(i % 20) + 1:040x}", "usdc": 500.0}
            for i in range(1, 20)
        ]
        big = build_shadow_epoch_ledger({
            "epoch_id": 2,
            "participants": many_parts,
            "directed_flows_4wk": many_edges,
        })
        self.assertEqual(big["ascent_fifo_queue"], [])
        leaf1 = next(l for l in big["verified_leaves"] if l["entity_id"] == f"0x{1:040x}")
        self.assertEqual(leaf1["ascent_bitmap_after"], 4)
        self.assertEqual(leaf1["breakdown"]["spring3_ascent_tanda"], 15.0)

    def test_merkle_root_deterministic_for_identical_inputs(self) -> None:
        a = build_shadow_epoch_ledger(mainnet_seed_epoch_input())
        b = build_shadow_epoch_ledger(mainnet_seed_epoch_input())
        self.assertEqual(a["merkle_root"], b["merkle_root"])
        self.assertEqual(a["receipt_sha256"], b["receipt_sha256"])
        self.assertEqual(compute_merkle_root([]), "0x" + ("0" * 64))

    def test_phase1_reference_artifact_exact_parity(self) -> None:
        import json
        import pathlib

        ref_path = (
            pathlib.Path(__file__).resolve().parent.parent
            / "docs"
            / "proof"
            / "river_epoch_ledger_phase1_reference.json"
        )
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        live = build_shadow_epoch_ledger(mainnet_seed_epoch_input())
        self.assertEqual(live, ref)
        self.assertEqual(live["merkle_root"], ref["merkle_root"])
        self.assertEqual(live["receipt_sha256"], ref["receipt_sha256"])

    def test_keccak256_ethereum_vectors(self) -> None:
        self.assertEqual(
            keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470",
        )
        self.assertEqual(
            keccak256(b"abc").hex(),
            "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45",
        )

    def test_evm_keccak_merkle_proofs_and_tamper_resistance(self) -> None:
        proved = build_shadow_epoch_ledger(mainnet_seed_epoch_input(), include_proofs=True)
        root = proved["evm_keccak256_root"]
        prov_root = proved["provisional_holds_root"]
        self.assertTrue(root.startswith("0x") and len(root) == 66)
        self.assertTrue(prov_root.startswith("0x") and len(prov_root) == 66)
        self.assertEqual(len(proved["verified_leaves"]), 3)
        self.assertEqual(len(proved["provisional_bistander_holds"]), 1)

        for leaf in proved["verified_leaves"]:
            recomputed = evm_leaf_hash(
                epoch_id=0,
                entity_id=leaf["entity_id"],
                credit_units=int(leaf["credit_units"]),
                ascent_bitmap_after=int(leaf["ascent_bitmap_after"]),
            )
            self.assertEqual(recomputed, leaf["evm_leaf_hash"])
            self.assertTrue(verify_evm_merkle_proof(recomputed, leaf["evm_merkle_proof"], root))

            # Tampering credit_units by 1 wei must fail proof verification
            tampered = evm_leaf_hash(
                epoch_id=0,
                entity_id=leaf["entity_id"],
                credit_units=int(leaf["credit_units"]) + 1,
                ascent_bitmap_after=int(leaf["ascent_bitmap_after"]),
            )
            self.assertFalse(verify_evm_merkle_proof(tampered, leaf["evm_merkle_proof"], root))

        for hold in proved["provisional_bistander_holds"]:
            self.assertTrue(
                verify_evm_merkle_proof(
                    hold["evm_provisional_leaf_hash"],
                    hold["evm_merkle_proof"],
                    prov_root,
                )
            )
        self.assertEqual(build_evm_merkle_tree([]), ("0x" + ("0" * 64), []))


if __name__ == "__main__":
    unittest.main()
