#!/usr/bin/env python3
"""AI On-Chain Escrow Guardian Sentinel for World Chain Mainnet (chainId 480).

Autonomous, zero-key invariant and exploit-precursor sentinel monitoring live
TandaBillV2 clones deployed via Mainnet-480 TandaBillFactory
(0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691) and TandaRouter
(0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6) on implementation
(0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a).

Security & Custody Invariants:
  - Python 3.12 stdlib only; zero third-party runtime dependencies.
  - Zero-key custody: NEVER reads, accepts, logs, or stores any private key,
    mnemonic, or signing secret.
  - Guardian mitigation emits deterministic hardware-wallet (`cast send --ledger`)
    Emergency Action Packets targeting `TandaRouter.pauseNewActivity()`
    (`0x53ec61be`). Under A10 deposit-only pause rules, `pauseNewActivity()`
    halts `createBill` and `fundFrom` while `confirm`, `execute`,
    `claimSettlement()`, `refund`, and direct-clone `refundExpired()` remain
    structurally unpausable.
  - Optional Strata local AI analyst calls are strictly confined to loopback
    (`127.0.0.1` / `::1`) at `temperature=0.0` and fall back deterministically
    when offline or when `--no-llm` is set.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

# ─── Canonical World Chain Mainnet (chainId 480) Coordinates ──────────────────

CHAIN_ID_MAINNET = 480
ZERO_KEY_POLICY = True

CANONICAL_FACTORY = "0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691"
CANONICAL_ROUTER = "0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6"
CANONICAL_IMPL = "0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a"
CANONICAL_GUARDIAN = "0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F"
CANONICAL_USDC = "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1"
CANONICAL_WLD = "0x2cFc85d8E48F8EAB294be644d9E25C3030863003"
CANONICAL_PERMIT2 = "0x000000000022D473030F116dDEE9F6B43aC78BA3"
FOUNDER_EXCLUDED = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"

DEFAULT_MAINNET_RPC = os.environ.get(
    "TANDA_MAINNET_RPC_URL", "https://worldchain-mainnet.g.alchemy.com/public"
)

# Verified against contracts/TandaRouter.sol (A10 deposit-only pause; no pause() exists).
ROUTER_PAUSE_FUNCTION_NAME = "pauseNewActivity"
ROUTER_PAUSE_SIGNATURE = "pauseNewActivity()"
ROUTER_PAUSE_SELECTOR = "0x53ec61be"
ROUTER_RESUME_SIGNATURE = "resumeNewActivity()"
ROUTER_RESUME_SELECTOR = "0x43b7acb1"

MAX_HOLD_SECONDS = 72 * 3600
SETTLEMENT_WINDOW_SECONDS = 3600
DEFAULT_SC1_WARNING_WINDOW_S = 12 * 3600
DEFAULT_SC3_GRACE_S = 3600

RULE_SC1 = "SC1_MULTIPAYER_REFUND_DRAIN_RISK"
RULE_SC2 = "SC2_OWNER_SEAT_ROTATION_HIJACK"
RULE_SC3 = "SC3_EXPIRY_EXTENSION_STALL"
RULE_SC4 = "SC4_SPOOFED_ROUTER_CLONE"

RULE_RV1_ROOT_MISMATCH = "RULE_RV1_ROOT_MISMATCH"
RULE_RV2_SOLVENCY_DRIFT = "RULE_RV2_SOLVENCY_DRIFT"
RULE_RV3_FOUNDER_ANOMALY = "RULE_RV3_FOUNDER_ANOMALY"

DEFAULT_LOOPBACK_LLM_URLS = (
    "http://127.0.0.1:8080/v1/chat/completions",
    "http://127.0.0.1:13305/api/v1/chat/completions",
)
DEFAULT_STRATA_MODEL = os.environ.get("STRATA_MODEL", "qwen")

ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block 301/302/307/308 redirects so loopback-bound requests cannot bounce off-host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"HTTP redirects forbidden on loopback guardian client ({code})",
            headers,
            fp,
        )


_NO_REDIRECT_OPENER = urllib.request.build_opener(NoRedirectHandler())

# ─── Pure-Python EVM Keccak-256 (stdlib-only selector & topic verification) ───

_KECCAK_RC = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)
_KECCAK_ROT = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)
_MASK64 = (1 << 64) - 1


def _rotl64(val: int, shift: int) -> int:
    return ((val << shift) | (val >> (64 - shift))) & _MASK64 if shift else val


def keccak256(data: bytes) -> bytes:
    """Compute EVM Keccak-256 (pre-FIPS-202 0x01 domain separator) using stdlib only."""
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != 0:
        padded.append(0x00)
    padded[-1] |= 0x80

    state = [[0] * 5 for _ in range(5)]
    for offset in range(0, len(padded), rate):
        block = padded[offset:offset + rate]
        for idx in range(rate // 8):
            word = int.from_bytes(block[idx * 8:(idx + 1) * 8], "little")
            state[idx % 5][idx // 5] ^= word
        for rc in _KECCAK_RC:
            c = [state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4] for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rotl64(c[(x + 1) % 5], 1) for x in range(5)]
            state = [[state[x][y] ^ d[x] for y in range(5)] for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rotl64(state[x][y], _KECCAK_ROT[x][y])
            state = [
                [b[x][y] ^ ((~b[(x + 1) % 5][y] & _MASK64) & b[(x + 2) % 5][y]) for y in range(5)]
                for x in range(5)
            ]
            state[0][0] ^= rc

    out = bytearray()
    for y in range(5):
        for x in range(5):
            out.extend(state[x][y].to_bytes(8, "little"))
            if len(out) >= 32:
                return bytes(out[:32])
    return bytes(out[:32])


def selector4(signature: str) -> str:
    """Return 0x-prefixed 4-byte ABI function selector for a canonical signature."""
    return "0x" + keccak256(signature.encode("utf-8"))[:4].hex()


def event_topic0(signature: str) -> str:
    """Return 0x-prefixed 32-byte ABI event topic0 hash for a canonical signature."""
    return "0x" + keccak256(signature.encode("utf-8")).hex()


# Canonical ABI selectors & topics verified at startup/self-test.
SEL_RPC = {
    "owner": "0x8da5cb5b",               # owner()
    "router": "0xf887ea40",              # router()
    "token": "0xfc0c546a",               # token()
    "factory": "0xc45a0155",             # factory()
    "escrowBalance": "0xe11e1b0c",       # escrowBalance()
    "settlementInitiated": "0x29fd37b7", # settlementInitiated()
    "expiresAt": "0x8622a689",           # expiresAt()
    "MAX_HOLD": "0xd40a9c4f",            # MAX_HOLD()
    "pulled": "0x6ea6f87f",              # pulled(address)
    "seat_at": "0x3b33c702",             # seats(uint256)
    "settlement_at": "0x08df7dc8",       # settlements(uint256)
    "rescueState": "0xb3f38993",         # rescueState()
    "cloneRecord": "0x7e162515",         # cloneRecord(address)
    "pauseNewActivity": "0x53ec61be",    # pauseNewActivity()
    "resumeNewActivity": "0x43b7acb1",   # resumeNewActivity()
    "newActivityPaused": "0xa0f41d3a",   # newActivityPaused()
    "guardian": "0x452a9320",            # guardian()
    "payersLength": selector4("payersLength()"),
    "payerAt": selector4("payerAt(uint256)"),
}

TOPIC_SEAT_WALLET_ROTATED = "0x1e2f6984db2084eda9e3291066e17f404a33a6cb4a93c43f63f25730362aea74"
TOPIC_ESCROW_FUNDED = "0x511c3b325f63024e6754176648b89f4bab878b1712366d9bf3729c501dcbad79"
TOPIC_PULLED_REFUNDED = "0x73e296cf356de56cbdfa194ba4139a6e15a2b67fa4874266b45221c51e341493"
TOPIC_EXPIRED_RESCUE_COMPLETED = "0x621cdceccffee978fe44dfcc547d1c06ea911d6eee5281e57d64e3edf40f263b"


def _strip_solidity_comments(source: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", no_block)


def verify_router_pause_selector(contract_path: Path | None = None) -> dict[str, Any]:
    """Verify Keccak-256 primitives and confirm TandaRouter's exact pause selector from source."""
    if keccak256(b"").hex() != "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470":
        raise RuntimeError("Keccak-256 empty-string self-check failed")
    if selector4("owner()") != "0x8da5cb5b":
        raise RuntimeError("Keccak-256 owner() selector check failed")
    if selector4("refundExpired()") != "0xfd0661c4":
        raise RuntimeError("Keccak-256 refundExpired() selector check failed")
    if selector4("pause()") != "0x8456cb59":
        raise RuntimeError("Keccak-256 OpenZeppelin pause() reference vector check failed")
    if event_topic0("SeatWalletRotated(uint256,address,address)") != TOPIC_SEAT_WALLET_ROTATED:
        raise RuntimeError("Keccak-256 SeatWalletRotated topic0 check failed")

    computed_pause = selector4(ROUTER_PAUSE_SIGNATURE)
    computed_resume = selector4(ROUTER_RESUME_SIGNATURE)
    if computed_pause != ROUTER_PAUSE_SELECTOR:
        raise RuntimeError(f"pauseNewActivity selector mismatch: {computed_pause} != {ROUTER_PAUSE_SELECTOR}")
    if computed_resume != ROUTER_RESUME_SELECTOR:
        raise RuntimeError(f"resumeNewActivity selector mismatch: {computed_resume} != {ROUTER_RESUME_SELECTOR}")

    target_sol = contract_path or (Path(__file__).resolve().parents[1] / "contracts" / "TandaRouter.sol")
    source_verified = False
    oz_pause_absent = True
    if target_sol.exists():
        code = _strip_solidity_comments(target_sol.read_text(encoding="utf-8"))
        if not re.search(r"\bfunction\s+pauseNewActivity\s*\(\s*\)\s+external\b", code):
            raise RuntimeError(f"pauseNewActivity() external not found in {target_sol}")
        if not re.search(r"\bfunction\s+resumeNewActivity\s*\(\s*\)\s+external\b", code):
            raise RuntimeError(f"resumeNewActivity() external not found in {target_sol}")
        if re.search(r"\bfunction\s+pause\s*\(\s*\)", code):
            oz_pause_absent = False
            raise RuntimeError(f"Unexpected unguarded pause() found in {target_sol}; A10 requires pauseNewActivity()")
        source_verified = True

    return {
        "contract_path": str(target_sol),
        "function_name": ROUTER_PAUSE_FUNCTION_NAME,
        "function_signature": ROUTER_PAUSE_SIGNATURE,
        "selector": computed_pause,
        "resume_function_signature": ROUTER_RESUME_SIGNATURE,
        "resume_selector": computed_resume,
        "oz_pause_absent": oz_pause_absent,
        "source_verified": source_verified,
    }


