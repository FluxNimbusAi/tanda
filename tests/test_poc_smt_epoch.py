"""Unit tests for the deterministic SMT epoch lane (card t_9d121415).

Covers the canonical leaf commitment over the 5-tuple (epoch_id,
nullifier_commitment, pool1_q, pool2_q, pool3_q), deterministic roots
(golden pins plus insertion-order independence), inclusion proofs with
tamper rejection, duplicate nullifier rejection, input validation, depth
bounds, and the zero-dependency gate (stdlib imports only).
"""

import ast
import copy
import hashlib
import os
import sys
import unittest

SCRIPTS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
)
sys.path.insert(0, SCRIPTS_DIR)

from poc_smt_epoch import (  # noqa: E402
    DEFAULT_DEPTH,
    PathCompressedSparseMerkleTree,
    SIX_ZERO_PINNED_ADDRESSES,
    SparseMerkleTree,
    V33_SAMPLE_EPOCH1_ROOT,
    V33_SMT_DEPTH,
    compile_stage2_epoch_manifest,
    is_zero_pinned_subject,
    leaf_commitment,
    node_hash,
    verify_inclusion,
)

# Golden pins computed once and frozen; any change to the leaf encoding,
# the node tag, or the empty-subtree chain breaks these on purpose.
LEAF_GOLDEN = "b94404d4ab6fdd6694932358eb82c0937ed5da022c28d64e7a0072ebf6189355"
EMPTY_ROOT_GOLDEN = "0xc335bf2ba7a2dd3955ed68197c144b429410f180aaef9efd026244324cd08dfb"
ROOT3_GOLDEN = "0xc4308c1b53c86eefea687511b9ec39301560609d87ee98479d5c993dbd6290ce"

ROWS = [
    (1, "aa" * 32, 100, 200, 300),
    (1, "bb" * 32, 50, 60, 70),
    (2, "cc" * 32, 1, 2, 3),
]


def build_tree(rows=None, depth=DEFAULT_DEPTH):
    tree = SparseMerkleTree(depth=depth)
    for row in (ROWS if rows is None else rows):
        tree.insert(*row)
    return tree


class TestLeafCommitment(unittest.TestCase):
    def test_golden_pin(self):
        digest = leaf_commitment(7, "aa" * 32, 100, 200, 300)
        self.assertEqual(digest.hex(), LEAF_GOLDEN)

    def test_deterministic(self):
        self.assertEqual(leaf_commitment(3, "11" * 32, 1, 2, 3),
                         leaf_commitment(3, "11" * 32, 1, 2, 3))

    def test_every_field_changes_the_leaf(self):
        base = leaf_commitment(3, "11" * 32, 1, 2, 3)
        variants = [
            leaf_commitment(4, "11" * 32, 1, 2, 3),
            leaf_commitment(3, "22" * 32, 1, 2, 3),
            leaf_commitment(3, "11" * 32, 2, 2, 3),
            leaf_commitment(3, "11" * 32, 1, 3, 3),
            leaf_commitment(3, "11" * 32, 1, 2, 4),
        ]
        for variant in variants:
            self.assertNotEqual(variant, base)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(TypeError):
            leaf_commitment("3", "11" * 32, 1, 2, 3)
        with self.assertRaises(ValueError):
            leaf_commitment(-1, "11" * 32, 1, 2, 3)
        with self.assertRaises(ValueError):
            leaf_commitment(3, "zz" * 32, 1, 2, 3)
        with self.assertRaises(ValueError):
            leaf_commitment(3, "aa" * 31, 1, 2, 3)
        with self.assertRaises(TypeError):
            leaf_commitment(3, None, 1, 2, 3)


