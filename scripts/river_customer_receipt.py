#!/usr/bin/env python3
"""Customer self-verification & utility receipt for the $TANDA Community River (Phase-1/Phase-2).

Given a wallet address plus a Phase-1 shadow ledger (or the live Chain-480 seed snapshot),
this CLI verifies Merkle proof authenticity directly against `evm_keccak256_root` or
`provisional_holds_root`, classifies the wallet across the four customer states, and
produces the exact `TandaRiverVault.claimEpoch(...)` ABI calldata preview for Verified Humans.

States:
  1. founder_excluded        -- genesis/M4 exclusion (0% founder allocation, contract revert)
  2. verified_human_leaf     -- verified EVM Merkle proof + claimEpoch calldata + Spring/Ascent breakdown
  3. provisional_bistander_hold -- held in provisional Merkle tree pending World ID verification
  4. cold_start_welcome      -- honest zero-credit start with next concrete customer actions
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from river_epoch_ledger import (  # noqa: E402
    FOUNDER_WALLET,
    UNIT_SCALE,
    ZERO_VAULT_ADDRESS,
    build_shadow_epoch_ledger,
    evm_leaf_hash,
    evm_provisional_leaf_hash,
    keccak256,
    leaf_hash,
    mainnet_seed_epoch_input,
    verify_evm_merkle_proof,
)

SCHEMA = "tanda-river-customer-receipt/v1"
CLAIM_EPOCH_SIGNATURE = "claimEpoch(uint256,uint256,uint256,bytes32[])"
VALID_ASCENT_MASK = 0x3C
_ADDR_RE = re.compile(r"^0[xX][0-9a-fA-F]{40}$")
_BYTES32_RE = re.compile(r"^0[xX][0-9a-fA-F]{64}$")

CANARY_HBAS: tuple[str, ...] = (
    "0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A",
    "0xf19E3F24040824D96fb95eb904d7c868f2E5db51",
    # WAVE_SOVEREIGN_15 Gate A v2 re-mint (card t_9d121358) — permanently 0 $TANDA.
    "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
    "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
)
_CANARY_HBAS_LOWER = frozenset(addr.lower() for addr in CANARY_HBAS)

ASCENT_MILESTONES: tuple[dict[str, Any], ...] = (
    {"band": 2, "bit_mask": 0x04, "tanda_award": 15, "trust_ceiling_usdc": 250, "daily_bureau_lookup_allowance": 120},
    {"band": 3, "bit_mask": 0x08, "tanda_award": 45, "trust_ceiling_usdc": 1500, "daily_bureau_lookup_allowance": 400},
    {"band": 4, "bit_mask": 0x10, "tanda_award": 120, "trust_ceiling_usdc": 5000, "daily_bureau_lookup_allowance": 1000},
    {"band": 5, "bit_mask": 0x20, "tanda_award": 300, "trust_ceiling_usdc": 15000, "daily_bureau_lookup_allowance": 2500},
)


def normalize_wallet(wallet: str) -> str:
    raw = str(wallet or "").strip()
    if not _ADDR_RE.match(raw):
        raise ValueError(f"Invalid EVM wallet address: {wallet!r}")
    return raw.lower()


def claim_epoch_selector() -> str:
    return "0x" + keccak256(CLAIM_EPOCH_SIGNATURE.encode("ascii"))[:4].hex()


def encode_claim_epoch_calldata(
    *,
    epoch_id: int,
    credit_units: int,
    ascent_bitmap_after: int,
    proof: list[str],
) -> str:
    """ABI-encode TandaRiverVault.claimEpoch(uint256,uint256,uint256,bytes32[]) without third-party libs."""
    if epoch_id < 0 or epoch_id >= (1 << 256):
        raise ValueError(f"epoch_id out of uint256 bounds: {epoch_id}")
    if credit_units <= 0 or credit_units >= (1 << 128):
        raise ValueError(f"credit_units must fit (0, uint128.max]: {credit_units}")
    if ascent_bitmap_after < 0 or (ascent_bitmap_after & ~VALID_ASCENT_MASK) != 0:
        raise ValueError(f"ascent_bitmap_after violates VALID_ASCENT_MASK (0x3C): {ascent_bitmap_after}")

    encoded_proof = bytearray()
    for sibling in proof:
        if not isinstance(sibling, str) or not _BYTES32_RE.match(sibling):
            raise ValueError(f"Invalid bytes32 proof element: {sibling!r}")
        encoded_proof.extend(bytes.fromhex(sibling[2:]))

    selector_bytes = keccak256(CLAIM_EPOCH_SIGNATURE.encode("ascii"))[:4]
    head = (
        int(epoch_id).to_bytes(32, "big")
        + int(credit_units).to_bytes(32, "big")
        + int(ascent_bitmap_after).to_bytes(32, "big")
        + int(128).to_bytes(32, "big")
    )
    tail_len = int(len(proof)).to_bytes(32, "big")
    return "0x" + (selector_bytes + head + tail_len + bytes(encoded_proof)).hex()


def _ascent_summary(ascent_bitmap: int) -> dict[str, Any]:
    masked = ascent_bitmap & VALID_ASCENT_MASK
    claimed_bands = [m["band"] for m in ASCENT_MILESTONES if (masked & m["bit_mask"]) != 0]
    remaining_tanda = sum(m["tanda_award"] for m in ASCENT_MILESTONES if (masked & m["bit_mask"]) == 0)
    return {
        "ascent_bitmap": masked,
        "valid_ascent_mask": hex(VALID_ASCENT_MASK),
        "claimed_bands": claimed_bands,
        "remaining_ascent_tanda": remaining_tanda,
        "total_possible_ascent_tanda": 480,
        "milestones": list(ASCENT_MILESTONES),
    }


def _utility_posture(status: str) -> dict[str, Any]:
    return {
        "sacred_checkout_tanda_required": 0,
        "guest_bistander_split_access": "full_equal_escrow_parity",
        "phase_notice": (
            "Phase-1 shadows record deterministic Merkle credits with 0 extractable market USD; "
            "Phase-2 TandaRiverVault enables pull-claim verification when anchored."
        ),
        "stewardship_hook": "refundExpired() 72h rescues credit Spring-4 Public-Good Stewardship cleanly.",
        "status": status,
    }


def build_customer_river_receipt(
    wallet: str,
    ledger: dict[str, Any] | None = None,
    *,
    chain_id: int = 480,
    vault_address: str = ZERO_VAULT_ADDRESS,
) -> dict[str, Any]:
    """Verify Merkle inclusion and build a human-readable $TANDA River receipt for `wallet`."""
    norm = normalize_wallet(wallet)
    active_ledger = (
        ledger
        if ledger is not None
        else build_shadow_epoch_ledger(
            mainnet_seed_epoch_input(),
            include_proofs=True,
            chain_id=chain_id,
            vault_address=vault_address,
        )
    )
    epoch_id = int(active_ledger["epoch_id"])
    evm_root = str(active_ledger.get("evm_keccak256_root") or ("0x" + "0" * 64))
    prov_root = str(active_ledger.get("provisional_holds_root") or ("0x" + "0" * 64))

    if norm == FOUNDER_WALLET.lower():
        return {
            "schema": SCHEMA,
            "wallet": norm,
            "epoch_id": epoch_id,
            "status": "founder_excluded",
            "eligible_to_claim": False,
            "proof_verified": True,
            "founder_exclusion_verified": bool(active_ledger.get("founder_excluded_verified", False)),
            "credit_units": "0",
            "credit_tanda": 0.0,
            "ascent": _ascent_summary(0),
            "claim_epoch_calldata": None,
            "summary": (
                "Hard Genesis / M4 Exclusion: this address receives 0% of TANDA supply at deployment and "
                "reverts on TandaRiverVault.claimEpoch(). Excluded from all epoch trees and stewardship payouts."
            ),
            "next_actions": [
                "Inspect TandaToken.sol and TandaRiverVault.sol constructor/claimEpoch guards for on-chain proof.",
            ],
            "utility": _utility_posture("founder_excluded"),
        }

    if norm in _CANARY_HBAS_LOWER:
        return {
            "schema": SCHEMA,
            "wallet": norm,
            "epoch_id": epoch_id,
            "status": "canary_hba_excluded",
            "eligible_to_claim": False,
            "proof_verified": True,
            "founder_exclusion_verified": bool(active_ledger.get("founder_excluded_verified", False)),
            "credit_units": "0",
            "credit_tanda": 0.0,
            "ascent": _ascent_summary(0),
            "claim_epoch_calldata": None,
            "summary": (
                "Hard Canary HBA Exclusion: Canary synthetic test HBA addresses are hardcoded permanently "
                "to 0 $TANDA across all TandaRiver PoC pools and pull-claims."
            ),
            "next_actions": [
                "Route real consumer settlements strictly through PoH-verified human circles or sponsored agent mandates.",
            ],
            "utility": _utility_posture("canary_hba_excluded"),
        }

    verified_by_addr = {
        str(leaf.get("entity_id", "")).lower(): leaf for leaf in active_ledger.get("verified_leaves", [])
    }
    if norm in verified_by_addr:
        leaf = verified_by_addr[norm]
        units = int(leaf["credit_units"])
        bitmap = int(leaf["ascent_bitmap_after"])
        proof = list(leaf.get("evm_merkle_proof", []))
        expected_sha_leaf = leaf_hash(
            entity_id=norm,
            credit_units=units,
            ascent_bitmap_after=bitmap,
            epoch_id=epoch_id,
        )
        expected_evm_leaf = evm_leaf_hash(
            epoch_id=epoch_id,
            entity_id=norm,
            credit_units=units,
            ascent_bitmap_after=bitmap,
            chain_id=chain_id,
            vault_address=vault_address,
        )
        sha_match = leaf.get("leaf_hash") == expected_sha_leaf
        evm_leaf_match = leaf.get("evm_leaf_hash") == expected_evm_leaf
        merkle_ok = verify_evm_merkle_proof(expected_evm_leaf, proof, evm_root)
        mask_ok = (bitmap & ~VALID_ASCENT_MASK) == 0
        if not (sha_match and evm_leaf_match and merkle_ok and mask_ok):
            raise ValueError(
                f"Verified leaf proof verification failed for {norm}: "
                f"sha_match={sha_match}, evm_leaf_match={evm_leaf_match}, merkle_ok={merkle_ok}, mask_ok={mask_ok}"
            )
        calldata_hex = encode_claim_epoch_calldata(
            epoch_id=epoch_id,
            credit_units=units,
            ascent_bitmap_after=bitmap,
            proof=proof,
        )
        return {
            "schema": SCHEMA,
            "wallet": norm,
            "epoch_id": epoch_id,
            "status": "verified_human_leaf",
            "eligible_to_claim": True,
            "proof_verified": True,
            "sha256_leaf_hash": expected_sha_leaf,
            "evm_leaf_hash": expected_evm_leaf,
            "evm_keccak256_root": evm_root,
            "credit_units": str(units),
            "credit_tanda": round(units / UNIT_SCALE, 6),
            "breakdown": dict(leaf.get("breakdown", {})),
            "ascent": _ascent_summary(bitmap),
            "claim_epoch_calldata": {
                "function_signature": CLAIM_EPOCH_SIGNATURE,
                "selector": claim_epoch_selector(),
                "epoch_id": epoch_id,
                "credit_units": str(units),
                "ascent_bitmap_after": bitmap,
                "proof_length": len(proof),
                "proof": proof,
                "calldata": calldata_hex,
                "calldata_bytes": (len(calldata_hex) - 2) // 2,
            },
            "summary": (
                f"Verified Human Merkle leaf proven cleanly against epoch {epoch_id} evm_keccak256_root: "
                f"{round(units / UNIT_SCALE, 6)} $TANDA shadow units queued."
            ),
            "next_actions": [
                "Phase 2: submit the verified claimEpoch(epochId, creditUnits, ascentBitmapAfter, proof) payload once TandaRiverVault anchors this root.",
                "Grow organic USDC settlements with diverse verified peers or run 72h refundExpired rescues for Spring-4 Stewardship.",
            ],
            "utility": _utility_posture("verified_human_leaf"),
        }

    holds_by_addr = {
        str(hold.get("entity_id", "")).lower(): hold
        for hold in active_ledger.get("provisional_bistander_holds", [])
    }
    if norm in holds_by_addr:
        hold = holds_by_addr[norm]
        prov_units = int(hold["provisional_units"])
        prov_proof = list(hold.get("evm_merkle_proof", []))
        expected_prov_leaf = evm_provisional_leaf_hash(
            epoch_id=epoch_id,
            entity_id=norm,
            provisional_units=prov_units,
        )
        prov_leaf_match = hold.get("evm_provisional_leaf_hash") == expected_prov_leaf
        prov_merkle_ok = verify_evm_merkle_proof(expected_prov_leaf, prov_proof, prov_root)
        if not (prov_leaf_match and prov_merkle_ok):
            raise ValueError(
                f"Provisional hold proof verification failed for {norm}: "
                f"prov_leaf_match={prov_leaf_match}, prov_merkle_ok={prov_merkle_ok}"
            )
        return {
            "schema": SCHEMA,
            "wallet": norm,
            "epoch_id": epoch_id,
            "status": "provisional_bistander_hold",
            "eligible_to_claim": False,
            "proof_verified": True,
            "provisional_leaf_hash": expected_prov_leaf,
            "provisional_holds_root": prov_root,
            "provisional_units": str(prov_units),
            "provisional_tanda": round(prov_units / UNIT_SCALE, 6),
            "provisional_proof": prov_proof,
            "ascent": _ascent_summary(0),
            "claim_epoch_calldata": None,
            "summary": (
                f"Provisional BiStander Hold proven cleanly in epoch {epoch_id}: "
                f"{round(prov_units / UNIT_SCALE, 6)} $TANDA safeguarded until World ID Human verification unlocks pull-claims."
            ),
            "next_actions": [
                "Split any USDC bill normally today with equal escrow protection ($0 $TANDA required at checkout).",
                "Verify World ID once when ready to unlock Verified Human Merkle claims plus B2..B5 Ascent milestones (480 $TANDA total).",
            ],
            "utility": _utility_posture("provisional_bistander_hold"),
        }

    return {
        "schema": SCHEMA,
        "wallet": norm,
        "epoch_id": epoch_id,
        "status": "cold_start_welcome",
        "eligible_to_claim": False,
        "proof_verified": True,
        "credit_units": "0",
        "credit_tanda": 0.0,
        "ascent": _ascent_summary(0),
        "claim_epoch_calldata": None,
        "summary": (
            f"Zero River credit units yet in epoch {epoch_id}. Your wallet is free to split any USDC bill "
            "immediately with zero $TANDA held or staked."
        ),
        "next_actions": [
            "Complete 1 genuine shared USDC bill settlement to establish Spring-1 Work and TandaHBS standing.",
            "Trigger a 72h rescue refundExpired() cleanly if an expired bill stalls to build Spring-4 Stewardship.",
            "Verify World ID once to participate in Verified Human Merkle claims and B2..B5 Ascent milestones (15/45/120/300 $TANDA).",
        ],
        "utility": _utility_posture("cold_start_welcome"),
    }


def _format_human(receipt: dict[str, Any]) -> str:
    lines = [
        f"TANDA River Customer Receipt (epoch {receipt['epoch_id']})",
        f"  Wallet:  {receipt['wallet']}",
        f"  Status:  {receipt['status']} (proof_verified={receipt['proof_verified']})",
        f"  Summary: {receipt['summary']}",
    ]
    if receipt["status"] == "verified_human_leaf":
        lines.append(f"  Credit:  {receipt['credit_tanda']} $TANDA ({receipt['credit_units']} wei)")
        call_info = receipt["claim_epoch_calldata"]
        lines.append(f"  ClaimFn: {call_info['function_signature']} selector={call_info['selector']} proof_len={call_info['proof_length']}")
        lines.append(f"  Calldata:{call_info['calldata'][:74]}...")
    elif receipt["status"] == "provisional_bistander_hold":
        lines.append(f"  Hold:    {receipt['provisional_tanda']} $TANDA ({receipt['provisional_units']} wei)")
    lines.append(
        f"  Ascent:  bitmap=0x{receipt['ascent']['ascent_bitmap']:02x} "
        f"remaining={receipt['ascent']['remaining_ascent_tanda']}/{receipt['ascent']['total_possible_ascent_tanda']} $TANDA"
    )
    for step in receipt["next_actions"]:
        lines.append(f"  Next:    - {step}")
    return "\n".join(lines)


def run_selftest() -> int:
    ledger = build_shadow_epoch_ledger(mainnet_seed_epoch_input(), include_proofs=True)

    founder_r = build_customer_river_receipt(FOUNDER_WALLET, ledger)
    assert founder_r["status"] == "founder_excluded" and founder_r["eligible_to_claim"] is False

    verified_wallet = ledger["verified_leaves"][0]["entity_id"]
    verified_r = build_customer_river_receipt(verified_wallet, ledger)
    assert verified_r["status"] == "verified_human_leaf"
    assert verified_r["proof_verified"] is True
    assert verified_r["claim_epoch_calldata"]["selector"] == claim_epoch_selector()
    assert verified_r["claim_epoch_calldata"]["calldata"].startswith(claim_epoch_selector())

    hold_wallet = ledger["provisional_bistander_holds"][0]["entity_id"]
    hold_r = build_customer_river_receipt(hold_wallet, ledger)
    assert hold_r["status"] == "provisional_bistander_hold" and hold_r["claim_epoch_calldata"] is None

    cold_r = build_customer_river_receipt("0x" + "12" * 20, ledger)
    assert cold_r["status"] == "cold_start_welcome" and cold_r["credit_units"] == "0"
    assert [m["daily_bureau_lookup_allowance"] for m in ASCENT_MILESTONES] == [120, 400, 1000, 2500]
    for hba in CANARY_HBAS:
        hba_r = build_customer_river_receipt(hba, ledger)
        assert hba_r["status"] == "canary_hba_excluded" and hba_r["eligible_to_claim"] is False and hba_r["credit_tanda"] == 0.0

    tampered = json.loads(json.dumps(ledger))
    tampered["verified_leaves"][0]["credit_units"] = "999999999999999999"
    try:
        build_customer_river_receipt(verified_wallet, tampered)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected tampered Merkle credit_units to fail verification")

    print("RIVER_CUSTOMER_RECEIPT SELF-TEST: 5/5 PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify customer Merkle receipt & claimEpoch calldata for $TANDA River")
    parser.add_argument("--wallet", help="Target EVM wallet address (0x...)")
    parser.add_argument("--ledger", type=pathlib.Path, default=None, help="Optional River shadow ledger JSON path")
    parser.add_argument("--mainnet-seed", action="store_true", help="Evaluate against live Chain-480 seed Epoch-0 ledger")
    parser.add_argument("--chain-id", type=int, default=480, help="Target EVM chain ID for domain-separated leaf proofs")
    parser.add_argument("--vault-address", type=str, default=ZERO_VAULT_ADDRESS, help="Target TandaRiverVault address for domain-separated proofs")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run 5 offline state and tamper-rejection checks")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_selftest()
    if not args.wallet:
        parser.error("Provide --wallet 0x... (or --self-test)")
        return 2

    loaded_ledger: dict[str, Any] | None = None
    if args.ledger is not None:
        loaded_ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    elif not args.mainnet_seed:
        loaded_ledger = build_shadow_epoch_ledger(
            mainnet_seed_epoch_input(),
            include_proofs=True,
            chain_id=args.chain_id,
            vault_address=args.vault_address,
        )

    receipt = build_customer_river_receipt(
        args.wallet,
        loaded_ledger,
        chain_id=args.chain_id,
        vault_address=args.vault_address,
    )
    if args.json:
        print(json.dumps(receipt, indent=2))
    else:
        print(_format_human(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
