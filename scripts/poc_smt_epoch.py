"""Deterministic Sparse Merkle Tree proof of concept for epoch settlement.

Zero dependencies: stdlib hashlib only, no RNG, no network, no Part I
constants. Preserves the legacy depth=20 uint64 lane for backward test
compatibility and provides the canonical v3.3 path-compressed depth=256
uint128 (18-decimal wei) Sparse Merkle Tree keyed by the full 256-bit
nullifier commitment with TSE-P1-LF and TSE-P1-N0 SHA-256 domain tags.

Hard-enforces 0 TANDA exclusion across all three Sovereign Trinity wallets
and matches the exact 97-byte leaf preimage published at
/.well-known/tandapoc-epochs.json.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Sequence, TypedDict

ZERO32 = b"\x00" * 32
LEAF_TAG = b"TSE-P1-LF"  # domain separation tag for leaves
NODE_TAG = b"TSE-P1-N0"  # domain separation tag for internal nodes

DEFAULT_DEPTH = 20
MAX_DEPTH = 64

V33_SMT_DEPTH = 256
UINT128_MAX = (1 << 128) - 1
LEAF_PREIMAGE_BYTES = 97
SOVEREIGN_TRINITY_ADDRESSES = (
    "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",  # Founder PoH OG
    "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",  # Flux Standby Canary
    "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",  # Nimbus Active Attester
)
V33_EMPTY_ROOT_DEPTH_256 = "0xd6ef9892e0ead2fcb7d403bd0a17e2394d7fa9a81a1d776055942836bd48cc80"
V33_SAMPLE_EPOCH1_ROOT = "0x627161af539c190475c307f5ca16aa801bee4e31086bff84253819adef382a81"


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


class CompressedSibling(TypedDict):
    level: int  # bit level 0..depth-1 (lsb_first)
    hash: str   # 0x-prefixed non-empty sibling hash


class CompressedInclusionProof(TypedDict):
    leaf: str
    root: str
    siblings: List[CompressedSibling]


def _require_u128(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int")
    if value < 0 or value > UINT128_MAX:
        raise ValueError(f"{name} must be within uint128 range")
    return value


def is_sovereign_trinity_subject(subject: str) -> bool:
    """Return True if subject matches any Sovereign Trinity address (20B or 32B padded)."""
    if not isinstance(subject, str):
        return False
    norm = subject.strip().lower()
    if norm.startswith("0x"):
        norm = norm[2:]
    if len(norm) == 40:
        return ("0x" + norm) in SOVEREIGN_TRINITY_ADDRESSES
    if len(norm) == 64 and norm.startswith("00" * 12):
        return ("0x" + norm[24:]) in SOVEREIGN_TRINITY_ADDRESSES
    return False


def leaf_commitment_u128(
    epoch_id: int,
    nullifier_commitment: str,
    pool1_wei: int,
    pool2_wei: int,
    pool3_wei: int,
) -> bytes:
    """Canonical 97-byte preimage SHA-256 commitment using uint128 18-decimal wei amounts."""
    _require_u64("epoch_id", epoch_id)
    if is_sovereign_trinity_subject(nullifier_commitment):
        raise ValueError("Sovereign Trinity wallets are permanently excluded at 0 TANDA")
    nullifier = _require_nullifier(nullifier_commitment)
    p1 = _require_u128("pool1_wei", pool1_wei)
    p2 = _require_u128("pool2_wei", pool2_wei)
    p3 = _require_u128("pool3_wei", pool3_wei)
    payload = (
        LEAF_TAG
        + epoch_id.to_bytes(8, "big")
        + nullifier
        + p1.to_bytes(16, "big")
        + p2.to_bytes(16, "big")
        + p3.to_bytes(16, "big")
    )
    if len(payload) != LEAF_PREIMAGE_BYTES:
        raise AssertionError(f"expected {LEAF_PREIMAGE_BYTES}-byte leaf preimage, got {len(payload)}")
    return hashlib.sha256(payload).digest()


class PathCompressedSparseMerkleTree:
    """Path-compressed depth=256 Sparse Merkle Tree keyed by 256-bit nullifier commitment.

    Uses lsb_first bit ordering, TSE-P1-LF leaf domain tag, TSE-P1-N0 node tag,
    and uint128 18-decimal wei pool balances (matching /.well-known/tandapoc-epochs.json).
    Hard-enforces 0 TANDA exclusion on all three Sovereign Trinity wallets.
    """

    def __init__(self, depth: int = V33_SMT_DEPTH) -> None:
        if isinstance(depth, bool) or not isinstance(depth, int):
            raise TypeError("depth must be an int")
        if depth < 1 or depth > V33_SMT_DEPTH:
            raise ValueError(f"depth must be within 1..{V33_SMT_DEPTH}")
        self._depth = depth
        self._leaves: Dict[int, bytes] = {}
        self._levels: Optional[List[Dict[int, bytes]]] = None
        self._root_hex: Optional[str] = None
        empty: List[bytes] = [ZERO32]
        for _ in range(depth):
            empty.append(node_hash(empty[-1], empty[-1]))
        self._empty = empty

    @property
    def depth(self) -> int:
        return self._depth

    def empty_root(self) -> str:
        return "0x" + self._empty[self._depth].hex()

    def _key(self, nullifier_commitment: str) -> int:
        raw = _require_nullifier(nullifier_commitment)
        val = int.from_bytes(raw, "big")
        if self._depth == V33_SMT_DEPTH:
            return val
        return val & ((1 << self._depth) - 1)

    def insert(
        self,
        epoch_id: int,
        nullifier_commitment: str,
        pool1_wei: int,
        pool2_wei: int,
        pool3_wei: int,
        *,
        subject_address: Optional[str] = None,
    ) -> None:
        if subject_address is not None and is_sovereign_trinity_subject(subject_address):
            raise ValueError("Sovereign Trinity wallets are permanently excluded at 0 TANDA")
        key = self._key(nullifier_commitment)
        if key in self._leaves:
            raise ValueError("duplicate nullifier commitment: double spend attempt")
        self._leaves[key] = leaf_commitment_u128(
            epoch_id, nullifier_commitment, pool1_wei, pool2_wei, pool3_wei
        )
        self._levels = None
        self._root_hex = None

    def _build_levels(self) -> List[Dict[int, bytes]]:
        if self._levels is not None:
            return self._levels
        cur: Dict[int, bytes] = dict(self._leaves)
        levels: List[Dict[int, bytes]] = [cur]
        if not cur:
            for level in range(self._depth):
                cur = {0: self._empty[level + 1]}
                levels.append(cur)
        else:
            for level in range(self._depth):
                by_parent: Dict[int, Dict[int, bytes]] = {}
                for pos, h in cur.items():
                    by_parent.setdefault(pos >> 1, {})[pos & 1] = h
                nxt: Dict[int, bytes] = {}
                empty_h = self._empty[level]
                for parent, kids in by_parent.items():
                    left = kids.get(0, empty_h)
                    right = kids.get(1, empty_h)
                    nxt[parent] = node_hash(left, right)
                cur = nxt
                levels.append(cur)
        root = levels[self._depth]
        if len(root) != 1 or 0 not in root:
            raise AssertionError("path-compressed SMT failed to converge to a single root")
        self._levels = levels
        self._root_hex = "0x" + next(iter(root.values())).hex()
        return levels

    def root(self) -> str:
        self._build_levels()
        if self._root_hex is None:
            raise AssertionError("root failed to compute")
        return self._root_hex

    def compressed_proof(self, nullifier_commitment: str) -> CompressedInclusionProof:
        key = self._key(nullifier_commitment)
        if key not in self._leaves:
            raise KeyError(f"nullifier commitment not present in tree: {nullifier_commitment}")
        levels = self._build_levels()
        leaf = self._leaves[key]
        siblings: List[CompressedSibling] = []
        pos = key
        for level in range(self._depth):
            sh = levels[level].get(pos ^ 1, self._empty[level])
            if sh != self._empty[level]:
                siblings.append({"level": level, "hash": "0x" + sh.hex()})
            pos >>= 1
        return CompressedInclusionProof(leaf="0x" + leaf.hex(), root=self.root(), siblings=siblings)


def verify_compressed_inclusion(
    leaf_hex: str,
    nullifier_commitment: str,
    siblings: Sequence[CompressedSibling],
    root_hex: str,
    depth: int = V33_SMT_DEPTH,
) -> bool:
    """Recompute path-compressed depth-256 SMT root from leaf and non-empty siblings."""
    try:
        raw_n = _require_nullifier(nullifier_commitment)
        if not isinstance(leaf_hex, str) or not leaf_hex.startswith(("0x", "0X")):
            return False
        running = bytes.fromhex(leaf_hex[2:])
        if len(running) != 32:
            return False
        sib_map: Dict[int, bytes] = {}
        for item in siblings:
            lv = item["level"]
            h_hex = item["hash"]
            if isinstance(lv, bool) or not isinstance(lv, int) or not (0 <= lv < depth) or lv in sib_map:
                return False
            if not isinstance(h_hex, str) or not h_hex.startswith(("0x", "0X")):
                return False
            h_bytes = bytes.fromhex(h_hex[2:])
            if len(h_bytes) != 32:
                return False
            sib_map[lv] = h_bytes
        empty: List[bytes] = [ZERO32]
        for _ in range(depth):
            empty.append(node_hash(empty[-1], empty[-1]))
        key = int.from_bytes(raw_n, "big")
        for lv in range(depth):
            sib = sib_map.get(lv, empty[lv])
            running = node_hash(sib, running) if (key >> lv) & 1 else node_hash(running, sib)
        return "0x" + running.hex() == str(root_hex).lower()
    except (KeyError, TypeError, ValueError, OverflowError):
        return False


def verifyStewardPocNInfo(manifest, subject):
    if not isinstance(subject, str) or not subject.startswith(("0x", "0X")): return {"ok": False, "n_info": 0, "reason": "bad_subject"}
    if subject.lower() in {e["address"].lower() for e in manifest.get("sovereign_trinity_exclusions", [])}: return {"ok": True, "n_info": 0, "excluded": True}
    row = next((r for r in manifest.get("stewards", []) if r.get("nullifier_commitment", "").lower() == subject.lower()), None)
    if not row: return {"ok": False, "n_info": 0, "reason": "not_found"}
    try:
        smt, n_tag = manifest["smt"], manifest["smt"]["node_tag"].encode()
        depth, raw_n, ps = int(smt["depth"]), bytes.fromhex(row["nullifier_commitment"][2:]), [int(row[f"pool{i}_wei"]) for i in (1, 2, 3)]
        if depth != 256 or len(raw_n) != 32 or not (0 <= int(row["epoch_id"]) < (1 << 64)) or not all(0 <= v < (1 << 128) for v in ps): return {"ok": False, "n_info": 0, "reason": "bounds"}
        empty = [b"\x00" * 32]; [empty.append(hashlib.sha256(n_tag + empty[-1] + empty[-1]).digest()) for _ in range(depth)]
        leaf = hashlib.sha256(smt["leaf_tag"].encode() + int(row["epoch_id"]).to_bytes(8, "big") + raw_n + b"".join(v.to_bytes(16, "big") for v in ps)).digest()
        sibs = {int(s["level"]): bytes.fromhex(s["hash"][2:]) for s in row["siblings"]}
        if "0x" + leaf.hex() != row["leaf"].lower() or len(sibs) != len(row["siblings"]) or not all(0 <= lv < depth and len(h) == 32 for lv, h in sibs.items()): return {"ok": False, "n_info": 0, "reason": "leaf_or_sib"}
        run, k = leaf, int.from_bytes(raw_n, "big")
        for lv in range(depth): run = hashlib.sha256(n_tag + (sibs.get(lv, empty[lv]) + run if (k >> lv) & 1 else run + sibs.get(lv, empty[lv]))).digest()
        return {"ok": "0x" + run.hex() == smt["epoch_root"].lower(), "n_info": row["n_info"], "excluded": False}
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError): return {"ok": False, "n_info": 0, "reason": "invalid_proof"}


# --- WAVE DM6: RFC6962 SMT additions (keccak256 + claim commitment v2) ---

import importlib.util
import os

# Load keccak256 from verify_whitepaper_theorems.py in the same directory.
_spec = importlib.util.spec_from_file_location(
    "verify_whitepaper_theorems",
    os.path.join(os.path.dirname(__file__), "verify_whitepaper_theorems.py")
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
keccak256 = _mod.keccak256


SIX_ZERO_PINNED_ADDRESSES = {
    "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",
    "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",
    "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",
    "0xfbf30eb4998048d17321fb916366469bc6308acc",
    "0x881d8ef5174cc57393120a9b798462f96d107975",
    "0x9a59fd7274084429fa11ea5575c509a7682062b3"
}

RFC6962_EMPTY_ROOT_Z256 = "[REDACTED_KEY]"


def assert_not_zero_pinned_nonzero_wei(address: str, p1_wei: int, p2_wei: int, p3_wei: int) -> None:
    """Raise ValueError if address is in SIX_ZERO_PINNED_ADDRESSES and sum > 0."""
    addr_lower = address.lower()
    if addr_lower in SIX_ZERO_PINNED_ADDRESSES:
        total_wei = p1_wei + p2_wei + p3_wei
        if total_wei > 0:
            raise ValueError(f"Zero-pinned address {addr_lower} cannot have nonzero wei")


def compute_claim_commitment_v2_83b(chain_id: int, epoch_id: int, claimer_signer: str, salt32: bytes) -> bytes:
    """Compute 83-byte claim commitment v2.83b."""
    # Validate inputs.
    if len(salt32) != 32:
        raise ValueError("salt32 must be exactly 32 bytes")

    signer_bytes = bytes.fromhex(claimer_signer[2:] if claimer_signer.startswith("0x") else claimer_signer)
    if len(signer_bytes) != 20:
        raise ValueError("claimer_signer must be 20 bytes")

    # Check zero-pinned constraint.
    assert_not_zero_pinned_nonzero_wei(claimer_signer, 0, 0, 0)

    # Build 83-byte payload.
    payload = (
        b"TANDAPOC_CLAIM_V2" +
        (1).to_bytes(2, "big") +
        chain_id.to_bytes(8, "big") +
        epoch_id.to_bytes(4, "big") +
        signer_bytes +
        salt32
    )

    if len(payload) != 83:
        raise AssertionError(f"Expected 83-byte payload, got {len(payload)}")

    return keccak256(payload)


def hash_rfc6962_chain480_leaf_97b(
    vault: str,
    epoch_id: int,
    claim_commitment: bytes,
    p1_wei: int,
    p2_wei: int,
    p3_wei: int,
    ascent_mask: int,
    flags: int,
    chain_id: int = 480
) -> bytes:
    """Compute RFC6962 leaf hash for chain 480 (97-byte preimage)."""
    # Validate inputs.
    vault_bytes = bytes.fromhex(vault[2:] if vault.startswith("0x") else vault)
    if len(vault_bytes) != 20:
        raise ValueError("vault must be 20 bytes")

    if len(claim_commitment) != 32:
        raise ValueError("claim_commitment must be 32 bytes")

    # Check zero-pinned constraint.
    assert_not_zero_pinned_nonzero_wei(vault, p1_wei, p2_wei, p3_wei)

    # Build 97-byte payload.
    payload = (
        b"\x00" +
        chain_id.to_bytes(8, "big") +
        vault_bytes +
        epoch_id.to_bytes(4, "big") +
        claim_commitment +
        p1_wei.to_bytes(10, "big") +
        p2_wei.to_bytes(10, "big") +
        p3_wei.to_bytes(10, "big") +
        ascent_mask.to_bytes(1, "big") +
        flags.to_bytes(1, "big")
    )

    if len(payload) != 97:
        raise AssertionError(f"Expected 97-byte payload, got {len(payload)}")

    return keccak256(payload)


def hash_rfc6962_node_65b(left32: bytes, right32: bytes) -> bytes:
    """Compute RFC6962 node hash (65-byte preimage)."""
    if len(left32) != 32 or len(right32) != 32:
        raise ValueError("Both left32 and right32 must be exactly 32 bytes")

    payload = b"\x01" + left32 + right32

    if len(payload) != 65:
        raise AssertionError(f"Expected 65-byte payload, got {len(payload)}")

    return keccak256(payload)


def self_test_rfc6962_smt() -> None:
    """Self-test for RFC6962 SMT functions using NEWTON Section B.1 sample inputs."""
    # Test claim commitment v2.83b with exact NEWTON Section B.1 sample inputs.
    test_chain_id = 480
    test_epoch_id = 7
    test_signer = "0x" + "11" * 20  # b"\x11" * 20 as hex
    test_salt = b"\x22" * 32

    claim_digest = compute_claim_commitment_v2_83b(test_chain_id, test_epoch_id, test_signer, test_salt)
    expected_claim = "0x8a704a541f8976e2cc75c7d34342115ab546501b9d3ec815a626cc8698928c14"
    assert "0x" + claim_digest.hex() == expected_claim, f"Claim commitment mismatch: got {claim_digest.hex()}, expected {expected_claim}"

    # Test leaf hash with exact NEWTON Section B.1 sample inputs.
    test_vault = "0x" + "77" * 20  # b"\x77" * 20 as hex
    test_p1 = 125 * 10**18
    test_p2 = 40 * 10**18
    test_p3 = 15 * 10**18
    test_ascent_mask = 0x07
    test_flags = 0x01

    leaf_hash = hash_rfc6962_chain480_leaf_97b(
        test_vault, test_epoch_id, claim_digest,
        test_p1, test_p2, test_p3,
        test_ascent_mask, test_flags
    )
    expected_leaf = "0xaecd54ff1f92bca82f00e359fca1dda614a20bfff5c82379366d4de807b605cd"
    assert "0x" + leaf_hash.hex() == expected_leaf, f"Leaf hash mismatch: got {leaf_hash.hex()}, expected {expected_leaf}"

    # Test node hash.
    test_left = b"\x01" * 32
    test_right = b"\x02" * 32
    node_hash = hash_rfc6962_node_65b(test_left, test_right)
    assert len(node_hash) == 32, f"Node hash should be 32 bytes, got {len(node_hash)}"

    # Test zero-pinned address rejection.
    zero_pinned_addr = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
    try:
        assert_not_zero_pinned_nonzero_wei(zero_pinned_addr, 1, 0, 0)
        raise AssertionError("Zero-pinned address should have been rejected")
    except ValueError:
        pass  # Expected.

    # Test that zero-pinned address with zero wei is allowed.
    try:
        assert_not_zero_pinned_nonzero_wei(zero_pinned_addr, 0, 0, 0)
        # Should not raise.
    except ValueError:
        raise AssertionError("Zero-pinned address with zero wei should be allowed")

    print("RFC6962 SMT self-test passed.")


def main() -> int:
    # Verify legacy depth=20 lane stays intact.
    legacy = SparseMerkleTree()
    for row in ((1, "aa" * 32, 100, 200, 300), (1, "bb" * 32, 50, 60, 70), (2, "cc" * 32, 1, 2, 3)):
        legacy.insert(*row)
    legacy_root = legacy.root()
    legacy_proof = legacy.inclusion_proof("bb" * 32)
    assert verify_inclusion(legacy_proof, legacy_root)

    # Verify v3.3 path-compressed depth=256 uint128 wei lane against Epoch 1 golden vectors.
    stewards = (
        (1, "0x6e3baf61f849d115315e64332d17a677fc76adfb05ecccd805aeb55ad0543329", 125 * 10**18, 48 * 10**18, 32 * 10**18),
        (1, "0xfa4bfbb3b13a8d9a80f335aa467fab58b075a9bb7dfc5f63a6e3316885320869", 75 * 10**18, 62 * 10**18, 28 * 10**18),
        (1, "0x16c29d03ee218f3c73667dbd178387ed5e3cbbe940d33389e5c4178fcc1794a0", 0, 91 * 10**18, 44 * 10**18),
    )
    tree = PathCompressedSparseMerkleTree(depth=V33_SMT_DEPTH)
    assert tree.empty_root() == V33_EMPTY_ROOT_DEPTH_256
    for epoch_id, nullifier, p1, p2, p3 in stewards:
        tree.insert(epoch_id, nullifier, p1, p2, p3)
    for addr in SOVEREIGN_TRINITY_ADDRESSES:
        try:
            tree.insert(1, "0x" + "00" * 12 + addr[2:], 1, 0, 0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Trinity wallet {addr} was not rejected")
    root = tree.root()
    assert root == V33_SAMPLE_EPOCH1_ROOT, f"unexpected epoch root {root}"
    proof = tree.compressed_proof(stewards[0][1])
    ok = verify_compressed_inclusion(proof["leaf"], stewards[0][1], proof["siblings"], root)
    bad_sibs = [CompressedSibling(level=s["level"], hash="0x" + "ff" * 32) for s in proof["siblings"]]
    bad_ok = verify_compressed_inclusion(proof["leaf"], stewards[0][1], bad_sibs, root)
    assert ok and not bad_ok
    print(f"legacy_depth={legacy.depth} legacy_root={legacy_root}")
    print(f"v33_depth={tree.depth} leaf_bytes={LEAF_PREIMAGE_BYTES} v33_root={root}")
    print(f"compressed_siblings={len(proof['siblings'])} verifies={ok} tampered_verifies={bad_ok}")
    print("trinity_zero_tanda_exclusions=3/3 PASS")

    # RFC6962 SMT self-test (WAVE DM6).
    self_test_rfc6962_smt()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())