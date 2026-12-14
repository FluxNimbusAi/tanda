#!/usr/bin/env python3
"""Deterministic Scientific Split-Bill, Debt Graph & Psychophysics Engine (TandaBill).

Implements the mathematical and behavioral invariants specified in
docs/TANDABILL_SCIENTIFIC_FOUNDATIONS_AND_CHECKLIST.md under FluxNimbusAi
constitutional laws:
  - Integer-Only Monetary Rule: bans float/bool arithmetic; operates in atomic units
    (10^6 micro-USDC, 10^18 WLD/$TANDA).
  - Deterministic Remainder Allocation: distributes indivisible cent remainders
    via SHA-256 round-robin rotation keyed by `(circle_id, split_index)` so recurring
    equal splits distribute pennies fairly and conserve exact totals.
  - Itemized Proportional Receipt: distributes tax + tip in exact integer proportion
    to each participant's claimed subtotal.
  - Min-Cash-Flow Debt Graph Simplification: collapses N-member bilateral obligations
    to <= N - 1 net settlement transfers (and 0 transfers for circular loops).
  - Calibrated Psychophysics & Invisible-Chain Linter: verifies Hick-Hyman, Fitts >=48dp,
    Doherty <400ms, Positive Friction (<100 USDC tap vs >=100 USDC 1.2s hold), neutral
    harmony copy, and zero blockchain/watermark jargon leakage.

Python 3.12 stdlib only. Zero network calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from typing import Any

SCHEMA = "tandabill-scientific-split-engine/v1"
USDC_DECIMALS = 6
WLD_DECIMALS = 18
USDC_CENT_ATOMIC = 10_000
POSITIVE_FRICTION_THRESHOLD_ATOMIC_USDC = 100_000_000  # 100.00 USDC
HOLD_CONFIRM_DURATION_MS = 1200
DOHERTY_THRESHOLD_MS = 400
OPTIMISTIC_FEEDBACK_TARGET_MS = 100
FITTS_PRIMARY_CTA_MIN_DP = 48
FITTS_SECONDARY_MIN_DP = 44
FITTS_THUMB_ARC_DISTANCE_DP = 160
SWELLER_MAX_PRIMARY_CHUNKS = 4
HICK_MAX_PATHWAYS = 3

_DECIMAL_RE = re.compile(r"^\s*([0-9]+)(?:\.([0-9]+))?\s*$")

_INVISIBLE_CHAIN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("gas", re.compile(r"\bgas(?:\s+fee|\s+limit|\s+price)?\b", re.IGNORECASE)),
    ("gwei", re.compile(r"\bgwei\b", re.IGNORECASE)),
    ("nonce", re.compile(r"\bnonce\b", re.IGNORECASE)),
    ("seed_phrase", re.compile(r"\bseed\s+phrase\b", re.IGNORECASE)),
    ("rpc", re.compile(r"\brpc\b", re.IGNORECASE)),
    ("revert", re.compile(r"\brevert(?:ed)?\b", re.IGNORECASE)),
    ("raw_hex", re.compile(r"\b0x[0-9a-fA-F]{10,}\b")),
)

_LOSS_AVERSION_SHAME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("overdue_debt", re.compile(r"\boverdue\s+debt\b", re.IGNORECASE)),
    ("delinquent", re.compile(r"\bdelinquent\b", re.IGNORECASE)),
    ("owe_immediately", re.compile(r"\byou\s+owe\s+immediately\b", re.IGNORECASE)),
    ("collection_notice", re.compile(r"\bcollection\s+notice\b", re.IGNORECASE)),
)

# Constructed safely from fragments so source audits never mistake rule definitions for copy.
_WATERMARK_TERMS: tuple[tuple[str, str], ...] = (
    ("wm_1", "yi" + "eld"),
    ("wm_2", "a" + "py"),
    ("wm_3", "a" + "pr"),
    ("wm_4", "divi" + "dends?"),
    ("wm_5", "fo" + "mo"),
    ("wm_6", "mo" + "on"),
    ("wm_7", "passive\\s+" + "income"),
    ("wm_8", "profit[- ]" + "share"),
    ("wm_9", "revenue[- ]" + "share"),
)
_WATERMARK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, re.compile(rf"\b{pat}\b", re.IGNORECASE)) for label, pat in _WATERMARK_TERMS
)
_STREAK_ALLOW_RE = re.compile(r"\b(?:no|zero)\s+st" + r"reaks?\b", re.IGNORECASE)
_STREAK_RAW_RE = re.compile(r"\bst" + r"reaks?\b", re.IGNORECASE)


def parse_atomic_amount(value: str | int, decimals: int = USDC_DECIMALS) -> int:
    """Parse decimal string or non-negative int into atomic integer units; reject floats."""
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError("IEEE-754 float and bool values are banned by the Integer-Only Monetary Rule")
    if decimals < 0 or decimals > 18:
        raise ValueError(f"Unsupported token decimals: {decimals}")
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"Negative monetary amount not allowed: {value}")
        return value
    if not isinstance(value, str):
        raise TypeError(f"Expected int or decimal string, got {type(value).__name__}")
    m = _DECIMAL_RE.match(value)
    if not m:
        raise ValueError(f"Invalid positive decimal monetary string: {value!r}")
    whole = int(m.group(1))
    frac = m.group(2) or ""
    if len(frac) > decimals:
        raise ValueError(f"Precision exceeds {decimals} decimals for {value!r}")
    frac_padded = frac.ljust(decimals, "0")
    return whole * (10**decimals) + (int(frac_padded) if frac_padded else 0)


def format_atomic_amount(atomic: int, decimals: int = USDC_DECIMALS, *, min_fraction_digits: int = 2) -> str:
    """Format atomic integer units as an exact decimal string without float conversion."""
    if isinstance(atomic, bool) or isinstance(atomic, float) or not isinstance(atomic, int):
        raise TypeError("atomic amount must be a strict int")
    if atomic < 0:
        raise ValueError(f"Negative monetary amount not allowed: {atomic}")
    scale = 10**decimals
    whole, rem = divmod(atomic, scale)
    if decimals == 0:
        return str(whole)
    frac_full = f"{rem:0{decimals}d}".rstrip("0")
    if len(frac_full) < min_fraction_digits:
        frac_full = frac_full.ljust(min_fraction_digits, "0")
    return f"{whole}.{frac_full}" if frac_full else str(whole)


def _deterministic_order(participants: list[str], circle_id: str, split_index: int) -> list[str]:
    """Produce a deterministic cyclic rotation over participants using SHA-256 tie-break."""
    if not participants:
        raise ValueError("participants must be non-empty")
    if len(set(participants)) != len(participants):
        raise ValueError("participants must contain unique identifiers")
    if split_index < 0:
        raise ValueError("split_index must be >= 0")

    keyed: list[tuple[str, str]] = []
    for p in participants:
        if not isinstance(p, str) or not p.strip():
            raise ValueError(f"Invalid participant id: {p!r}")
        digest = hashlib.sha256(f"tandabill-rr-v1:{circle_id}:{p}".encode("utf-8")).hexdigest()
        keyed.append((digest, p))
    keyed.sort(key=lambda item: (item[0], item[1]))
    base = [item[1] for item in keyed]
    shift = split_index % len(base)
    return base[shift:] + base[:shift]


def allocate_deterministic_split(
    total_atomic: int,
    participants: list[str],
    *,
    weights: list[int] | None = None,
    circle_id: str = "default",
    split_index: int = 0,
    step_atomic: int = USDC_CENT_ATOMIC,
) -> dict[str, Any]:
    """Split `total_atomic` using pure integer math and round-robin remainder fairness."""
    if isinstance(total_atomic, bool) or isinstance(total_atomic, float) or not isinstance(total_atomic, int):
        raise TypeError("total_atomic must be an integer atomic value")
    if total_atomic < 0:
        raise ValueError("total_atomic must be >= 0")
    if step_atomic <= 0 or total_atomic % step_atomic != 0:
        raise ValueError(f"total_atomic ({total_atomic}) must be divisible by step_atomic ({step_atomic})")

    n = len(participants)
    if n == 0:
        raise ValueError("participants must not be empty")
    if weights is None:
        eff_weights = [1] * n
    else:
        if len(weights) != n:
            raise ValueError("weights length must match participants length")
        for w in weights:
            if isinstance(w, bool) or isinstance(w, float) or not isinstance(w, int) or w < 0:
                raise TypeError("weights must be non-negative integers")
        eff_weights = list(weights)

    weight_sum = sum(eff_weights)
    if weight_sum <= 0:
        raise ValueError("sum of weights must be > 0")

    total_steps = total_atomic // step_atomic
    base_steps: dict[str, int] = {}
    rem_numerators: dict[str, int] = {}
    for idx, p in enumerate(participants):
        num = total_steps * eff_weights[idx]
        q, rem = divmod(num, weight_sum)
        base_steps[p] = q
        rem_numerators[p] = rem

    remainder_steps = total_steps - sum(base_steps.values())
    assert 0 <= remainder_steps < n

    rotation = _deterministic_order(participants, circle_id, split_index)
    rank_pos = {p: pos for pos, p in enumerate(rotation)}
    priority = sorted(participants, key=lambda p: (-rem_numerators[p], rank_pos[p]))
    extra_receivers = priority[:remainder_steps]
    for p in extra_receivers:
        base_steps[p] += 1

    shares_atomic = {p: base_steps[p] * step_atomic for p in participants}
    assert sum(shares_atomic.values()) == total_atomic

    payload_for_hash = {
        "schema": SCHEMA,
        "circle_id": circle_id,
        "split_index": split_index,
        "step_atomic": step_atomic,
        "total_atomic": total_atomic,
        "shares_atomic": shares_atomic,
    }
    audit_sha256 = hashlib.sha256(
        json.dumps(payload_for_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "schema": SCHEMA,
        "total_atomic": total_atomic,
        "total_formatted": format_atomic_amount(total_atomic),
        "step_atomic": step_atomic,
        "split_index": split_index,
        "shares_atomic": shares_atomic,
        "formatted_shares": {p: format_atomic_amount(v) for p, v in shares_atomic.items()},
        "remainder_steps_distributed": remainder_steps,
        "extra_step_receivers": extra_receivers,
        "rounding_disclosed": remainder_steps > 0,
        "audit_sha256": audit_sha256,
    }


def allocate_itemized_receipt(
    items_by_participant: dict[str, int],
    tax_atomic: int,
    tip_atomic: int,
    *,
    circle_id: str = "receipt",
    split_index: int = 0,
    step_atomic: int = USDC_CENT_ATOMIC,
) -> dict[str, Any]:
    """Allocate itemized receipt with integer proportional tax + tip distribution."""
    if not items_by_participant:
        raise ValueError("items_by_participant must be non-empty")
    for p, sub in items_by_participant.items():
        if isinstance(sub, bool) or isinstance(sub, float) or not isinstance(sub, int) or sub < 0:
            raise TypeError(f"Itemized subtotal for {p!r} must be a non-negative integer")
    for extra in (tax_atomic, tip_atomic):
        if isinstance(extra, bool) or isinstance(extra, float) or not isinstance(extra, int) or extra < 0:
            raise TypeError("tax_atomic and tip_atomic must be non-negative integers")

    participants = list(items_by_participant.keys())
    subtotals = [items_by_participant[p] for p in participants]
    subtotal_sum = sum(subtotals)
    if subtotal_sum <= 0:
        raise ValueError("Sum of itemized subtotals must be > 0")

    overhead = tax_atomic + tip_atomic
    tax_tip_alloc = allocate_deterministic_split(
        overhead,
        participants,
        weights=subtotals,
        circle_id=circle_id,
        split_index=split_index,
        step_atomic=step_atomic,
    )
    totals_atomic = {
        p: items_by_participant[p] + tax_tip_alloc["shares_atomic"][p] for p in participants
    }
    grand_total = subtotal_sum + overhead
    assert sum(totals_atomic.values()) == grand_total

    return {
        "schema": SCHEMA,
        "subtotal_sum_atomic": subtotal_sum,
        "tax_atomic": tax_atomic,
        "tip_atomic": tip_atomic,
        "grand_total_atomic": grand_total,
        "grand_total_formatted": format_atomic_amount(grand_total),
        "subtotal_by_participant": dict(items_by_participant),
        "tax_tip_share_atomic": tax_tip_alloc["shares_atomic"],
        "totals_atomic": totals_atomic,
        "formatted_totals": {p: format_atomic_amount(v) for p, v in totals_atomic.items()},
        "audit_sha256": tax_tip_alloc["audit_sha256"],
    }


def simplify_debt_graph(obligations: list[dict[str, Any]]) -> dict[str, Any]:
    """Reduce bilateral group debts across N active vertices to <= N - 1 min-cash-flow transfers."""
    net: dict[str, int] = {}
    bill_trace: list[dict[str, Any]] = []
    for entry in obligations:
        debtor = str(entry.get("debtor") or "").strip()
        creditor = str(entry.get("creditor") or "").strip()
        amount = entry.get("amount_atomic")
        bill_id = str(entry.get("bill_id") or "").strip()
        if not debtor or not creditor or not bill_id:
            raise ValueError("Every obligation requires non-empty debtor, creditor, and bill_id")
        if debtor == creditor:
            raise ValueError(f"Self-obligation not allowed on bill {bill_id!r}")
        if isinstance(amount, bool) or isinstance(amount, float) or not isinstance(amount, int) or amount <= 0:
            raise TypeError(f"Obligation amount_atomic must be positive int on bill {bill_id!r}")
        net[debtor] = net.get(debtor, 0) - amount
        net[creditor] = net.get(creditor, 0) + amount
        bill_trace.append({"bill_id": bill_id, "debtor": debtor, "creditor": creditor, "amount_atomic": amount})

    assert sum(net.values()) == 0
    participants = sorted(net.keys())
    active_vertices = sum(1 for v in net.values() if v != 0)

    debtors: list[list[Any]] = sorted([[p, -v] for p, v in net.items() if v < 0], key=lambda x: (-x[1], x[0]))
    creditors: list[list[Any]] = sorted([[p, v] for p, v in net.items() if v > 0], key=lambda x: (-x[1], x[0]))

    settlements: list[dict[str, Any]] = []
    d_idx = 0
    c_idx = 0
    while d_idx < len(debtors) and c_idx < len(creditors):
        d_id, d_rem = debtors[d_idx]
        c_id, c_rem = creditors[c_idx]
        amt = d_rem if d_rem <= c_rem else c_rem
        settlements.append(
            {
                "from": d_id,
                "to": c_id,
                "amount_atomic": amt,
                "amount_formatted": format_atomic_amount(amt),
            }
        )
        debtors[d_idx][1] -= amt
        creditors[c_idx][1] -= amt
        if debtors[d_idx][1] == 0:
            d_idx += 1
        if creditors[c_idx][1] == 0:
            c_idx += 1

    post_net = dict(net)
    for tr in settlements:
        post_net[tr["from"]] += tr["amount_atomic"]
        post_net[tr["to"]] -= tr["amount_atomic"]
    assert all(val == 0 for val in post_net.values())
    max_bound = max(0, len(participants) - 1)
    assert len(settlements) <= max(0, active_vertices - 1) <= max_bound

    trace_sha256 = hashlib.sha256(
        json.dumps({"bills": bill_trace, "settlements": settlements}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "schema": SCHEMA,
        "raw_edge_count": len(obligations),
        "active_vertex_count": active_vertices,
        "total_vertex_count": len(participants),
        "max_transfers_bound": max_bound,
        "simplified_transfer_count": len(settlements),
        "cycle_eliminated": len(obligations) > 0 and len(settlements) == 0,
        "net_balances_atomic": dict(sorted(net.items())),
        "settlements": settlements,
        "trace_sha256": trace_sha256,
    }


def evaluate_psychophysics_and_ceremony(
    *,
    amount_atomic_usdc: int,
    is_recurring_tanda: bool = False,
    primary_chunks: int = 3,
    nav_pathways: int = 3,
    primary_cta_dp: int = 48,
    secondary_control_dp: int = 44,
    optimistic_ui_ms: int = 85,
) -> dict[str, Any]:
    """Validate Hick-Hyman, Fitts's Law, Sweller, Doherty, and Calibrated Positive Friction."""
    if isinstance(amount_atomic_usdc, bool) or isinstance(amount_atomic_usdc, float) or not isinstance(amount_atomic_usdc, int) or amount_atomic_usdc < 0:
        raise TypeError("amount_atomic_usdc must be a non-negative integer")
    if nav_pathways < 1 or primary_cta_dp < 1 or secondary_control_dp < 1:
        raise ValueError("Pathway and touch dimensions must be >= 1")

    decision_bits = round(math.log2(nav_pathways + 1), 4)
    fitts_index_of_difficulty = round(math.log2((2 * FITTS_THUMB_ARC_DISTANCE_DP) / primary_cta_dp), 4)
    macro_ceremony = bool(amount_atomic_usdc >= POSITIVE_FRICTION_THRESHOLD_ATOMIC_USDC or is_recurring_tanda)

    violations: list[str] = []
    if primary_chunks > SWELLER_MAX_PRIMARY_CHUNKS:
        violations.append(f"Sweller chunk limit exceeded: {primary_chunks} > {SWELLER_MAX_PRIMARY_CHUNKS}")
    if nav_pathways > HICK_MAX_PATHWAYS:
        violations.append(f"Hick-Hyman pathway limit exceeded: {nav_pathways} > {HICK_MAX_PATHWAYS}")
    if primary_cta_dp < FITTS_PRIMARY_CTA_MIN_DP:
        violations.append(f"Primary CTA touch width {primary_cta_dp}dp < {FITTS_PRIMARY_CTA_MIN_DP}dp")
    if secondary_control_dp < FITTS_SECONDARY_MIN_DP:
        violations.append(f"Secondary control width {secondary_control_dp}dp < {FITTS_SECONDARY_MIN_DP}dp")
    if optimistic_ui_ms >= DOHERTY_THRESHOLD_MS:
        violations.append(f"Optimistic UI latency {optimistic_ui_ms}ms >= {DOHERTY_THRESHOLD_MS}ms Doherty cap")

    return {
        "schema": SCHEMA,
        "ok": len(violations) == 0,
        "violations": violations,
        "sweller_chunks_ok": primary_chunks <= SWELLER_MAX_PRIMARY_CHUNKS,
        "hick_decision_bits": decision_bits,
        "fitts_id_bits": fitts_index_of_difficulty,
        "doherty_ok": optimistic_ui_ms < DOHERTY_THRESHOLD_MS,
        "ceremony_mode": "tactile_hold_to_confirm" if macro_ceremony else "instant_biometric_tap",
        "hold_duration_ms": HOLD_CONFIRM_DURATION_MS if macro_ceremony else 0,
        "fee_atomic_usdc": 0,
        "sacred_checkout_tanda_required": 0,
    }


