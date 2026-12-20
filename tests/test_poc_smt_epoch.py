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
    SparseMerkleTree,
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
        allowed = {"__future__", "hashlib", "typing"}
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


if __name__ == "__main__":
    unittest.main()