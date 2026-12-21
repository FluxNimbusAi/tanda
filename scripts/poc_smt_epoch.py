"""Deterministic Sparse Merkle Tree proof of concept for epoch settlement.

Card t_9d121415 (POT_Pass2.13b_GameTheory, owner order d3b0m3n).

Zero dependencies: stdlib hashlib only, no RNG, no network, no Part I
constants. The tree commits over the canonical settlement tuple

    (epoch_id, nullifier_commitment, pool1_q, pool2_q, pool3_q)

keyed by the low `depth` bits of the nullifier commitment, so the same
tuple always produces the same leaf, the same key, and the same root.
Inclusion proofs carry the leaf plus the sibling path with side flags and
recompute to the root with plain SHA-256.

This is a design proof of concept for the epoch settlement lane; it is
deliberately self-contained so the settlement design can be audited in
isolation before any registry contract lands.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Optional, TypedDict

ZERO32 = b"\x00" * 32
LEAF_TAG = b"TSE-P1-LF"  # domain separation tag for leaves
NODE_TAG = b"TSE-P1-N0"  # domain separation tag for internal nodes

DEFAULT_DEPTH = 20
MAX_DEPTH = 64


class ProofStep(TypedDict):
    side: str  # "left" when the proven node is the left child of its parent
    hash: str  # 0x-prefixed sibling hash at that level


class InclusionProof(TypedDict):
    leaf: str  # 0x-prefixed leaf commitment
    root: str  # 0x-prefixed root the proof was built against
    path: List[ProofStep]


def _require_u64(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int")
    if value < 0 or value > 0xFFFFFFFFFFFFFFFF:
        raise ValueError(f"{name} must be within uint64 range")
    return value


def _require_nullifier(nullifier_commitment: str) -> bytes:
    if not isinstance(nullifier_commitment, str):
        raise TypeError("nullifier_commitment must be a hex string")
    text = nullifier_commitment
    if text.startswith("0x") or text.startswith("0X"):
        text = text[2:]
    if len(text) != 64:
        raise ValueError("nullifier_commitment must be 64 hex characters")
    try:
        return bytes.fromhex(text)
    except ValueError as exc:
        raise ValueError("nullifier_commitment must be valid hex") from exc


def leaf_commitment(
    epoch_id: int,
    nullifier_commitment: str,
    pool1_q: int,
    pool2_q: int,
    pool3_q: int,
) -> bytes:
    """Canonical 32 byte commitment over the settlement tuple."""
    _require_u64("epoch_id", epoch_id)
    nullifier = _require_nullifier(nullifier_commitment)
    p1 = _require_u64("pool1_q", pool1_q)
    p2 = _require_u64("pool2_q", pool2_q)
    p3 = _require_u64("pool3_q", pool3_q)
    payload = (
        LEAF_TAG
        + epoch_id.to_bytes(8, "big")
        + nullifier
        + p1.to_bytes(8, "big")
        + p2.to_bytes(8, "big")
        + p3.to_bytes(8, "big")
    )
    return hashlib.sha256(payload).digest()


def node_hash(left: bytes, right: bytes) -> bytes:
    """Tagged SHA-256 internal node hash."""
    return hashlib.sha256(NODE_TAG + left + right).digest()


class SparseMerkleTree:
    """Deterministic sparse Merkle tree over nullifier keyed settlement rows."""

    def __init__(self, depth: int = DEFAULT_DEPTH) -> None:
        if isinstance(depth, bool) or not isinstance(depth, int):
            raise TypeError("depth must be an int")
        if depth < 1 or depth > MAX_DEPTH:
            raise ValueError(f"depth must be within 1..{MAX_DEPTH}")
        self._depth = depth
        self._leaves: Dict[int, bytes] = {}
        self._levels: Optional[List[Dict[int, bytes]]] = None
        self._root_hex: Optional[str] = None
        # Empty subtree hashes: level 0 is a zero leaf placeholder, every
        # higher level hashes the empty child on both sides.
        empty: List[bytes] = [ZERO32]
        for _ in range(depth):
            empty.append(node_hash(empty[-1], empty[-1]))
        self._empty = empty

    @property
    def depth(self) -> int:
        return self._depth

    def _key(self, nullifier_commitment: str) -> int:
        raw = _require_nullifier(nullifier_commitment)
        return int.from_bytes(raw, "big") & ((1 << self._depth) - 1)

    def insert(
        self,
        epoch_id: int,
        nullifier_commitment: str,
        pool1_q: int,
        pool2_q: int,
        pool3_q: int,
    ) -> None:
        """Commit one settlement row. Duplicate nullifiers are double spends."""
        key = self._key(nullifier_commitment)
        if key in self._leaves:
            raise ValueError("duplicate nullifier commitment: double spend attempt")
        self._leaves[key] = leaf_commitment(
            epoch_id, nullifier_commitment, pool1_q, pool2_q, pool3_q
        )
        self._levels = None
        self._root_hex = None

    def _build_levels(self) -> List[Dict[int, bytes]]:
        """Rebuild every level bottom-up. Level L nodes are keyed by their
        subtree start in level-L units; a node at start s covers keys
        [s * 2^L, (s + 1) * 2^L) and its parent sits at start s >> 1."""
        if self._levels is not None:
            return self._levels
        cur: Dict[int, bytes] = dict(self._leaves)
        levels: List[Dict[int, bytes]] = [cur]
        if not cur:
            # Empty tree: every level is the empty subtree hash, so the
            # root is simply the empty hash at the configured depth.
            for level in range(self._depth):
                cur = {0: self._empty[level + 1]}
                levels.append(cur)
        else:
            for level in range(self._depth):
                nxt: Dict[int, bytes] = {}
                by_parent: Dict[int, List[tuple]] = {}
                for start, h in cur.items():
                    by_parent.setdefault(start >> 1, []).append((start & 1, h))
                for parent, kids in by_parent.items():
                    kids.sort(key=lambda item: item[0])
                    if len(kids) == 2:
                        left, right = kids[0][1], kids[1][1]
                    else:
                        side, only = kids[0]
                        empty = self._empty[level]
                        left, right = (only, empty) if side == 0 else (empty, only)
                    nxt[parent] = node_hash(left, right)
                cur = nxt
                levels.append(cur)
        root = levels[self._depth]
        if len(root) != 1 or 0 not in root:
            raise AssertionError("sparse tree failed to converge to a single root")
        self._levels = levels
        self._root_hex = "0x" + next(iter(root.values())).hex()
        return levels

    def root(self) -> str:
        """0x-prefixed root commitment over all inserted rows."""
        self._build_levels()
        if self._root_hex is None:
            raise AssertionError("root failed to compute")
        return self._root_hex

    def inclusion_proof(self, nullifier_commitment: str) -> InclusionProof:
        """Sibling path from the leaf for one nullifier commitment up to the root."""
        key = self._key(nullifier_commitment)
        if key not in self._leaves:
            raise KeyError(
                f"nullifier commitment not present in tree: {nullifier_commitment}"
            )
        levels = self._build_levels()
        leaf = self._leaves[key]
        path: List[ProofStep] = []
        start = key
        for level in range(self._depth):
            sibling_start = start ^ 1
            sibling = levels[level].get(sibling_start, self._empty[level])
            path.append(
                {
                    "side": "left" if (start & 1) == 0 else "right",
                    "hash": "0x" + sibling.hex(),
                }
            )
            start >>= 1
        root = self.root()
        return InclusionProof(leaf="0x" + leaf.hex(), root=root, path=path)


def verify_inclusion(proof: InclusionProof, root_hex: str) -> bool:
    """Recompute the root from a leaf and its sibling path. Never throws."""
    try:
        running = bytes.fromhex(proof["leaf"][2:])
        for step in proof["path"]:
            sibling = bytes.fromhex(step["hash"][2:])
            # "side" marks the proven node's own slot: a left child hashes
            # in front of its sibling, a right child hashes behind it.
            if step["side"] == "left":
                running = node_hash(running, sibling)
            else:
                running = node_hash(sibling, running)
    except (KeyError, TypeError, ValueError):
        return False
    return "0x" + running.hex() == root_hex


def main() -> int:
    rows = [
        (1, "aa" * 32, 100, 200, 300),
        (1, "bb" * 32, 50, 60, 70),
        (2, "cc" * 32, 1, 2, 3),
    ]
    tree = SparseMerkleTree()
    for epoch_id, nullifier, p1, p2, p3 in rows:
        tree.insert(epoch_id, nullifier, p1, p2, p3)
    root = tree.root()
    proof = tree.inclusion_proof("bb" * 32)
    ok = verify_inclusion(proof, root)
    tampered = InclusionProof(leaf=proof["leaf"], root=proof["root"], path=list(proof["path"]))
    tampered["path"][0]["hash"] = "0x" + "ff" * 32
    tampered_ok = verify_inclusion(tampered, root)
    print(f"depth: {tree.depth}")
    print(f"rows: {len(rows)}")
    print(f"root: {root}")
    print(f"inclusion proof verifies: {ok}")
    print(f"tampered proof verifies: {tampered_ok}")
    assert ok and not tampered_ok
    return 0


if __name__ == "__main__":
    raise SystemExit(main())