"""Onchain Provenance SHA-256 Merkle Anchor Engine for TandaSwarm receipts.

Stdlib-only module operating strictly inside <LOCAL_WORKSPACE>\\antigravity-workbench:
- Reads audited runs from a tandabuild_manifest.json snapshot
- Computes sorted-pair binary SHA-256 Merkle tree across verified REPORT.json digests
- Exposes verify_merkle_proof(task_id, report_sha256, proof_hex_list, root_hex)
- Formats a ready-to-attest World Chain 480 / EAS provenance payload
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path
from typing import Any

WORKBENCH_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = (
    WORKBENCH_ROOT / "handoff" / "from_ag" / "tandabuild_ledger_r3" / "tandabuild_manifest.json"
)


def compute_leaf(task_id: str, report_sha256: str) -> bytes:
    """Compute domain-separated SHA-256 leaf digest for a verified Swarm run."""
    payload = b"TANDASWARM_LEAF_V1:" + task_id.encode("utf-8") + b":" + report_sha256.lower().encode("utf-8")
    return hashlib.sha256(payload).digest()


def hash_pair(left: bytes, right: bytes) -> bytes:
    """Sorted-pair domain-separated internal node hash (EVM/Solidity compatible)."""
    lo, hi = (left, right) if left <= right else (right, left)
    return hashlib.sha256(b"TANDASWARM_NODE_V1:" + lo + hi).digest()


def verify_merkle_proof(
    task_id: str,
    report_sha256: str,
    proof_hex_list: list[str],
    root_hex: str,
) -> bool:
    """Verify a sorted-pair SHA-256 Merkle inclusion proof against a 0x/64-hex root."""
    try:
        current = compute_leaf(task_id, report_sha256)
        for sib_hex in proof_hex_list:
            clean_sib = sib_hex.removeprefix("0x").lower()
            sib = bytes.fromhex(clean_sib)
            if len(sib) != 32:
                return False
            current = hash_pair(current, sib)
        expected = root_hex.removeprefix("0x").lower()
        return current.hex() == expected
    except Exception:
        return False


def build_merkle_anchor(manifest_path: Path) -> dict[str, Any]:
    """Build sorted-pair binary Merkle tree & proofs from a TandaBuild manifest."""
    resolved_manifest = manifest_path.resolve()
    resolved_manifest.relative_to(WORKBENCH_ROOT.resolve())

    manifest = json.loads(resolved_manifest.read_text(encoding="utf-8"))
    totals = manifest.get("totals") or {}
    mismatches = int(totals.get("mismatches", 0))
    if mismatches != 0:
        raise ValueError(f"Refusing to anchor manifest with mismatches={mismatches}")

    raw_runs = sorted(
        manifest.get("runs") or [],
        key=lambda r: (str(r.get("report_path", "")), str(r.get("report_sha256", ""))),
    )

    leaves: list[dict[str, Any]] = []
    nodes: list[bytes] = []
    for r in raw_runs:
        task_id = str(r.get("task_id") or Path(str(r.get("report_path", "unknown"))).parent.name)
        rep_sha = str(r.get("report_sha256") or "").lower()
        if len(rep_sha) != 64:
            raise ValueError(f"Invalid report_sha256 on run {task_id}: {rep_sha}")
        if int(r.get("mismatches", 0)) != 0:
            raise ValueError(f"Run {task_id} has non-zero mismatches")
        leaf_digest = compute_leaf(task_id, rep_sha)
        leaves.append(
            {
                "index": len(leaves),
                "task_id": task_id,
                "report_path": str(r.get("report_path", "")),
                "report_sha256": rep_sha,
                "artifact_count": int(r.get("artifact_count", 0)),
                "verdict": str(r.get("verdict", "")),
                "ts": str(r.get("ts", "")),
                "leaf_sha256": "0x" + leaf_digest.hex(),
            }
        )
        nodes.append(leaf_digest)

    if not nodes:
        raise ValueError("Manifest contains zero verified runs")

    # Track sibling path per leaf cleanly bottom-up (duplicate odd last node safely)
    proofs: list[list[str]] = [[] for _ in leaves]
    level: list[tuple[bytes, list[int]]] = [(d, [i]) for i, d in enumerate(nodes)]

    while len(level) > 1:
        next_level: list[tuple[bytes, list[int]]] = []
        i = 0
        while i < len(level):
            left_hash, left_indices = level[i]
            if i + 1 < len(level):
                right_hash, right_indices = level[i + 1]
            else:
                right_hash, right_indices = left_hash, []
            for idx in left_indices:
                proofs[idx].append("0x" + right_hash.hex())
            for idx in right_indices:
                proofs[idx].append("0x" + left_hash.hex())
            next_level.append((hash_pair(left_hash, right_hash), left_indices + right_indices))
            i += 2
        level = next_level

    root_hex = "0x" + level[0][0].hex()
    verified_count = 0
    for idx, leaf in enumerate(leaves):
        leaf["proof"] = proofs[idx]
        ok = verify_merkle_proof(
            leaf["task_id"],
            leaf["report_sha256"],
            leaf["proof"],
            root_hex,
        )
        leaf["self_verified"] = ok
        if ok:
            verified_count += 1

    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema": "tandaswarm-merkle-anchor/v1",
        "ts": now_utc,
        "source_manifest": str(resolved_manifest.relative_to(WORKBENCH_ROOT.resolve()).as_posix()),
        "merkle_root": root_hex,
        "leaf_count": len(leaves),
        "artifact_count": int(totals.get("artifacts", 0)),
        "mismatches": mismatches,
        "verified_proofs": verified_count,
        "world_chain_480_eas_payload": {
            "chain_id": 480,
            "network": "World Chain Mainnet",
            "attester": "Aeye / TandaSwarm Line 3 Auditor",
            "schema_label": "TandaSwarm Daily Provenance Root (bytes32 merkleRoot, uint32 runCount, uint32 artifactCount)",
            "merkle_root": root_hex,
            "run_count": len(leaves),
            "artifact_count": int(totals.get("artifacts", 0)),
            "zero_defect_gate": mismatches == 0 and verified_count == len(leaves),
        },
        "leaves": leaves,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & verify TandaSwarm SHA-256 Merkle provenance anchor.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to tandabuild_manifest.json")
    parser.add_argument("--out", type=Path, required=True, help="Destination JSON file inside workbench")
    parser.add_argument("--self-test", action="store_true", help="Assert all inclusion proofs verify")
    args = parser.parse_args()

    out_path = args.out.resolve()
    out_path.relative_to(WORKBENCH_ROOT.resolve())
    out_path.parent.mkdir(parents=True, exist_ok=True)

    anchor = build_merkle_anchor(args.manifest)
    if args.self_test and anchor["verified_proofs"] != anchor["leaf_count"]:
        raise RuntimeError(
            f"Merkle self-test failed: {anchor['verified_proofs']} != {anchor['leaf_count']}"
        )

    out_bytes = (json.dumps(anchor, indent=2) + "\n").encode("utf-8")
    out_path.write_bytes(out_bytes)
    print(
        f"MERKLE_ROOT={anchor['merkle_root']} VERIFIED={anchor['verified_proofs']}/{anchor['leaf_count']} "
        f"ARTIFACTS={anchor['artifact_count']} MISMATCHES={anchor['mismatches']} OUT_BYTES={len(out_bytes)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