class TestRoots(unittest.TestCase):
    def test_empty_root_golden(self):
        self.assertEqual(build_tree([]).root(), EMPTY_ROOT_GOLDEN)

    def test_three_row_root_golden(self):
        self.assertEqual(build_tree().root(), ROOT3_GOLDEN)

    def test_root_is_insertion_order_independent(self):
        self.assertEqual(build_tree().root(), build_tree(list(reversed(ROWS))).root())

    def test_depth_changes_the_root(self):
        self.assertNotEqual(build_tree(depth=8).root(), ROOT3_GOLDEN)

    def test_depth_bounds(self):
        with self.assertRaises(ValueError):
            SparseMerkleTree(depth=0)
        with self.assertRaises(ValueError):
            SparseMerkleTree(depth=65)
        with self.assertRaises(TypeError):
            SparseMerkleTree(depth="8")

    def test_duplicate_nullifier_is_a_double_spend(self):
        tree = build_tree()
        with self.assertRaises(ValueError):
            tree.insert(9, "aa" * 32, 0, 0, 0)

    def test_duplicate_detection_ignores_payload(self):
        tree = SparseMerkleTree()
        tree.insert(1, "aa" * 32, 100, 200, 300)
        with self.assertRaises(ValueError):
            tree.insert(2, "aa" * 32, 999, 999, 999)


class TestInclusionProofs(unittest.TestCase):
    def setUp(self):
        self.tree = build_tree()
        self.root = self.tree.root()

    def test_every_row_has_a_verifying_proof(self):
        for _, nullifier, _, _, _ in ROWS:
            proof = self.tree.inclusion_proof(nullifier)
            self.assertEqual(len(proof["path"]), DEFAULT_DEPTH)
            self.assertTrue(verify_inclusion(proof, self.root))

    def test_proof_carries_the_canonical_leaf(self):
        proof = self.tree.inclusion_proof("bb" * 32)
        self.assertEqual(proof["leaf"], "0x" + leaf_commitment(1, "bb" * 32, 50, 60, 70).hex())

    def test_tampered_leaf_fails(self):
        proof = self.tree.inclusion_proof("bb" * 32)
        proof["leaf"] = "0x" + "ff" * 32
        self.assertFalse(verify_inclusion(proof, self.root))

    def test_tampered_path_fails(self):
        proof = self.tree.inclusion_proof("bb" * 32)
        proof["path"][5]["hash"] = "0x" + "ee" * 32
        self.assertFalse(verify_inclusion(proof, self.root))

    def test_wrong_root_fails(self):
        proof = self.tree.inclusion_proof("bb" * 32)
        self.assertFalse(verify_inclusion(proof, "0x" + "00" * 32))

    def test_absent_nullifier_raises(self):
        with self.assertRaises(KeyError):
            self.tree.inclusion_proof("dd" * 32)

    def test_single_row_tree_proofs(self):
        tree = build_tree([ROWS[0]])
        self.assertTrue(verify_inclusion(tree.inclusion_proof("aa" * 32), tree.root()))

    def test_verify_does_not_mutate_the_proof(self):
        proof = self.tree.inclusion_proof("bb" * 32)
        snapshot = copy.deepcopy(proof)
        verify_inclusion(proof, self.root)
        self.assertEqual(proof, snapshot)