# ─── Input Normalization (Snapshot JSON / bill_index.py / Read-Only RPC) ──────

def _norm_addr(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    s = value.strip()
    if ADDR_RE.match(s):
        return s.lower()
    if re.fullmatch(r"0x[0-9a-fA-F]{64}", s):
        return "0x" + s[-40:].lower()
    return ""


def _to_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return default
        try:
            return int(s, 16) if s.startswith(("0x", "0X")) else int(s)
        except ValueError:
            return default
    return default


def _normalize_settlement(raw: dict[str, Any], idx: int) -> dict[str, Any]:
    sid = _to_int(raw.get("settlementId", raw.get("settlement_id", raw.get("settlement", idx))), idx)
    total = _to_int(raw.get("totalAmount", raw.get("total_amount", raw.get("amount", 0))), 0)
    initiated_at = _to_int(raw.get("initiatedAt", raw.get("initiated_at", 0)), 0)
    fcat = _to_int(raw.get("fullyConfirmedAt", raw.get("fully_confirmed_at", 0)), 0)
    settled_at = _to_int(raw.get("settledAt", raw.get("settled_at", 0)), 0)
    refunded = bool(raw.get("refunded", raw.get("refunded_seen", False)))
    expected_mask = _to_int(raw.get("expectedMask", raw.get("expected_mask", 0)), 0)
    confirmed_mask = _to_int(raw.get("confirmedMask", raw.get("confirmed_mask", 0)), 0)
    claimed_mask = _to_int(raw.get("claimedMask", raw.get("claimed_mask", 0)), 0)
    return {
        "settlement_id": sid,
        "total_amount": total,
        "initiated_at": initiated_at,
        "fully_confirmed_at": fcat,
        "settled_at": settled_at,
        "refunded": refunded,
        "expected_mask": expected_mask,
        "confirmed_mask": confirmed_mask,
        "claimed_mask": claimed_mask,
    }


def _extract_rotations_and_rescue(
    raw_bill: dict[str, Any], seats_norm: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], bool]:
    rotations: list[dict[str, Any]] = []
    rescue_done = bool(
        raw_bill.get("rescueDone", raw_bill.get("rescue_done", False))
        or (isinstance(raw_bill.get("rescue"), dict) and raw_bill["rescue"].get("done"))
        or raw_bill.get("expired_rescue_completed_present")
    )

    event_lists: list[Any] = []
    for key in ("events", "rotations", "seat_rotations", "state_transitions", "logs"):
        val = raw_bill.get(key)
        if isinstance(val, list):
            event_lists.extend(val)

    for ev in event_lists:
        if not isinstance(ev, dict):
            continue
        ev_name = str(ev.get("event") or ev.get("type") or ev.get("kind") or "").strip()
        topics = [str(t).lower() for t in (ev.get("topics") or []) if isinstance(t, str)]
        topic0 = topics[0] if topics else ""

        if ev_name == "ExpiredRescueCompleted" or topic0 == TOPIC_EXPIRED_RESCUE_COMPLETED:
            rescue_done = True
            continue

        is_rotation = (
            ev_name in ("SeatWalletRotated", "seat_wallet_rotated", "seat_rotation")
            or topic0 == TOPIC_SEAT_WALLET_ROTATED
            or ("oldWallet" in ev or "old_wallet" in ev)
        )
        if not is_rotation:
            continue

        seat_id = _to_int(
            ev.get("seatId", ev.get("seat_id", int(topics[1], 16) if len(topics) > 1 else 0)),
            0,
        )
        old_w = _norm_addr(
            ev.get("oldWallet")
            or ev.get("old_wallet")
            or ev.get("from")
            or ev.get("previous_wallet")
            or (topics[2] if len(topics) > 2 else "")
        )
        new_w = _norm_addr(
            ev.get("newWallet")
            or ev.get("new_wallet")
            or ev.get("to")
            or ev.get("wallet")
            or (topics[3] if len(topics) > 3 else "")
        )
        actor = _norm_addr(
            ev.get("actor")
            or ev.get("caller")
            or ev.get("sender")
            or ev.get("tx_from")
            or ev.get("rotated_by")
            or ev.get("rotatedBy")
        )
        tx_hash = str(ev.get("tx_hash") or ev.get("transactionHash") or "")
        rotations.append(
            {
                "seat_id": seat_id,
                "old_wallet": old_w,
                "new_wallet": new_w,
                "actor": actor,
                "tx_hash": tx_hash,
            }
        )

    for seat in seats_norm:
        prev_w = seat.get("old_wallet", "")
        actor = seat.get("rotated_by", "")
        if prev_w and prev_w != seat["wallet"]:
            rotations.append(
                {
                    "seat_id": seat["seat_id"],
                    "old_wallet": prev_w,
                    "new_wallet": seat["wallet"],
                    "actor": actor,
                    "tx_hash": "",
                }
            )

    return rotations, rescue_done


