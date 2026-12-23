#!/usr/bin/env python3
"""x402_v2_buyer_guard.py: Zero-dependency Python x402 V2 pre-signature buyer guard.

Targets x402 V2 Base64 JSON headers (PAYMENT-REQUIRED, PAYMENT-SIGNATURE,
PAYMENT-RESPONSE) and rejects deprecated V1 X-PAYMENT headers. Verifies the
payee wallet via fluxnimbusai.com/mcp (tandahbs_check_wallet) before signing.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import urllib.request
from typing import Any, Callable

PAYMENT_REQUIRED_HEADER = "PAYMENT-REQUIRED"
PAYMENT_SIGNATURE_HEADER = "PAYMENT-SIGNATURE"
PAYMENT_RESPONSE_HEADER = "PAYMENT-RESPONSE"
DEPRECATED_V1_HEADERS = ("X-PAYMENT", "X-PAYMENT-RESPONSE")
DEFAULT_MCP_URL = "https://fluxnimbusai.com/mcp"

_ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def encode_x402_v2_header(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(raw).decode("ascii")


def decode_x402_v2_payment_required(headers_or_b64: dict[str, str] | str) -> dict[str, Any]:
    if isinstance(headers_or_b64, str):
        raw_b64 = headers_or_b64.strip()
    elif isinstance(headers_or_b64, dict):
        lowered = {str(k).lower(): str(v) for k, v in headers_or_b64.items()}
        raw_b64 = lowered.get(PAYMENT_REQUIRED_HEADER.lower(), "").strip()
        if not raw_b64:
            for legacy in DEPRECATED_V1_HEADERS:
                if legacy.lower() in lowered:
                    return {"ok": False, "code": "ERR_X402_V1_DEPRECATED"}
            return {"ok": False, "code": "ERR_MISSING_PAYMENT_REQUIRED"}
    else:
        return {"ok": False, "code": "ERR_MISSING_PAYMENT_REQUIRED"}

    try:
        parsed = json.loads(base64.b64decode(raw_b64.encode("ascii")).decode("utf-8"))
    except Exception:
        return {"ok": False, "code": "ERR_MALFORMED_X402_V2_HEADER"}

    if not isinstance(parsed, dict) or parsed.get("x402Version") != 2:
        return {"ok": False, "code": "ERR_X402_V1_DEPRECATED"}
    accepts_raw = parsed.get("accepts")
    if not isinstance(accepts_raw, list) or not accepts_raw:
        return {"ok": False, "code": "ERR_EMPTY_ACCEPTS"}

    accepts = []
    for item in accepts_raw:
        if not isinstance(item, dict):
            return {"ok": False, "code": "ERR_INVALID_ACCEPT_ENTRY"}
        pay_to = str(item.get("payTo", "")).strip()
        amount = str(item.get("amount", item.get("maxAmountRequired", ""))).strip()
        if not _ADDR_RE.match(pay_to) or not amount.isdigit():
            return {"ok": False, "code": "ERR_INVALID_ACCEPT_ENTRY"}
        accepts.append(
            {
                "scheme": str(item.get("scheme", "exact")),
                "network": str(item.get("network", "")),
                "asset": str(item.get("asset", "")),
                "payTo": pay_to,
                "amountMicros": amount,
                "raw": item,
            }
        )
    return {"ok": True, "code": "OK", "x402Version": 2, "accepts": accepts}


def _default_mcp_check(mcp_url: str, wallet: str, timeout: float = 1.5) -> dict[str, Any]:
    body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "tandahbs_check_wallet", "arguments": {"query": wallet}},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        mcp_url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "TandaX402V2Guard/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def guard_x402_v2_before_payment_signature(
    headers_or_b64: dict[str, str] | str,
    *,
    min_score_100: int = 50,
    accept_index: int = 0,
    mcp_url: str = DEFAULT_MCP_URL,
    check_fn: Callable[[str, str], dict[str, Any]] | None = None,
    sign_fn: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    decoded = decode_x402_v2_payment_required(headers_or_b64)
    if not decoded.get("ok"):
        return {
            "allow_payment_signature": False,
            "code": decoded["code"],
            "payment_signature_header": None,
        }
    accepts = decoded["accepts"]
    if accept_index < 0 or accept_index >= len(accepts):
        return {
            "allow_payment_signature": False,
            "code": "ERR_ACCEPT_INDEX_OUT_OF_RANGE",
            "payment_signature_header": None,
        }
    selected = accepts[accept_index]
    checker = check_fn or _default_mcp_check
    try:
        mcp_resp = checker(mcp_url, selected["payTo"])
    except Exception:
        return {
            "allow_payment_signature": False,
            "code": "ERR_TRUST_CHECK_UNAVAILABLE",
            "payment_signature_header": None,
        }
    sc = (mcp_resp.get("result") or {}).get("structuredContent") or mcp_resp
    quarantined = bool(sc.get("quarantined") or (sc.get("risk") or {}).get("quarantined"))
    score_100 = int(((sc.get("trust_score") or {}).get("score_100")) or sc.get("score_100") or 0)
    cap_usdc = float(((sc.get("band") or {}).get("effective_cap_usdc")) or sc.get("effective_cap_usdc") or 0)
    requested_usdc = int(selected["amountMicros"]) / 1_000_000.0
    standing = {"quarantined": quarantined, "score_100": score_100, "effective_cap_usdc": cap_usdc}

    if quarantined:
        return {"allow_payment_signature": False, "code": "ERR_PAYEE_QUARANTINED", "payment_signature_header": None, "standing": standing}
    if score_100 < min_score_100:
        return {"allow_payment_signature": False, "code": "ERR_PAYEE_BELOW_MIN_SCORE", "payment_signature_header": None, "standing": standing}
    if cap_usdc < requested_usdc:
        return {"allow_payment_signature": False, "code": "ERR_PAYEE_CAP_EXCEEDED", "payment_signature_header": None, "standing": standing}

    sig_hdr = None
    if sign_fn is not None:
        sig_hdr = encode_x402_v2_header(
            {"x402Version": 2, "accepted": selected["raw"], "payload": sign_fn(selected, standing)}
        )
    return {
        "allow_payment_signature": True,
        "code": "OK",
        "header_name": PAYMENT_SIGNATURE_HEADER,
        "payment_signature_header": sig_hdr,
        "standing": standing,
    }


def run_selftest() -> int:
    payee = "0x1111111111111111111111111111111111111111"
    b64 = encode_x402_v2_header(
        {"x402Version": 2, "accepts": [{"scheme": "exact", "network": "eip155:480", "asset": "USDC", "payTo": payee, "amount": "100000"}]}
    )
    assert decode_x402_v2_payment_required({"X-PAYMENT": "old"})["code"] == "ERR_X402_V1_DEPRECATED"
    bad = guard_x402_v2_before_payment_signature(
        {PAYMENT_REQUIRED_HEADER: b64},
        min_score_100=55,
        check_fn=lambda _u, _w: {"result": {"structuredContent": {"quarantined": False, "trust_score": {"score_100": 35}, "band": {"effective_cap_usdc": 25}}}},
    )
    assert bad["allow_payment_signature"] is False and bad["code"] == "ERR_PAYEE_BELOW_MIN_SCORE"
    good = guard_x402_v2_before_payment_signature(
        {PAYMENT_REQUIRED_HEADER: b64},
        min_score_100=55,
        check_fn=lambda _u, _w: {"result": {"structuredContent": {"quarantined": False, "trust_score": {"score_100": 78}, "band": {"effective_cap_usdc": 250}}}},
        sign_fn=lambda _s, _st: {"signature": "0xabc123"},
    )
    assert good["allow_payment_signature"] is True and isinstance(good["payment_signature_header"], str)
    print("X402_V2_BUYER_GUARD SELFTEST: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="x402 V2 pre-signature buyer guard.")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_selftest()
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