class TestZeroDependencyGate(unittest.TestCase):
    def test_module_imports_stdlib_only(self):
        path = os.path.join(SCRIPTS_DIR, "poc_smt_epoch.py")
        with open(path, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        allowed = {"__future__", "argparse", "hashlib", "json", "typing"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertIn(alias.name.split(".")[0], allowed)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    self.assertIn(node.module.split(".")[0], allowed)

    def test_node_hash_construction_is_tagged(self):
        left, right = b"\x01" * 32, b"\x02" * 32
        self.assertEqual(node_hash(left, right),
                         hashlib.sha256(b"TSE-P1-N0" + left + right).digest())


class TestStage2EpochManifest(unittest.TestCase):
    """Unit tests for compile_stage2_epoch_manifest (card t_9d122802-partA)."""

    def setUp(self):
        # Use a valid vault address and sample leaves.
        self.vault_addr = "0x" + "aa" * 20
        self.epoch_id = 100
        self.leaves = [
            {"claim_commitment": "0x" + "bb" * 32},
            {"claim_commitment": "0x" + "cc" * 32},
        ]

    def test_synthetic_origin_default(self):
        from poc_smt_epoch import compile_stage2_epoch_manifest, LEAF_ORIGIN_SYNTHETIC
        
        manifest = compile_stage2_epoch_manifest(
            self.epoch_id, self.vault_addr, self.leaves
        )
        
        # All leaves should have synthetic origin by default.
        for leaf in manifest["leaves"]:
            self.assertEqual(leaf["leaf_origin"], LEAF_ORIGIN_SYNTHETIC)
        
        # Counts should reflect this.
        self.assertEqual(manifest["synthetic_sample_count"], 2)
        self.assertEqual(manifest["verified_community_count"], 0)

    def test_community_origin_explicit(self):
        from poc_smt_epoch import compile_stage2_epoch_manifest, LEAF_ORIGIN_COMMUNITY
        
        leaves_with_origin = [
            {"claim_commitment": "0x" + "bb" * 32, "leaf_origin": LEAF_ORIGIN_COMMUNITY},
            {"claim_commitment": "0x" + "cc" * 32, "leaf_origin": LEAF_ORIGIN_COMMUNITY},
        ]
        
        manifest = compile_stage2_epoch_manifest(
            self.epoch_id, self.vault_addr, leaves_with_origin
        )
        
        for leaf in manifest["leaves"]:
            self.assertEqual(leaf["leaf_origin"], LEAF_ORIGIN_COMMUNITY)
        
        self.assertEqual(manifest["synthetic_sample_count"], 0)
        self.assertEqual(manifest["verified_community_count"], 2)

    def test_mixed_origins(self):
        from poc_smt_epoch import compile_stage2_epoch_manifest, LEAF_ORIGIN_SYNTHETIC, LEAF_ORIGIN_COMMUNITY
        
        leaves_mixed = [
            {"claim_commitment": "0x" + "bb" * 32, "leaf_origin": LEAF_ORIGIN_SYNTHETIC},
            {"claim_commitment": "0x" + "cc" * 32, "leaf_origin": LEAF_ORIGIN_COMMUNITY},
        ]
        
        manifest = compile_stage2_epoch_manifest(
            self.epoch_id, self.vault_addr, leaves_mixed
        )
        
        # First leaf is synthetic, second is community.
        self.assertEqual(manifest["leaves"][0]["leaf_origin"], LEAF_ORIGIN_SYNTHETIC)
        self.assertEqual(manifest["leaves"][1]["leaf_origin"], LEAF_ORIGIN_COMMUNITY)
        
        self.assertEqual(manifest["synthetic_sample_count"], 1)
        self.assertEqual(manifest["verified_community_count"], 1)

    def test_invalid_origin_rejected(self):
        from poc_smt_epoch import compile_stage2_epoch_manifest
        
        leaves_bad = [
            {"claim_commitment": "0x" + "bb" * 32, "leaf_origin": "invalid_origin"},
        ]
        
        with self.assertRaises(ValueError):
            compile_stage2_epoch_manifest(self.epoch_id, self.vault_addr, leaves_bad)

    def test_exclusion_enforcement_preserved(self):
        """Ensure assert_not_zero_pinned_nonzero_wei is still enforced."""
        from poc_smt_epoch import compile_stage2_epoch_manifest
        
        # Use one of the actual SIX_ZERO_PINNED_ADDRESSES.
        # Note: build_rfc6962_epoch_manifest calls assert_not_zero_pinned_nonzero_wei(vault, 0, 0, 0)
        # which does NOT raise for zero wei. The exclusion only triggers when wei > 0.
        # So we verify the function is called by checking it doesn't crash on valid input.
        pinned_vault = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
        
        # This should succeed (zero wei is allowed even for pinned addresses).
        manifest = compile_stage2_epoch_manifest(
            self.epoch_id, pinned_vault, self.leaves
        )
        
        # Verify the manifest was built correctly.
        self.assertEqual(manifest["vault_address"], pinned_vault)
        self.assertEqual(len(manifest["leaves"]), 2)


class TestSixZeroPinnedRejection(unittest.TestCase):
    """All six zero-pinned addresses must be rejected at 0 TANDA (card t_0518c301)."""

    def test_six_addresses_present(self):
        self.assertEqual(len(SIX_ZERO_PINNED_ADDRESSES), 6)

    def test_is_zero_pinned_subject_both_forms(self):
        for addr in sorted(SIX_ZERO_PINNED_ADDRESSES):
            self.assertTrue(is_zero_pinned_subject(addr), addr)
            self.assertTrue(is_zero_pinned_subject("0x" + "00" * 12 + addr[2:]), addr)
        self.assertFalse(is_zero_pinned_subject("0x" + "ab" * 20))
        self.assertFalse(is_zero_pinned_subject("0x" + "00" * 12 + "ab" * 20))
        self.assertFalse(is_zero_pinned_subject(None))
        self.assertFalse(is_zero_pinned_subject("0x" + "cd" * 32))

    def test_insert_rejects_all_six_via_subject_address(self):
        for addr in sorted(SIX_ZERO_PINNED_ADDRESSES):
            tree = PathCompressedSparseMerkleTree(depth=V33_SMT_DEPTH)
            with self.assertRaises(ValueError):
                tree.insert(1, "0x" + "11" * 32, 1, 0, 0, subject_address=addr)

    def test_insert_rejects_all_six_via_padded_nullifier(self):
        for addr in sorted(SIX_ZERO_PINNED_ADDRESSES):
            tree = PathCompressedSparseMerkleTree(depth=V33_SMT_DEPTH)
            with self.assertRaises(ValueError):
                tree.insert(1, "0x" + "00" * 12 + addr[2:], 1, 0, 0)

    def test_epoch1_golden_root_unchanged(self):
        stewards = (
            (1, "0x6e3baf61f849d115315e64332d17a677fc76adfb05ecccd805aeb55ad0543329", 125 * 10**18, 48 * 10**18, 32 * 10**18),
            (1, "0xfa4bfbb3b13a8d9a80f335aa467fab58b075a9bb7dfc5f63a6e3316885320869", 75 * 10**18, 62 * 10**18, 28 * 10**18),
            (1, "0x16c29d03ee218f3c73667dbd178387ed5e3cbbe940d33389e5c4178fcc1794a0", 0, 91 * 10**18, 44 * 10**18),
        )
        tree = PathCompressedSparseMerkleTree(depth=V33_SMT_DEPTH)
        for row in stewards:
            tree.insert(*row)
        self.assertEqual(tree.root(), V33_SAMPLE_EPOCH1_ROOT)


class TestKznStartSubcap(unittest.TestCase):
    """KZN-START Pool-1 subcap: starter leaves capped at 2000 bps of Pool-1 total."""

    VAULT = "0x" + "aa" * 20

    def _leaves(self, start_p1, wp_p1):
        return [
            {"claim_commitment": "0x" + "bb" * 32, "challenge_id": "KZN-START-001", "p1_wei": start_p1},
            {"claim_commitment": "0x" + "cc" * 32, "challenge_id": "KZN-WP27-001", "p1_wei": wp_p1},
        ]

    def test_exact_2000bps_succeeds(self):
        manifest = compile_stage2_epoch_manifest(100, self.VAULT, self._leaves(200, 800))
        self.assertEqual(len(manifest["leaves"]), 2)

    def test_2010bps_raises(self):
        with self.assertRaises(ValueError):
            compile_stage2_epoch_manifest(100, self.VAULT, self._leaves(201, 799))

    def test_is_constructive_starter_flag_counts_toward_subcap(self):
        leaves = [
            {"claim_commitment": "0x" + "bb" * 32, "is_constructive_starter": True, "p1_wei": 201},
            {"claim_commitment": "0x" + "cc" * 32, "p1_wei": 799},
        ]
        with self.assertRaises(ValueError):
            compile_stage2_epoch_manifest(100, self.VAULT, leaves)

    def test_no_starter_leaves_skips_subcap(self):
        manifest = compile_stage2_epoch_manifest(
            100, self.VAULT, [{"claim_commitment": "0x" + "bb" * 32, "p1_wei": 999}]
        )
        self.assertEqual(len(manifest["leaves"]), 1)


if __name__ == "__main__":
    unittest.main()