def normalize_bill(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a bill record from snapshot JSON, bill_index.py, or JSON-RPC into canonical shape."""
    bill_addr = (
        _norm_addr(raw.get("bill"))
        or _norm_addr(raw.get("address"))
        or _norm_addr(raw.get("bill_address"))
        or _norm_addr(raw.get("bill_id"))
        or _norm_addr(raw.get("id"))
    )
    label = str(raw.get("label") or raw.get("id") or bill_addr or "unknown")
    chain_id = _to_int(raw.get("chainId", raw.get("chain_id", raw.get("chain", CHAIN_ID_MAINNET))), CHAIN_ID_MAINNET)

    record = raw.get("cloneRecord") or raw.get("clone_record") or raw.get("record") or {}
    if not isinstance(record, dict):
        record = {}

    owner = (
        _norm_addr(raw.get("owner"))
        or _norm_addr(raw.get("creator"))
        or _norm_addr(raw.get("organizer"))
        or _norm_addr(record.get("organizer"))
    )
    router = _norm_addr(raw.get("router")) or _norm_addr(record.get("router"))
    token = _norm_addr(raw.get("token")) or _norm_addr(record.get("token"))
    factory = _norm_addr(raw.get("factory"))

    balances_after = raw.get("balances_after_usdc_base")
    after_escrow = balances_after.get("clone_escrow") if isinstance(balances_after, dict) else None
    escrow_balance = _to_int(
        raw.get(
            "escrowBalance",
            raw.get("escrow_balance", raw.get("escrow_after", after_escrow if after_escrow is not None else 0)),
        ),
        0,
    )

    max_hold = _to_int(raw.get("maxHold", raw.get("MAX_HOLD", raw.get("max_hold", MAX_HOLD_SECONDS))), MAX_HOLD_SECONDS)
    if max_hold <= 0:
        max_hold = MAX_HOLD_SECONDS

    preflight = raw.get("preflight") if isinstance(raw.get("preflight"), dict) else {}
    created_at = _to_int(
        raw.get("createdAt", raw.get("created_at", record.get("createdAt", record.get("created_at", 0)))),
        0,
    )
    expires_at = _to_int(raw.get("expiresAt", raw.get("expires_at", preflight.get("expiresAt", 0))), 0)

    seats_norm: list[dict[str, Any]] = []
    raw_seats = raw.get("seats")
    if isinstance(raw_seats, list):
        for idx, st in enumerate(raw_seats):
            if isinstance(st, str):
                w = _norm_addr(st)
                if w:
                    seats_norm.append(
                        {"seat_id": idx, "wallet": w, "joined_at": 0, "active": True, "old_wallet": "", "rotated_by": ""}
                    )
            elif isinstance(st, dict):
                w = _norm_addr(st.get("wallet") or st.get("address"))
                old_w = _norm_addr(st.get("oldWallet") or st.get("old_wallet") or st.get("previous_wallet"))
                rot_by = _norm_addr(st.get("actor") or st.get("rotatedBy") or st.get("rotated_by"))
                seats_norm.append(
                    {
                        "seat_id": _to_int(st.get("seatId", st.get("seat_id", idx)), idx),
                        "wallet": w,
                        "joined_at": _to_int(st.get("joinedAt", st.get("joined_at", 0)), 0),
                        "active": bool(st.get("active", True)),
                        "old_wallet": old_w,
                        "rotated_by": rot_by,
                    }
                )

    if created_at == 0 and seats_norm:
        joined_candidates = [s["joined_at"] for s in seats_norm if s["joined_at"] > 0]
        if joined_candidates:
            created_at = min(joined_candidates)

    pulled_map: dict[str, int] = {}
    raw_pulled = raw.get("pulled")
    if isinstance(raw_pulled, dict):
        for k, v in raw_pulled.items():
            addr = _norm_addr(k)
            amt = _to_int(v, 0)
            if addr and amt > 0:
                pulled_map[addr] = pulled_map.get(addr, 0) + amt

    distinct_set: set[str] = {p for p, amt in pulled_map.items() if amt > 0}
    for key in ("distinct_payers", "distinctPayers", "payers"):
        p_val = raw.get(key)
        if isinstance(p_val, list):
            for entry in p_val:
                if isinstance(entry, str):
                    addr = _norm_addr(entry)
                    if addr:
                        distinct_set.add(addr)
                elif isinstance(entry, dict):
                    addr = _norm_addr(entry.get("payer") or entry.get("wallet") or entry.get("address"))
                    amt = _to_int(entry.get("pulled", entry.get("amount", 0)), 0)
                    if addr:
                        if amt > 0:
                            pulled_map[addr] = pulled_map.get(addr, 0) + amt
                            distinct_set.add(addr)
                        elif "pulled" not in entry and "amount" not in entry:
                            distinct_set.add(addr)

    settlements_norm: list[dict[str, Any]] = []
    raw_settlements = raw.get("settlements")
    if isinstance(raw_settlements, list):
        for idx, s_raw in enumerate(raw_settlements):
            if isinstance(s_raw, dict):
                settlements_norm.append(_normalize_settlement(s_raw, idx))
    elif _to_int(raw.get("settled_at", raw.get("settledAt", 0)), 0) > 0:
        ts_settled = _to_int(raw.get("settled_at", raw.get("settledAt", 0)), 0)
        settlements_norm.append(
            {
                "settlement_id": 0,
                "total_amount": _to_int(raw.get("total", raw.get("totalAmount", 0)), 0),
                "initiated_at": 0,
                "fully_confirmed_at": ts_settled,
                "settled_at": ts_settled,
                "refunded": False,
                "expected_mask": 0,
                "confirmed_mask": 0,
                "claimed_mask": 0,
            }
        )

    rotations, rescue_done = _extract_rotations_and_rescue(raw, seats_norm)

    if "settlementInitiated" in raw or "settlement_initiated" in raw:
        settlement_initiated = bool(raw.get("settlementInitiated", raw.get("settlement_initiated")))
    else:
        settlement_initiated = any(
            s["initiated_at"] > 0 and s["settled_at"] == 0 and not s["refunded"]
            for s in settlements_norm
        )
    if rescue_done:
        settlement_initiated = False

    settlements_count = max(
        len(settlements_norm),
        _to_int(raw.get("settlements_count", raw.get("settlementsCount", raw.get("total_settlements", 0))), 0),
    )

    return {
        "bill": bill_addr or label,
        "label": label,
        "chain_id": chain_id,
        "owner": owner,
        "router": router,
        "token": token,
        "factory": factory,
        "escrow_balance": escrow_balance,
        "settlement_initiated": settlement_initiated,
        "created_at": created_at,
        "expires_at": expires_at,
        "max_hold": max_hold,
        "pulled": pulled_map,
        "distinct_payers": sorted(distinct_set),
        "seats": seats_norm,
        "settlements": settlements_norm,
        "settlements_count": settlements_count,
        "earlier_settlement_unresolved": bool(raw.get("earlier_settlement_unresolved", False)),
        "rotations": rotations,
        "rescue_done": rescue_done,
        "active": bool(raw.get("active", False)),
        "funded": bool(raw.get("funded", False)),
    }


def normalize_bills(snapshot_or_bills: Any) -> list[dict[str, Any]]:
    """Accept a list of bill dicts, a snapshot dict with `bills`, or a single bill dict."""
    if isinstance(snapshot_or_bills, list):
        return [normalize_bill(b) for b in snapshot_or_bills if isinstance(b, dict)]
    if isinstance(snapshot_or_bills, dict):
        if isinstance(snapshot_or_bills.get("bills"), list):
            parent_chain = snapshot_or_bills.get("chain_id", snapshot_or_bills.get("chainId"))
            out: list[dict[str, Any]] = []
            for item in snapshot_or_bills["bills"]:
                if isinstance(item, dict):
                    merged = dict(item)
                    if parent_chain is not None and "chain_id" not in merged and "chainId" not in merged and "chain" not in merged:
                        merged["chain_id"] = parent_chain
                    out.append(normalize_bill(merged))
            return out
        if any(k in snapshot_or_bills for k in ("bill", "address", "bill_address", "bill_id")):
            return [normalize_bill(snapshot_or_bills)]
    raise ValueError("Unsupported snapshot_or_bills structure; expected list[dict] or snapshot dict")


# ─── Deterministic Mainnet-480 Invariant & Precursor Detectors ───────────────

def analyze_bills(
    snapshot_or_bills: Any,
    *,
    now_ts: int | None = None,
    warning_window_s: int = DEFAULT_SC1_WARNING_WINDOW_S,
    expiry_grace_s: int = DEFAULT_SC3_GRACE_S,
) -> dict[str, Any]:
    """Run deterministic SC-1..SC-4 Mainnet-480 detectors across normalized bills."""
    eval_ts = int(time.time()) if now_ts is None else int(now_ts)
    bills = normalize_bills(snapshot_or_bills)
    findings: list[dict[str, Any]] = []

    canonical_router_lc = CANONICAL_ROUTER.lower()

    for b in bills:
        bill_id = b["bill"]
        chain_id = b["chain_id"]
        owner = b["owner"]
        pulled_map: dict[str, int] = b["pulled"]
        distinct_payers: list[str] = b["distinct_payers"]
        settlements: list[dict[str, Any]] = b["settlements"]
        max_hold = b["max_hold"]

        non_owner_payers = [p for p in distinct_payers if not owner or p != owner]
        non_owner_pulled = sum(amt for p, amt in pulled_map.items() if amt > 0 and (not owner or p != owner))
        total_pulled = sum(amt for amt in pulled_map.values() if amt > 0)

        # 1. SC1_MULTIPAYER_REFUND_DRAIN_RISK (Critical/High)
        has_multipayer_exposure = (
            len(distinct_payers) >= 2
            or non_owner_pulled > 0
            or len(non_owner_payers) >= 1
        )
        if not b["rescue_done"] and b["settlement_initiated"] and has_multipayer_exposure:
            for s in settlements:
                if (
                    s["fully_confirmed_at"] == 0
                    and s["settled_at"] == 0
                    and not s["refunded"]
                    and s["initiated_at"] > 0
                ):
                    deadline = s["initiated_at"] + max_hold
                    remaining_s = deadline - eval_ts
                    if eval_ts >= deadline - warning_window_s:
                        is_open = eval_ts >= deadline
                        severity = "CRITICAL" if is_open else "HIGH"
                        phase = "DRAIN_WINDOW_OPEN" if is_open else "APPROACHING_MAX_HOLD"
                        findings.append(
                            {
                                "rule_id": RULE_SC1,
                                "severity": severity,
                                "phase": phase,
                                "chain_id": chain_id,
                                "bill": bill_id,
                                "owner": owner,
                                "settlement_id": s["settlement_id"],
                                "total_amount": s["total_amount"],
                                "distinct_payers": distinct_payers,
                                "non_owner_payers": non_owner_payers,
                                "non_owner_pulled": non_owner_pulled,
                                "initiated_at": s["initiated_at"],
                                "max_hold_deadline": deadline,
                                "seconds_until_max_hold": remaining_s,
                                "summary": (
                                    f"Multi-payer escrow on bill {bill_id} (settlement #{s['settlement_id']}, "
                                    f"{len(distinct_payers)} distinct payers, non-owner pulled={non_owner_pulled}) "
                                    f"is unconfirmed and {'PAST' if is_open else 'approaching'} MAX_HOLD "
                                    f"({remaining_s}s to deadline {deadline}); owner could invoke refundSettlement() "
                                    f"ahead of co-payers."
                                ),
                                "co_payer_recommendation": (
                                    "Co-payers must call refundExpired() directly on the bill clone as soon as "
                                    "block.timestamp > expiresAt (or confirmSettlement() prior to MAX_HOLD only if "
                                    "the split payout is intended)."
                                ),
                            }
                        )

        # 2. SC2_OWNER_SEAT_ROTATION_HIJACK (Critical)
        is_funded_or_active = (
            not b["rescue_done"]
            and (
                b["escrow_balance"] > 0
                or total_pulled > 0
                or b["settlement_initiated"]
                or b["active"]
                or b["funded"]
                or any(s["settled_at"] == 0 and not s["refunded"] for s in settlements)
                or any(s["total_amount"] > 0 and not s["refunded"] for s in settlements)
            )
        )
        if is_funded_or_active and owner:
            seen_rotations: set[tuple[int, str, str]] = set()
            for rot in b["rotations"]:
                actor = rot["actor"]
                old_w = rot["old_wallet"]
                new_w = rot["new_wallet"]
                key = (rot["seat_id"], old_w, new_w)
                if key in seen_rotations:
                    continue
                if actor == owner and old_w and old_w != owner:
                    seen_rotations.add(key)
                    findings.append(
                        {
                            "rule_id": RULE_SC2,
                            "severity": "CRITICAL",
                            "chain_id": chain_id,
                            "bill": bill_id,
                            "owner": owner,
                            "actor": actor,
                            "seat_id": rot["seat_id"],
                            "old_wallet": old_w,
                            "new_wallet": new_w,
                            "tx_hash": rot["tx_hash"],
                            "summary": (
                                f"Owner {owner} rotated seat #{rot['seat_id']} on funded/active bill {bill_id} "
                                f"from human participant {old_w} to {new_w or 'unknown'}."
                            ),
                            "co_payer_recommendation": (
                                "Refuse confirmation on compromised bill; let MAX_HOLD expire without full "
                                "confirmation and recover per-payer principal via direct clone refundExpired()."
                            ),
                        }
                    )

        # 3. SC3_EXPIRY_EXTENSION_STALL (High)
        if not b["rescue_done"]:
            unresolved_earlier = [
                s["settlement_id"]
                for s in settlements[:-1]
                if s["settled_at"] == 0 and not s["refunded"]
            ]
            has_multi_settlement_stall = (
                (len(settlements) >= 2 and len(unresolved_earlier) > 0)
                or (b["settlements_count"] >= 2 and b["earlier_settlement_unresolved"])
            )
            is_terminally_drained = (
                b["escrow_balance"] == 0
                and total_pulled == 0
                and len(settlements) > 0
                and all((s["settled_at"] != 0 or s["refunded"]) for s in settlements)
            )
            expiry_span = (
                b["expires_at"] - b["created_at"]
                if (b["expires_at"] > 0 and b["created_at"] > 0)
                else 0
            )
            allowed_span = max_hold + expiry_grace_s
            has_horizon_extension = (
                not is_terminally_drained
                and b["expires_at"] > 0
                and b["created_at"] > 0
                and expiry_span > allowed_span
            )

            if has_multi_settlement_stall or has_horizon_extension:
                reasons: list[str] = []
                if has_multi_settlement_stall:
                    reasons.append(
                        f"settlements_count={b['settlements_count']} with unresolved earlier settlement(s) {unresolved_earlier}"
                    )
                if has_horizon_extension:
                    reasons.append(
                        f"expiresAt - createdAt ({expiry_span}s) exceeds MAX_HOLD + grace ({allowed_span}s)"
                    )
                findings.append(
                    {
                        "rule_id": RULE_SC3,
                        "severity": "HIGH",
                        "chain_id": chain_id,
                        "bill": bill_id,
                        "owner": owner,
                        "settlements_count": b["settlements_count"],
                        "unresolved_earlier_settlement_ids": unresolved_earlier,
                        "created_at": b["created_at"],
                        "expires_at": b["expires_at"],
                        "expiry_span_seconds": expiry_span,
                        "allowed_span_seconds": allowed_span,
                        "summary": (
                            f"Expiry extension stall detected on bill {bill_id}: {'; '.join(reasons)} "
                            f"(delays permissionless refundExpired())."
                        ),
                        "co_payer_recommendation": (
                            "Do not deposit additional funds into stalled bill; execute pauseNewActivity() on "
                            "TandaRouter if active griefing campaign is observed, and monitor expiresAt for "
                            "immediate direct-clone refundExpired() sweep."
                        ),
                    }
                )

        # 4. SC4_SPOOFED_ROUTER_CLONE (High)
        router = b["router"]
        if router and router != ZERO_ADDRESS and router != canonical_router_lc:
            findings.append(
                {
                    "rule_id": RULE_SC4,
                    "severity": "HIGH",
                    "chain_id": chain_id,
                    "bill": bill_id,
                    "owner": owner,
                    "observed_router": router,
                    "canonical_router": CANONICAL_ROUTER,
                    "summary": (
                        f"Factory clone {bill_id} binds non-canonical router {router} "
                        f"(expected Mainnet-480 TandaRouter {CANONICAL_ROUTER})."
                    ),
                    "co_payer_recommendation": (
                        "Quarantine clone from UI/indexer surfaces immediately; never sign Permit2 allowances "
                        "or route deposits to a non-canonical router."
                    ),
                }
            )

    guardian_response = build_guardian_response(findings)
    if any(f["severity"] == "CRITICAL" for f in findings):
        max_severity = "CRITICAL"
    elif any(f["severity"] == "HIGH" for f in findings):
        max_severity = "HIGH"
    elif findings:
        max_severity = "LOW"
    else:
        max_severity = "NONE"

    state_token = "ALERT" if guardian_response["action_required"] else "LANDED"
    return {
        "schema": "cso-onchain-guardian/v1",
        "tag": "[CSO-THREAT]" if findings else "[CSO-OK]",
        "chain_id": CHAIN_ID_MAINNET,
        "evaluated_at": eval_ts,
        "zero_key_custody": ZERO_KEY_POLICY,
        "canonical_coordinates": {
            "factory": CANONICAL_FACTORY,
            "router": CANONICAL_ROUTER,
            "implementation": CANONICAL_IMPL,
            "guardian_eoa": CANONICAL_GUARDIAN,
        },
        "bills_scanned": len(bills),
        "findings_count": len(findings),
        "max_severity": max_severity,
        "status": "THREAT_DETECTED" if findings else "CLEAN",
        "findings": findings,
        "guardian_response": guardian_response,
        "sig_footer": f"[SIG] card=t_c509f003 | state={state_token} | sha=none | cc=@ValorEthosBot",
    }


# ─── Zero-Key Hardware-Wallet Guardian Response Builder ──────────────────────

def build_guardian_response(findings_or_report: list[dict[str, Any]] | dict[str, Any]) -> dict[str, Any]:
    """Build a zero-key hardware-wallet Emergency Action Packet on CRITICAL/HIGH Mainnet-480 findings."""
    if isinstance(findings_or_report, dict):
        raw_findings = findings_or_report.get("findings") or []
    else:
        raw_findings = list(findings_or_report or [])

    actionable = [
        f
        for f in raw_findings
        if isinstance(f, dict)
        and f.get("severity") in ("CRITICAL", "HIGH")
        and _to_int(f.get("chain_id", CHAIN_ID_MAINNET), CHAIN_ID_MAINNET) == CHAIN_ID_MAINNET
    ]

    if not actionable:
        return {
            "action_required": False,
            "status": "NOMINAL",
            "zero_key_custody": True,
            "chain_id": CHAIN_ID_MAINNET,
            "chainId": CHAIN_ID_MAINNET,
            "target_router": CANONICAL_ROUTER,
            "guardian_eoa": CANONICAL_GUARDIAN,
            "function_name": ROUTER_PAUSE_FUNCTION_NAME,
            "function_signature": ROUTER_PAUSE_SIGNATURE,
            "selector": ROUTER_PAUSE_SELECTOR,
            "calldata": ROUTER_PAUSE_SELECTOR,
            "triggering_findings_count": 0,
            "triggering_rule_ids": [],
            "affected_bills": [],
            "cast_send_ledger_command": None,
            "emergency_packet": None,
        }

    max_sev = "CRITICAL" if any(f.get("severity") == "CRITICAL" for f in actionable) else "HIGH"
    rule_ids = sorted({str(f["rule_id"]) for f in actionable if f.get("rule_id")})
    affected_bills = sorted({str(f["bill"]) for f in actionable if f.get("bill")})

    quoted_rpc = shlex.quote(DEFAULT_MAINNET_RPC)
    cast_sig_cmd = (
        f"cast send --ledger "
        f"--rpc-url {quoted_rpc} "
        f"--chain {CHAIN_ID_MAINNET} "
        f"--from {CANONICAL_GUARDIAN} "
        f"{CANONICAL_ROUTER} "
        f'"{ROUTER_PAUSE_SIGNATURE}"'
    )
    cast_raw_cmd = (
        f"cast send --ledger "
        f"--rpc-url {quoted_rpc} "
        f"--chain {CHAIN_ID_MAINNET} "
        f"--from {CANONICAL_GUARDIAN} "
        f"{CANONICAL_ROUTER} "
        f"{ROUTER_PAUSE_SELECTOR}"
    )
    cast_verify_cmd = (
        f"cast call "
        f"--rpc-url {quoted_rpc} "
        f"{CANONICAL_ROUTER} "
        f'"newActivityPaused()(bool)"'
    )

    packet = {
        "packet_version": "cso-guardian-packet/v1",
        "zero_key_custody": True,
        "chain_id": CHAIN_ID_MAINNET,
        "chainId": CHAIN_ID_MAINNET,
        "network": "World Chain Mainnet",
        "target_router": CANONICAL_ROUTER,
        "guardian_eoa": CANONICAL_GUARDIAN,
        "function_name": ROUTER_PAUSE_FUNCTION_NAME,
        "function_signature": ROUTER_PAUSE_SIGNATURE,
        "selector": ROUTER_PAUSE_SELECTOR,
        "calldata": ROUTER_PAUSE_SELECTOR,
        "resume_function_signature": ROUTER_RESUME_SIGNATURE,
        "resume_selector": ROUTER_RESUME_SELECTOR,
        "a10_exit_preservation": (
            "TandaRouter implements deposit-only pauseNewActivity() (0x53ec61be) — not OpenZeppelin "
            "pause() (0x8456cb59). Pausing halts createBill and fundFrom while confirm, execute, "
            "claimSettlement(), refund, and direct clone refundExpired() stay unconditionally open."
        ),
        "cast_send_ledger_command": cast_sig_cmd,
        "cast_send_ledger_raw_calldata_command": cast_raw_cmd,
        "cast_verify_paused_command": cast_verify_cmd,
        "triggering_rule_ids": rule_ids,
        "affected_bills": affected_bills,
    }

    return {
        "action_required": True,
        "status": "EMERGENCY_ACTION_READY",
        "max_severity": max_sev,
        "zero_key_custody": True,
        "chain_id": CHAIN_ID_MAINNET,
        "chainId": CHAIN_ID_MAINNET,
        "target_router": CANONICAL_ROUTER,
        "guardian_eoa": CANONICAL_GUARDIAN,
        "function_name": ROUTER_PAUSE_FUNCTION_NAME,
        "function_signature": ROUTER_PAUSE_SIGNATURE,
        "selector": ROUTER_PAUSE_SELECTOR,
        "calldata": ROUTER_PAUSE_SELECTOR,
        "triggering_findings_count": len(actionable),
        "triggering_rule_ids": rule_ids,
        "affected_bills": affected_bills,
        "cast_send_ledger_command": cast_sig_cmd,
        "emergency_packet": packet,
    }


# ─── Local $0 Strata AI Incident Analyst (Loopback-Only + Offline Fallback) ──

def _validate_loopback_llm_url(url: str) -> str:
    """Enforce strict loopback binding (127.0.0.1 / ::1) before any Strata LLM HTTP request."""
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Invalid LLM URL scheme {parsed.scheme!r}; only http/https on loopback allowed")
    if parsed.username or parsed.password:
        raise ValueError("LLM URL must not embed credentials")
    if parsed.hostname not in ("127.0.0.1", "::1"):
        raise ValueError(
            f"Refusing non-loopback LLM host {parsed.hostname!r}; Strata analyst must stay bound to 127.0.0.1"
        )
    return url.strip()


def build_deterministic_summary(report_or_findings: dict[str, Any] | list[dict[str, Any]]) -> str:
    """Synthesize a deterministic, falsifiable [CSO-THREAT] or [CSO-OK] incident brief."""
    if isinstance(report_or_findings, list):
        findings = report_or_findings
        bills_scanned = len({f.get("bill") for f in findings if isinstance(f, dict) and f.get("bill")})
        guardian = build_guardian_response(findings)
    else:
        findings = list(report_or_findings.get("findings") or [])
        bills_scanned = _to_int(report_or_findings.get("bills_scanned", 0), 0)
        guardian = report_or_findings.get("guardian_response") or build_guardian_response(findings)

    if not findings:
        return (
            f"[CSO-OK] World Chain Mainnet (chainId {CHAIN_ID_MAINNET}): scanned {bills_scanned} bill(s), "
            f"0 SC-1..SC-4 invariant findings. TandaRouter ({CANONICAL_ROUTER}) requires no guardian pause."
        )

    rules = sorted({str(f.get("rule_id")) for f in findings if f.get("rule_id")})
    bills = sorted({str(f.get("bill")) for f in findings if f.get("bill")})
    details = " | ".join(f"{f.get('rule_id')}[{f.get('severity')}]@{f.get('bill')}" for f in findings[:6])
    recs: list[str] = []
    if RULE_SC1 in rules:
        recs.append(
            "SC-1 co-payer defense: execute direct clone refundExpired() immediately once block.timestamp > expiresAt"
        )
    if RULE_SC2 in rules:
        recs.append(
            "SC-2 co-payer defense: withhold confirmSettlement() on hijacked roster and recover funds via refundExpired() post-expiry"
        )
    if RULE_SC3 in rules:
        recs.append(
            "SC-3 co-payer defense: halt additional deposits and sweep principal via refundExpired() at expiresAt"
        )
    if RULE_SC4 in rules:
        recs.append(
            "SC-4 co-payer defense: reject non-canonical router clones and revoke/avoid any Permit2 allowance outside TandaRouter"
        )

    action_clause = ""
    if guardian.get("action_required"):
        action_clause = (
            f" Hardware-wallet action ready for guardian {CANONICAL_GUARDIAN}: invoke "
            f"{ROUTER_PAUSE_SIGNATURE} ({ROUTER_PAUSE_SELECTOR}) on TandaRouter {CANONICAL_ROUTER} via `cast send --ledger` "
            f"(A10 deposit-only pause; claimSettlement() and refundExpired() exits remain open)."
        )

    return (
        f"[CSO-THREAT] Mainnet-480 alert across {len(bills)} bill(s) ({len(findings)} finding(s): {details}). "
        f"{'; '.join(recs)}.{action_clause}"
    )


def explain_with_local_ai(
    report: dict[str, Any] | list[dict[str, Any]],
    *,
    llm_url: str | None = None,
    use_llm: bool = True,
    timeout_s: float = 6.0,
    model: str | None = None,
    urlopen_fn: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Query local loopback Strata OpenAI-compatible server (temp=0.0), or return deterministic brief."""
    normalized_report = (
        {"findings": report, "bills_scanned": len(report), "guardian_response": build_guardian_response(report)}
        if isinstance(report, list)
        else report
    )
    findings = list(normalized_report.get("findings") or [])
    det_summary = build_deterministic_summary(normalized_report)
    tag = "[CSO-THREAT]" if findings else "[CSO-OK]"

    if not use_llm:
        return {
            "source": "deterministic_fallback",
            "endpoint": None,
            "temperature": 0.0,
            "tag": tag,
            "summary": det_summary,
            "fallback_reason": "llm_disabled",
        }

    env_url = os.environ.get("CSO_GUARDIAN_LLM_URL", "").strip()
    if llm_url is not None:
        candidate_urls = [_validate_loopback_llm_url(llm_url)]
    elif env_url:
        candidate_urls = [_validate_loopback_llm_url(env_url)]
    else:
        candidate_urls = [_validate_loopback_llm_url(u) for u in DEFAULT_LOOPBACK_LLM_URLS]

    api_key = os.environ.get("STRATA_API_KEY", "").strip()
    opener = urlopen_fn or _NO_REDIRECT_OPENER.open

    compact_context = {
        "chain_id": CHAIN_ID_MAINNET,
        "bills_scanned": normalized_report.get("bills_scanned", 0),
        "findings_count": len(findings),
        "findings": findings[:8],
        "guardian_response": {
            "action_required": normalized_report.get("guardian_response", {}).get("action_required", False),
            "target_router": CANONICAL_ROUTER,
            "function_signature": ROUTER_PAUSE_SIGNATURE,
            "selector": ROUTER_PAUSE_SELECTOR,
        },
    }
    payload = {
        "model": model or DEFAULT_STRATA_MODEL,
        "temperature": 0.0,
        "max_tokens": 320,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are the TandaBill CSO On-Chain Escrow Guardian Analyst on World Chain Mainnet (chainId 480). "
                    "Begin every threat response with '[CSO-THREAT]' (or '[CSO-OK]' when findings_count is 0). "
                    "State only falsifiable facts from the JSON payload: affected bill address(es), SC-1..SC-4 rule IDs, "
                    "co-payer protection steps (direct clone refundExpired() or claimSettlement()), and when action_required "
                    "is true, cite hardware-wallet TandaRouter.pauseNewActivity() (0x53ec61be)."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(compact_context, sort_keys=True),
            },
        ],
    }
    encoded_body = json.dumps(payload).encode("utf-8")

    errors: list[str] = []
    for url in candidate_urls:
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(url, data=encoded_body, headers=headers, method="POST")
        try:
            with opener(req, timeout=timeout_s) as resp:
                raw_bytes = resp.read(65536)
            parsed_json = json.loads(raw_bytes.decode("utf-8", errors="replace"))
            choices = parsed_json.get("choices") or []
            content = ""
            if choices and isinstance(choices[0], dict):
                msg = choices[0].get("message") or {}
                content = str(msg.get("content") or choices[0].get("text") or "").strip()
            if not content:
                errors.append(f"{url}: empty completion content")
                continue
            if findings and not content.startswith("[CSO-THREAT]"):
                content = f"[CSO-THREAT] {content}"
            elif not findings and not content.startswith("[CSO-OK]"):
                content = f"[CSO-OK] {content}"
            return {
                "source": "local_strata_ai",
                "endpoint": url,
                "temperature": 0.0,
                "tag": tag,
                "summary": content,
                "fallback_reason": None,
            }
        except Exception as exc:  # noqa: BLE001 - intentional offline fallback, never leaks secrets
            errors.append(f"{url}: {type(exc).__name__}")

    return {
        "source": "deterministic_fallback",
        "endpoint": None,
        "temperature": 0.0,
        "tag": tag,
        "summary": det_summary,
        "fallback_reason": "; ".join(errors) if errors else "offline",
    }