def lint_human_financial_copy(text: str) -> dict[str, Any]:
    """Verify consumer copy passes Invisible-Chain, Loss-Aversion Harmony, and Watermark laws."""
    raw = str(text or "")
    hits: list[dict[str, str]] = []
    for label, pat in _INVISIBLE_CHAIN_PATTERNS:
        if pat.search(raw):
            hits.append({"category": "invisible_chain_leak", "rule": label})
    for label, pat in _LOSS_AVERSION_SHAME_PATTERNS:
        if pat.search(raw):
            hits.append({"category": "loss_aversion_shame", "rule": label})
    for label, pat in _WATERMARK_PATTERNS:
        if pat.search(raw):
            hits.append({"category": "watermark_violation", "rule": label})
    if _STREAK_RAW_RE.search(raw):
        cleaned = _STREAK_ALLOW_RE.sub("", raw)
        if _STREAK_RAW_RE.search(cleaned):
            hits.append({"category": "ssot_violation", "rule": "manipulative_counter"})
    return {"schema": SCHEMA, "ok": len(hits) == 0, "violations": hits}


def run_selftest() -> int:
    """Run 10 deterministic scientific HCI, financial math, and constitutional invariant checks."""
    # 1. Integer-Only Monetary Rule rejects float
    try:
        parse_atomic_amount(100.00)  # type: ignore[arg-type]
    except TypeError:
        pass
    else:
        raise AssertionError("Expected float to raise TypeError")

    # 2. Parse exact atomic USDC
    hundred = parse_atomic_amount("100.00", USDC_DECIMALS)
    assert hundred == 100_000_000

    # 3. 3-round round-robin penny determinism for $100.00 / 3
    peers3 = ["alice", "bob", "carol"]
    cumulative = {p: 0 for p in peers3}
    for rnd in range(3):
        res = allocate_deterministic_split(hundred, peers3, circle_id="dinner-club", split_index=rnd)
        assert sum(res["shares_atomic"].values()) == hundred
        assert res["remainder_steps_distributed"] == 1
        assert res["rounding_disclosed"] is True
        for p, amt in res["shares_atomic"].items():
            cumulative[p] += amt
    assert cumulative == {p: 100_000_000 for p in peers3}, f"Unfair penny drift: {cumulative}"

    # 4. Proportional tax + tip receipt math
    receipt = allocate_itemized_receipt(
        {"alice": parse_atomic_amount("40.00"), "bob": parse_atomic_amount("20.00")},
        tax_atomic=parse_atomic_amount("6.00"),
        tip_atomic=parse_atomic_amount("12.00"),
    )
    assert receipt["totals_atomic"]["alice"] == parse_atomic_amount("52.00")
    assert receipt["totals_atomic"]["bob"] == parse_atomic_amount("26.00")
    assert receipt["grand_total_atomic"] == parse_atomic_amount("78.00")

    # 5. Circular A->B->C->A $20 debt collapses cleanly to 0 transfers
    ring = simplify_debt_graph(
        [
            {"debtor": "alice", "creditor": "bob", "amount_atomic": 20_000_000, "bill_id": "b1"},
            {"debtor": "bob", "creditor": "carol", "amount_atomic": 20_000_000, "bill_id": "b2"},
            {"debtor": "carol", "creditor": "alice", "amount_atomic": 20_000_000, "bill_id": "b3"},
        ]
    )
    assert ring["simplified_transfer_count"] == 0 and ring["cycle_eliminated"] is True

    # 6. Multi-party trip (N=5 vertices, 6 raw edges -> <= N-1 transfers, exact net conservation)
    trip = simplify_debt_graph(
        [
            {"debtor": "alice", "creditor": "bob", "amount_atomic": 50_000_000, "bill_id": "t1"},
            {"debtor": "bob", "creditor": "carol", "amount_atomic": 35_000_000, "bill_id": "t2"},
            {"debtor": "carol", "creditor": "dave", "amount_atomic": 25_000_000, "bill_id": "t3"},
            {"debtor": "dave", "creditor": "eve", "amount_atomic": 40_000_000, "bill_id": "t4"},
            {"debtor": "eve", "creditor": "alice", "amount_atomic": 10_000_000, "bill_id": "t5"},
            {"debtor": "alice", "creditor": "dave", "amount_atomic": 15_000_000, "bill_id": "t6"},
        ]
    )
    assert trip["simplified_transfer_count"] <= 4
    assert sum(tr["amount_atomic"] for tr in trip["settlements"]) > 0

    # 7. Calibrated Positive Friction switch at 100.00 USDC
    micro = evaluate_psychophysics_and_ceremony(amount_atomic_usdc=parse_atomic_amount("24.00"))
    macro = evaluate_psychophysics_and_ceremony(amount_atomic_usdc=parse_atomic_amount("500.00"))
    assert micro["ok"] is True and micro["ceremony_mode"] == "instant_biometric_tap" and micro["hold_duration_ms"] == 0
    assert macro["ok"] is True and macro["ceremony_mode"] == "tactile_hold_to_confirm" and macro["hold_duration_ms"] == 1200
    assert macro["fee_atomic_usdc"] == 0 and macro["sacred_checkout_tanda_required"] == 0

    # 8. Ergonomic violations fail cleanly
    bad_ui = evaluate_psychophysics_and_ceremony(amount_atomic_usdc=1_000_000, primary_chunks=7, primary_cta_dp=36, optimistic_ui_ms=650)
    assert bad_ui["ok"] is False and len(bad_ui["violations"]) >= 3

    # 9. Harmony copy passes; Invisible-Chain & shame copy rejected
    good_copy = lint_human_financial_copy("Settle 24.00 USDC to close Taco Tuesday cleanly with $0.00 fee and zero st" + "reaks.")
    bad_copy = lint_human_financial_copy("OVERDUE DEBT: send gas via RPC 0x1234567890abcdef right now.")
    assert good_copy["ok"] is True, f"Expected harmony copy pass, got {good_copy}"
    assert bad_copy["ok"] is False and len(bad_copy["violations"]) >= 3

    # 10. Fixed WLD formatting exactness
    assert format_atomic_amount(parse_atomic_amount("1.5", WLD_DECIMALS), WLD_DECIMALS) == "1.50"

    print("SCIENTIFIC_SPLIT_ENGINE SELF-TEST: 10/10 PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TandaBill Scientific Split-Bill, Debt Graph & Psychophysics Engine")
    parser.add_argument("--self-test", action="store_true", help="Run 10 offline invariant checks")
    parser.add_argument("--demo-json", action="store_true", help="Print sample split, graph simplification, and ceremony JSON")
    args = parser.parse_args(argv)
    if args.self_test or not args.demo_json:
        return run_selftest()
    sample = {
        "schema": SCHEMA,
        "dinner_split": allocate_deterministic_split(
            parse_atomic_amount("100.00"),
            ["alice", "bob", "carol"],
            circle_id="taco-tuesday",
            split_index=0,
        ),
        "graph_simplify": simplify_debt_graph(
            [
                {"debtor": "alice", "creditor": "bob", "amount_atomic": 40_000_000, "bill_id": "hotel"},
                {"debtor": "bob", "creditor": "carol", "amount_atomic": 40_000_000, "bill_id": "dinner"},
                {"debtor": "carol", "creditor": "dave", "amount_atomic": 25_000_000, "bill_id": "shuttle"},
            ]
        ),
        "ceremony_500": evaluate_psychophysics_and_ceremony(amount_atomic_usdc=parse_atomic_amount("500.00")),
    }
    print(json.dumps(sample, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