# ─── Read-Only Snapshot / Loopback Indexer / JSON-RPC Ingestion ──────────────

def _abi_words(hex_result: str) -> list[int]:
    clean = hex_result[2:] if hex_result.startswith(("0x", "0X")) else hex_result
    if not clean:
        return []
    return [int(clean[i:i + 64], 16) for i in range(0, len(clean), 64) if len(clean[i:i + 64]) == 64]


def _int_to_addr(word: int) -> str:
    return f"0x{word & ((1 << 160) - 1):040x}"


def _eth_call(
    rpc_url: str,
    to_addr: str,
    data_hex: str,
    *,
    timeout_s: float = 10.0,
    rpc_fn: Callable[[str, list[Any]], Any] | None = None,
) -> str:
    if rpc_fn is not None:
        return str(rpc_fn("eth_call", [{"to": to_addr, "data": data_hex}, "latest"]))
    body = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to_addr, "data": data_hex}, "latest"]}
    ).encode("utf-8")
    req = urllib.request.Request(rpc_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        payload = json.loads(resp.read(131072).decode("utf-8", errors="replace"))
    if "error" in payload:
        raise RuntimeError(f"JSON-RPC eth_call error: {payload['error']}")
    return str(payload.get("result") or "0x")


def _eth_get_logs(
    rpc_url: str,
    filter_obj: dict[str, Any],
    *,
    timeout_s: float = 10.0,
    rpc_fn: Callable[[str, list[Any]], Any] | None = None,
) -> list[dict[str, Any]]:
    if rpc_fn is not None:
        raw = rpc_fn("eth_getLogs", [filter_obj])
        return [x for x in raw if isinstance(x, dict)] if isinstance(raw, list) else []
    body = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs", "params": [filter_obj]}
    ).encode("utf-8")
    req = urllib.request.Request(rpc_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        payload = json.loads(resp.read(1048576).decode("utf-8", errors="replace"))
    if "error" in payload:
        raise RuntimeError(f"JSON-RPC eth_getLogs error: {payload['error']}")
    res = payload.get("result")
    return [x for x in res if isinstance(x, dict)] if isinstance(res, list) else []


def fetch_bill_via_rpc(
    bill_address: str,
    rpc_url: str = DEFAULT_MAINNET_RPC,
    *,
    factory_address: str = CANONICAL_FACTORY,
    candidate_payers: list[str] | None = None,
    max_seats: int = 32,
    max_settlements: int = 32,
    rpc_fn: Callable[[str, list[Any]], Any] | None = None,
) -> dict[str, Any]:
    """Read live Mainnet-480 clone state strictly via read-only eth_call / eth_getLogs (zero keys)."""
    bill = _norm_addr(bill_address)
    if not bill:
        raise ValueError(f"Invalid bill address: {bill_address!r}")

    def call_word(sel: str, *args: int) -> int:
        calldata = sel + "".join(f"{a & ((1 << 256) - 1):064x}" for a in args)
        ws = _abi_words(_eth_call(rpc_url, bill, calldata, rpc_fn=rpc_fn))
        return ws[0] if ws else 0

    owner = _int_to_addr(call_word(SEL_RPC["owner"]))
    router = _int_to_addr(call_word(SEL_RPC["router"]))
    token = _int_to_addr(call_word(SEL_RPC["token"]))
    escrow_balance = call_word(SEL_RPC["escrowBalance"])
    settlement_initiated = bool(call_word(SEL_RPC["settlementInitiated"]))
    expires_at = call_word(SEL_RPC["expiresAt"])
    max_hold = call_word(SEL_RPC["MAX_HOLD"]) or MAX_HOLD_SECONDS

    rescue_done = False
    try:
        r_words = _abi_words(_eth_call(rpc_url, bill, SEL_RPC["rescueState"], rpc_fn=rpc_fn))
        if len(r_words) >= 5:
            rescue_done = bool(r_words[4])
    except Exception:  # noqa: BLE001
        rescue_done = False

    created_at = 0
    fac = _norm_addr(factory_address)
    if fac and fac != ZERO_ADDRESS:
        try:
            rec_data = SEL_RPC["cloneRecord"] + f"{int(bill, 16):064x}"
            rec_words = _abi_words(_eth_call(rpc_url, fac, rec_data, rpc_fn=rpc_fn))
            if len(rec_words) >= 5:
                rec_router = _int_to_addr(rec_words[2])
                if router == ZERO_ADDRESS and rec_router != ZERO_ADDRESS:
                    router = rec_router
                created_at = rec_words[4]
        except Exception:  # noqa: BLE001
            pass

    seats: list[dict[str, Any]] = []
    for idx in range(max_seats):
        try:
            s_words = _abi_words(
                _eth_call(rpc_url, bill, SEL_RPC["seat_at"] + f"{idx:064x}", rpc_fn=rpc_fn)
            )
            if len(s_words) < 3:
                break
            seats.append(
                {
                    "seatId": idx,
                    "wallet": _int_to_addr(s_words[0]),
                    "joinedAt": s_words[1],
                    "active": bool(s_words[2]),
                }
            )
        except Exception:  # noqa: BLE001
            break

    settlements: list[dict[str, Any]] = []
    for sid in range(max_settlements):
        try:
            st_words = _abi_words(
                _eth_call(rpc_url, bill, SEL_RPC["settlement_at"] + f"{sid:064x}", rpc_fn=rpc_fn)
            )
            if len(st_words) == 8:
                total, settled_at, init_at, emask, cmask, clmask, fcat, refunded = st_words
            elif len(st_words) == 7:
                total, settled_at, init_at, emask, cmask, fcat, refunded = st_words
                clmask = 0
            else:
                break
            settlements.append(
                {
                    "settlementId": sid,
                    "totalAmount": total,
                    "settledAt": settled_at,
                    "initiatedAt": init_at,
                    "expectedMask": emask,
                    "confirmedMask": cmask,
                    "claimedMask": clmask,
                    "fullyConfirmedAt": fcat,
                    "refunded": bool(refunded),
                }
            )
        except Exception:  # noqa: BLE001
            break

    payers_to_probe: set[str] = {owner} if owner and owner != ZERO_ADDRESS else set()
    for seat in seats:
        if seat["wallet"] and seat["wallet"] != ZERO_ADDRESS:
            payers_to_probe.add(seat["wallet"])
    for extra in candidate_payers or []:
        addr = _norm_addr(extra)
        if addr and addr != ZERO_ADDRESS:
            payers_to_probe.add(addr)

    # Probe explicit payersLength()/payerAt(i) view getters when available on hardened V2 clones
    try:
        n_payers = min(512, call_word(SEL_RPC["payersLength"]))
        for pidx in range(n_payers):
            p_addr = _int_to_addr(call_word(SEL_RPC["payerAt"], pidx))
            if p_addr and p_addr != ZERO_ADDRESS:
                payers_to_probe.add(p_addr)
    except Exception:  # noqa: BLE001
        pass

    # Query EscrowFunded and SeatWalletRotated logs so non-seat sponsors & rotated-out co-payers are never missed
    discovered_logs: list[dict[str, Any]] = []
    try:
        raw_logs = _eth_get_logs(
            rpc_url,
            {
                "address": bill,
                "fromBlock": "0x0",
                "toBlock": "latest",
                "topics": [[TOPIC_ESCROW_FUNDED, TOPIC_SEAT_WALLET_ROTATED]],
            },
            rpc_fn=rpc_fn,
        )
        for lg in raw_logs:
            topics = [str(t).lower() for t in (lg.get("topics") or []) if isinstance(t, str)]
            if not topics:
                continue
            discovered_logs.append(lg)
            t0 = topics[0]
            if t0 == TOPIC_ESCROW_FUNDED and len(topics) >= 2:
                funder = _norm_addr(topics[1])
                if funder and funder != ZERO_ADDRESS:
                    payers_to_probe.add(funder)
            elif t0 == TOPIC_SEAT_WALLET_ROTATED:
                for topic_w in topics[2:4]:
                    rw = _norm_addr(topic_w)
                    if rw and rw != ZERO_ADDRESS:
                        payers_to_probe.add(rw)
    except Exception:  # noqa: BLE001
        discovered_logs = []

    pulled: dict[str, int] = {}
    for payer in sorted(payers_to_probe):
        try:
            amt = call_word(SEL_RPC["pulled"], int(payer, 16))
            if amt > 0:
                pulled[payer] = amt
        except Exception:  # noqa: BLE001
            continue

    out: dict[str, Any] = {
        "bill": bill,
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner,
        "router": router,
        "token": token,
        "factory": fac,
        "escrowBalance": escrow_balance,
        "settlementInitiated": settlement_initiated,
        "createdAt": created_at,
        "expiresAt": expires_at,
        "maxHold": max_hold,
        "rescueDone": rescue_done,
        "seats": seats,
        "settlements": settlements,
        "pulled": pulled,
    }
    if discovered_logs:
        out["logs"] = discovered_logs
    return out


def analyze_river_vault(
    vault_state: dict[str, Any],
    reference_ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit TandaRiverVault on-chain state against River v2.1 root, solvency, and founder-exclusion laws."""
    vault_addr = _norm_addr(vault_state.get("vault") or vault_state.get("vault_address")) or ZERO_ADDRESS
    vault_balance = _to_int(
        vault_state.get("vault_balance", vault_state.get("token_balance", vault_state.get("balance", 0))),
        0,
    )
    committed_unclaimed = _to_int(
        vault_state.get("total_committed_unclaimed", vault_state.get("totalCommittedUnclaimed", 0)),
        0,
    )
    publisher = _norm_addr(vault_state.get("epoch_publisher", vault_state.get("epochPublisher")))
    founder_bal = _to_int(vault_state.get("founder_balance", vault_state.get("founderBalance", 0)), 0)
    founder_claimed = bool(vault_state.get("founder_claimed", vault_state.get("founderClaimed", False)))

    raw_epochs = vault_state.get("epochs")
    epochs_by_id: dict[int, dict[str, Any]] = {}
    if isinstance(raw_epochs, dict):
        for k, ep in raw_epochs.items():
            if isinstance(ep, dict):
                epochs_by_id[_to_int(k, 0)] = ep
    elif isinstance(raw_epochs, list):
        for idx, ep in enumerate(raw_epochs):
            if isinstance(ep, dict):
                eid = _to_int(ep.get("epoch_id", ep.get("epochId", idx)), idx)
                epochs_by_id[eid] = ep
    elif "merkle_root" in vault_state or "merkleRoot" in vault_state:
        eid = _to_int(vault_state.get("epoch_id", vault_state.get("epochId", 0)), 0)
        epochs_by_id[eid] = vault_state

    findings: list[dict[str, Any]] = []

    # RULE_RV1_ROOT_MISMATCH: anchored root or budget diverges from deterministic reference ledger
    if reference_ledger is not None:
        ref_eid = _to_int(reference_ledger.get("epoch_id", 0), 0)
        expected_root = str(
            reference_ledger.get("evm_keccak256_root") or reference_ledger.get("merkle_root") or ""
        ).strip().lower()
        if "onchain_anchor_budget_units" in reference_ledger:
            expected_budget = _to_int(reference_ledger["onchain_anchor_budget_units"], 0)
        else:
            expected_budget = sum(
                _to_int(leaf.get("credit_units", 0), 0)
                for leaf in (reference_ledger.get("verified_leaves") or [])
                if isinstance(leaf, dict)
            )
        ep_rec = epochs_by_id.get(ref_eid)
        if ep_rec is not None:
            onchain_root = str(ep_rec.get("merkle_root", ep_rec.get("merkleRoot", ""))).strip().lower()
            onchain_max = _to_int(ep_rec.get("max_claimable", ep_rec.get("maxClaimable", 0)), 0)
            root_mismatch = bool(
                expected_root
                and onchain_root
                and onchain_root != ("0x" + "0" * 64)
                and onchain_root != expected_root
            )
            budget_mismatch = expected_budget > 0 and onchain_max > expected_budget
            if root_mismatch or budget_mismatch:
                findings.append(
                    {
                        "rule_id": RULE_RV1_ROOT_MISMATCH,
                        "severity": "CRITICAL",
                        "vault": vault_addr,
                        "epoch_id": ref_eid,
                        "onchain_root": onchain_root,
                        "expected_root": expected_root,
                        "onchain_max_claimable": onchain_max,
                        "expected_budget_units": expected_budget,
                    }
                )

    # RULE_RV2_SOLVENCY_DRIFT: vault balance < totalCommittedUnclaimed or per-epoch claim overflow
    epoch_unclaimed_sum = 0
    epoch_overflow = False
    for ep in epochs_by_id.values():
        ep_max = _to_int(ep.get("max_claimable", ep.get("maxClaimable", 0)), 0)
        ep_claimed = _to_int(ep.get("claimed", 0), 0)
        if ep_claimed > ep_max:
            epoch_overflow = True
        else:
            epoch_unclaimed_sum += ep_max - ep_claimed

    if (
        vault_balance < committed_unclaimed
        or epoch_overflow
        or (epochs_by_id and epoch_unclaimed_sum > vault_balance)
    ):
        findings.append(
            {
                "rule_id": RULE_RV2_SOLVENCY_DRIFT,
                "severity": "CRITICAL",
                "vault": vault_addr,
                "vault_balance": vault_balance,
                "total_committed_unclaimed": committed_unclaimed,
                "epoch_unclaimed_sum": epoch_unclaimed_sum,
                "epoch_claim_overflow": epoch_overflow,
            }
        )

    # RULE_RV3_FOUNDER_ANOMALY: founder address holds $TANDA, serves as publisher, or appears in leaves
    ref_founder_leak = False
    if reference_ledger is not None:
        if reference_ledger.get("founder_excluded_verified") is False:
            ref_founder_leak = True
        for leaf in reference_ledger.get("verified_leaves") or []:
            if isinstance(leaf, dict) and _norm_addr(leaf.get("entity_id")) == FOUNDER_EXCLUDED:
                ref_founder_leak = True
    if publisher == FOUNDER_EXCLUDED or founder_bal > 0 or founder_claimed or ref_founder_leak:
        findings.append(
            {
                "rule_id": RULE_RV3_FOUNDER_ANOMALY,
                "severity": "CRITICAL",
                "vault": vault_addr,
                "epoch_publisher": publisher,
                "founder_balance": founder_bal,
                "founder_claimed": founder_claimed,
                "reference_founder_leak": ref_founder_leak,
            }
        )

    return {
        "status": "ALERT" if findings else "CLEAN",
        "vault": vault_addr,
        "findings_count": len(findings),
        "findings": findings,
    }


def _http_get_json(url: str, *, timeout_s: float = 10.0, urlopen_fn: Callable[..., Any] | None = None) -> Any:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported snapshot URL scheme: {parsed.scheme!r}")
    if parsed.hostname not in ("127.0.0.1", "::1", "localhost"):
        raise ValueError(
            f"Refusing non-loopback snapshot URL host {parsed.hostname!r}; use local bill_index.py (127.0.0.1:8096) or a local JSON file"
        )
    opener = urlopen_fn or _NO_REDIRECT_OPENER.open
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    with opener(req, timeout=timeout_s) as resp:
        return json.loads(resp.read(1048576).decode("utf-8", errors="replace"))


def load_snapshot_source(
    path_or_url: str,
    *,
    rpc_url: str | None = None,
) -> Any:
    """Load bills from a local JSON file, '-' stdin, or loopback bill_index.py HTTP endpoint."""
    target = path_or_url.strip()
    if target == "-":
        return json.loads(sys.stdin.read())

    if target.startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(target)
        base = f"{parsed.scheme}://{parsed.netloc}"
        path = parsed.path.rstrip("/")
        if path in ("", "/health"):
            deadlines = _http_get_json(f"{base}/api/settlements/deadlines")
            tracked = deadlines.get("bills") if isinstance(deadlines, dict) else []
            bill_addrs = sorted(
                {
                    _norm_addr(item.get("bill"))
                    for item in (tracked or [])
                    if isinstance(item, dict) and _norm_addr(item.get("bill"))
                }
            )
            assembled: list[dict[str, Any]] = []
            for addr in bill_addrs:
                detail = _http_get_json(f"{base}/settlements/{addr}")
                if rpc_url:
                    chain_view = fetch_bill_via_rpc(addr, rpc_url)
                    if isinstance(detail, dict) and isinstance(detail.get("events"), list):
                        chain_view["events"] = detail["events"]
                    assembled.append(chain_view)
                elif isinstance(detail, dict):
                    assembled.append(detail)
            return {"bills": assembled}

        payload = _http_get_json(target)
        if rpc_url and isinstance(payload, dict) and _norm_addr(payload.get("bill")):
            addr = _norm_addr(payload["bill"])
            chain_view = fetch_bill_via_rpc(addr, rpc_url)
            if isinstance(payload.get("events"), list):
                chain_view["events"] = payload["events"]
            return chain_view
        return payload

    raw_text = Path(target).read_text(encoding="utf-8")
    return json.loads(raw_text)


# ─── Offline Golden Self-Test Suite (--self-test) ────────────────────────────

def build_golden_fixtures(now_ts: int = 1_796_700_000) -> dict[str, Any]:
    """Return synthetic clean Mainnet-480 fixtures + SC-1..SC-4 exploit-precursor fixtures."""
    owner_a = "0xf76b2c6ea85c30ef3562b471a1e33c8d57786d5f"
    copayer_b = "0x2cf606f6ca5a5159816ac3c55eed64c672e54a1b"
    attacker_e = "0xdead00000000000000000000000000000000beef"
    rogue_router = "0x9999999999999999999999999999999999999999"

    clean_df1 = {
        "id": "DF-1-CLEAN",
        "bill": "0xc0901cFD785c31DCB7c4f93620f46EAd11910222",
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner_a,
        "router": CANONICAL_ROUTER,
        "token": CANONICAL_USDC,
        "escrowBalance": 0,
        "settlementInitiated": False,
        "createdAt": now_ts - 90_000,
        "expiresAt": now_ts - 90_000 + MAX_HOLD_SECONDS,
        "pulled": {},
        "seats": [
            {"seatId": 0, "wallet": owner_a, "joinedAt": now_ts - 90_000, "active": True},
            {"seatId": 1, "wallet": copayer_b, "joinedAt": now_ts - 90_000, "active": True},
        ],
        "settlements": [
            {
                "settlementId": 0,
                "totalAmount": 500_000,
                "initiatedAt": now_ts - 89_500,
                "fullyConfirmedAt": now_ts - 89_400,
                "settledAt": now_ts - 85_000,
                "refunded": False,
            }
        ],
    }

    clean_d1_rescued = {
        "id": "D1-SELF-RESCUED",
        "bill": "0xFC584eb1e11F32BD9794Ff5cAC67486d6E33E7FE",
        "chainId": CHAIN_ID_MAINNET,
        "owner": copayer_b,
        "router": CANONICAL_ROUTER,
        "token": CANONICAL_USDC,
        "escrowBalance": 0,
        "settlementInitiated": False,
        "rescueDone": True,
        "createdAt": now_ts - MAX_HOLD_SECONDS - 20_000,
        "expiresAt": now_ts - 20_000,
        "pulled": {},
        "settlements": [],
    }

    sc1_precursor = {
        "id": "SC1-ATTACK",
        "bill": "0x1111111111111111111111111111111111111111",
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner_a,
        "router": CANONICAL_ROUTER,
        "token": CANONICAL_USDC,
        "escrowBalance": 0,
        "settlementInitiated": True,
        "createdAt": now_ts - (MAX_HOLD_SECONDS - 3600),
        "expiresAt": now_ts + 3600,
        "pulled": {owner_a: 250_000, copayer_b: 250_000},
        "settlements": [
            {
                "settlementId": 0,
                "totalAmount": 500_000,
                "initiatedAt": now_ts - (MAX_HOLD_SECONDS - 3600),
                "fullyConfirmedAt": 0,
                "settledAt": 0,
                "refunded": False,
            }
        ],
    }

    sc2_hijack = {
        "id": "SC2-ATTACK",
        "bill": "0x2222222222222222222222222222222222222222",
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner_a,
        "router": CANONICAL_ROUTER,
        "token": CANONICAL_USDC,
        "escrowBalance": 500_000,
        "settlementInitiated": False,
        "createdAt": now_ts - 1800,
        "expiresAt": now_ts - 1800 + MAX_HOLD_SECONDS,
        "pulled": {owner_a: 250_000, copayer_b: 250_000},
        "events": [
            {
                "event": "SeatWalletRotated",
                "seatId": 1,
                "from": copayer_b,
                "to": attacker_e,
                "actor": owner_a,
                "tx_hash": "0x" + "ab" * 32,
            }
        ],
    }

    sc3_stall = {
        "id": "SC3-ATTACK",
        "bill": "0x3333333333333333333333333333333333333333",
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner_a,
        "router": CANONICAL_ROUTER,
        "token": CANONICAL_USDC,
        "escrowBalance": 0,
        "settlementInitiated": True,
        "createdAt": now_ts - (MAX_HOLD_SECONDS - 1800),
        "expiresAt": now_ts + MAX_HOLD_SECONDS,
        "pulled": {owner_a: 100_000, copayer_b: 400_000},
        "settlements": [
            {
                "settlementId": 0,
                "totalAmount": 499_999,
                "initiatedAt": now_ts - (MAX_HOLD_SECONDS - 1800),
                "fullyConfirmedAt": 0,
                "settledAt": 0,
                "refunded": False,
            },
            {
                "settlementId": 1,
                "totalAmount": 1,
                "initiatedAt": now_ts,
                "fullyConfirmedAt": 0,
                "settledAt": 0,
                "refunded": False,
            },
        ],
    }

    sc4_spoof = {
        "id": "SC4-ATTACK",
        "bill": "0x4444444444444444444444444444444444444444",
        "chainId": CHAIN_ID_MAINNET,
        "owner": owner_a,
        "router": rogue_router,
        "token": CANONICAL_USDC,
        "escrowBalance": 0,
        "settlementInitiated": False,
        "createdAt": now_ts - 600,
        "expiresAt": now_ts - 600 + MAX_HOLD_SECONDS,
        "pulled": {},
        "settlements": [],
    }

    return {
        "now_ts": now_ts,
        "clean": [clean_df1, clean_d1_rescued],
        "attacks": [sc1_precursor, sc2_hijack, sc3_stall, sc4_spoof],
    }


def run_self_test() -> dict[str, Any]:
    """Execute offline golden verification across selector pin, clean bills, SC-1..SC-4, and AI analyst."""
    sel_proof = verify_router_pause_selector()
    assert sel_proof["selector"] == "0x53ec61be", f"unexpected selector: {sel_proof}"
    assert sel_proof["oz_pause_absent"] is True

    fixtures = build_golden_fixtures()
    now_ts = fixtures["now_ts"]

    clean_report = analyze_bills({"bills": fixtures["clean"]}, now_ts=now_ts)
    assert clean_report["findings_count"] == 0, f"clean fixtures produced findings: {clean_report}"
    assert clean_report["guardian_response"]["action_required"] is False
    clean_ai = explain_with_local_ai(clean_report, use_llm=False)
    assert clean_ai["summary"].startswith("[CSO-OK]")

    attack_report = analyze_bills({"bills": fixtures["attacks"]}, now_ts=now_ts)
    rule_ids = {f["rule_id"] for f in attack_report["findings"]}
    expected_rules = {RULE_SC1, RULE_SC2, RULE_SC3, RULE_SC4}
    assert expected_rules.issubset(rule_ids), f"missing rules: {expected_rules - rule_ids}"

    resp = attack_report["guardian_response"]
    assert resp["action_required"] is True
    assert resp["zero_key_custody"] is True
    assert resp["chain_id"] == 480
    assert resp["target_router"] == CANONICAL_ROUTER
    assert resp["guardian_eoa"] == CANONICAL_GUARDIAN
    assert resp["function_signature"] == "pauseNewActivity()"
    assert resp["selector"] == "0x53ec61be"
    assert "--ledger" in resp["cast_send_ledger_command"]

    det_ai = explain_with_local_ai(attack_report, use_llm=False)
    assert det_ai["source"] == "deterministic_fallback"
    assert det_ai["summary"].startswith("[CSO-THREAT]")

    # Verify strict loopback enforcement rejects external exfiltration targets.
    blocked_external = False
    try:
        explain_with_local_ai(attack_report, llm_url="https://example.com/v1/chat/completions", use_llm=True)
    except ValueError:
        blocked_external = True
    assert blocked_external, "non-loopback LLM URL was not rejected"

    return {
        "self_test": "PASS",
        "router_pause_verification": sel_proof,
        "clean_bills_checked": clean_report["bills_scanned"],
        "attack_rules_verified": sorted(expected_rules),
        "guardian_selector": resp["selector"],
    }


# ─── CLI Entrypoint ──────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CSO On-Chain Escrow Guardian Sentinel (World Chain Mainnet 480, zero-key)."
    )
    parser.add_argument("--self-test", action="store_true", help="Run offline golden SC-1..SC-4 verification suite")
    parser.add_argument(
        "--snapshot",
        help="Path to bill snapshot JSON ('-' for stdin) or loopback bill_index.py URL (http://127.0.0.1:8096)",
    )
    parser.add_argument("--rpc-url", default=None, help="Optional read-only World Chain Mainnet-480 JSON-RPC URL")
    parser.add_argument("--bill", action="append", default=[], help="Probe specific bill clone(s) via read-only RPC")
    parser.add_argument("--now-ts", type=int, default=None, help="Override evaluation unix timestamp")
    parser.add_argument("--llm-url", default=None, help="Loopback-only Strata OpenAI-compatible chat completions URL")
    parser.add_argument("--no-llm", action="store_true", help="Disable local Strata LLM call; emit deterministic brief")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON ready for swarm_sight.py ingestion")
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit with code 1 when CRITICAL or HIGH Mainnet-480 findings are present",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        result = run_self_test()
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print(
                f"CSO ONCHAIN GUARDIAN SELF-TEST PASS — "
                f"router={CANONICAL_ROUTER} fn={ROUTER_PAUSE_SIGNATURE} selector={ROUTER_PAUSE_SELECTOR} "
                f"rules={','.join(result['attack_rules_verified'])}"
            )
        return 0

    raw_input: Any = None
    if args.snapshot:
        raw_input = load_snapshot_source(args.snapshot, rpc_url=args.rpc_url)
    elif args.bill:
        rpc_target = args.rpc_url or DEFAULT_MAINNET_RPC
        raw_input = {"bills": [fetch_bill_via_rpc(addr, rpc_target) for addr in args.bill]}
    else:
        parser.error("Provide --self-test, --snapshot <path_or_loopback_url>, or --bill <0xaddr>")

    report = analyze_bills(raw_input, now_ts=args.now_ts)
    analyst = explain_with_local_ai(
        report,
        llm_url=args.llm_url,
        use_llm=not args.no_llm,
    )
    report["ai_analyst"] = analyst

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(analyst["summary"])
        if report["guardian_response"]["action_required"]:
            print(f"LEDGER CMD: {report['guardian_response']['cast_send_ledger_command']}")
        print(report["sig_footer"])

    if args.fail_on_findings and report["guardian_response"]["action_required"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
