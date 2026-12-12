#!/usr/bin/env python3
"""Live Chain-480 Snapshot + Verified Contributions -> Phase-1 Shadow Epoch Input Adapter.

Reads Chain-480 bill snapshots (`bills`, `settlements`, optional `verifications`) and
verified `tanda-contributions/v1` entries, filters positively to canonical World Chain
mainnet settlement assets (USDC 6dp, WLD 18dp), excludes FounderExcluded, and deduplicates
prior credited receipts across epochs so Spring-4 stewardship cannot be replayed.

Python 3.12 stdlib only. Zero secrets, zero network calls.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import re
import sys
from typing import Any

_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from sim_tanda_river_v2 import INITIAL_RIVER_RESERVE, PIONEER_REF_PRICE_USD  # noqa: E402

FOUNDER_WALLET = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
CANONICAL_USDC_480 = "0x79a02482a880bce3f13e09da970dc34db4cd24d1"
CANONICAL_WLD_480 = "0x2cfc85d8e48f8eab294be644d9e25c3030863003"
CANONICAL_TOKENS_480 = frozenset({CANONICAL_USDC_480, CANONICAL_WLD_480})
VALID_ASCENT_MASK = 0x3C
MIN_RESCUE_USDC = 5.0

_ADDR_RE = re.compile(r"^0x[0-9a-f]{40}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

CONTRIB_WEIGHT_BY_CATEGORY = {
    "code-security": 1.5,
    "onchain-proof": 1.25,
    "ux-feedback": 1.0,
    "locale-community": 1.0,
}


def _norm_addr(val: Any) -> str:
    s = str(val or "").strip().lower()
    return s if _ADDR_RE.match(s) else ""


def _amount_to_usdc(raw_units: Any, token_addr: str, *, wld_usd_price: float = 1.0) -> float:
    """Compute USD principal strictly from verified raw_units and canonical token decimals."""
    if raw_units is None or isinstance(raw_units, bool):
        return 0.0
    try:
        units = float(raw_units)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(units) or units <= 0.0:
        return 0.0
    if token_addr == CANONICAL_USDC_480:
        val = units / 1_000_000.0
        return val if (math.isfinite(val) and val > 0.0) else 0.0
    if token_addr == CANONICAL_WLD_480:
        try:
            price = float(wld_usd_price)
        except (TypeError, ValueError, OverflowError):
            return 0.0
        if not math.isfinite(price) or price <= 0.0:
            return 0.0
        val = (units / 1e18) * price
        return val if (math.isfinite(val) and val > 0.0) else 0.0
    return 0.0


def build_epoch_input_from_sources(
    *,
    epoch_id: int,
    snapshot: dict[str, Any],
    contributions: dict[str, Any] | None = None,
    prior_credited_ids: set[str] | None = None,
    verified_humans: set[str] | None = None,
    prev_ledger: dict[str, Any] | None = None,
    reserve_tanda: float | None = None,
    p_twap_24h_usd: float = PIONEER_REF_PRICE_USD,
    wld_usd_price: float = 1.0,
) -> tuple[dict[str, Any], list[str]]:
    """Build deterministic Shadow Epoch input + newly credited dedupe IDs."""
    if reserve_tanda is not None:
        effective_reserve = float(reserve_tanda)
    elif prev_ledger is not None and "reserve_after_tanda" in prev_ledger:
        effective_reserve = float(prev_ledger["reserve_after_tanda"])
    else:
        effective_reserve = float(INITIAL_RIVER_RESERVE)
    if not math.isfinite(effective_reserve) or effective_reserve < 0.0:
        raise ValueError(f"Invalid reserve_tanda: {effective_reserve!r}")
    effective_twap = float(p_twap_24h_usd)
    if not math.isfinite(effective_twap) or effective_twap <= 0.0:
        raise ValueError(f"Invalid p_twap_24h_usd: {effective_twap!r}")

    seen_prior = {str(x).strip().lower() for x in (prior_credited_ids or set()) if str(x).strip()}
    newly_credited: list[str] = []

    prior_bitmaps: dict[str, int] = {}
    if prev_ledger is not None:
        for raw_w, bm_val in (prev_ledger.get("ascent_bitmaps") or {}).items():
            nw = _norm_addr(raw_w)
            if nw and nw != FOUNDER_WALLET:
                prior_bitmaps[nw] = prior_bitmaps.get(nw, 0) | (int(bm_val) & VALID_ASCENT_MASK)
        for leaf in prev_ledger.get("verified_leaves", []):
            if not isinstance(leaf, dict):
                continue
            nw = _norm_addr(leaf.get("entity_id"))
            if nw and nw != FOUNDER_WALLET:
                prior_bitmaps[nw] = prior_bitmaps.get(nw, 0) | (
                    int(leaf.get("ascent_bitmap_after", 0)) & VALID_ASCENT_MASK
                )

    poh_set = {_norm_addr(a) for a in (verified_humans or set()) if _norm_addr(a)}
    for v in snapshot.get("verifications", []):
        if isinstance(v, dict) and v.get("verified_at"):
            w = _norm_addr(v.get("wallet_address") or v.get("address"))
            if w:
                poh_set.add(w)
    for w in snapshot.get("verified_wallets", []):
        nw = _norm_addr(w)
        if nw:
            poh_set.add(nw)

    settlements_by_bill: dict[str, dict[str, Any]] = {}
    for s in snapshot.get("settlements", []):
        if not isinstance(s, dict):
            continue
        bid = _norm_addr(s.get("bill_id") or s.get("bill_address"))
        if bid:
            settlements_by_bill[bid] = s

    participants: dict[str, dict[str, Any]] = {}
    directed_flows: list[dict[str, Any]] = []
    stewardship_actions: list[dict[str, Any]] = []
    settled_counts: dict[str, int] = collections.Counter()
    peer_sets: dict[str, set[str]] = collections.defaultdict(set)

    def _ensure_participant(addr: str, role_override: str | None = None, *, active: bool = True) -> None:
        if not addr or addr == FOUNDER_WALLET:
            return
        if addr not in participants:
            role_class = role_override or ("verified_human" if addr in poh_set else "bistander")
            participants[addr] = {
                "role_class": role_class,
                "band": 1,
                "hbs_score": 24.0 if role_class == "verified_human" else 18.0,
                "ascent_bitmap": prior_bitmaps.get(addr, 0),
                "active_this_epoch": bool(active),
            }
        elif active:
            participants[addr]["active_this_epoch"] = True

    for bill in snapshot.get("bills", []):
        if not isinstance(bill, dict):
            continue
        bill_addr = _norm_addr(bill.get("bill_address") or bill.get("bill_id"))
        token_addr = _norm_addr(bill.get("token"))
        if not bill_addr or token_addr not in CANONICAL_TOKENS_480:
            # Positively filter to canonical Chain-480 USDC / WLD bills only.
            continue

        s_row = settlements_by_bill.get(bill_addr, {})
        status = str(bill.get("status") or "").strip().lower()
        is_refunded = bool(s_row.get("refunded")) or status == "refunded"
        is_settled = (not is_refunded) and (
            status in ("executed", "settled") or bool(s_row.get("settled_at")) or bool(bill.get("settled_at"))
        )

        creator = _norm_addr(bill.get("creator"))
        legs = bill.get("legs") or []
        seat_holders: list[str] = []
        payers: list[str] = []
        for leg in legs:
            if not isinstance(leg, dict):
                continue
            who = _norm_addr(leg.get("who"))
            if not who or who == FOUNDER_WALLET:
                continue
            what = str(leg.get("what") or "").strip().lower()
            if what.startswith("seat"):
                seat_holders.append(who)
            elif what in ("funded", "paid", "payer", "created") or leg.get("amount_units"):
                payers.append(who)
        if not payers and creator and creator != FOUNDER_WALLET:
            payers = [creator]

        recipients = [w for w in seat_holders if w not in set(payers)]
        if not recipients and len(seat_holders) >= 2:
            recipients = [w for w in seat_holders if w != (payers[0] if payers else "")]
        if not recipients:
            cp = _norm_addr(bill.get("counterparty"))
            if cp and cp != FOUNDER_WALLET:
                recipients = [cp]

        if is_settled:
            dedupe_key = f"bill:{bill_addr}"
            if dedupe_key in seen_prior:
                continue
            raw_amt = (
                s_row.get("total_amount")
                or bill.get("settled_units")
                or bill.get("amount_units")
            )
            usdc_total = _amount_to_usdc(
                raw_amt,
                token_addr,
                wld_usd_price=wld_usd_price,
            )
            if usdc_total <= 0.0 or not payers or not recipients:
                continue
            per_edge = usdc_total / float(len(payers) * len(recipients))
            for src in payers:
                if src == FOUNDER_WALLET:
                    continue
                _ensure_participant(src)
                for dst in recipients:
                    if not dst or dst == src or dst == FOUNDER_WALLET:
                        continue
                    _ensure_participant(dst)
                    directed_flows.append({
                        "bill": bill_addr,
                        "from": src,
                        "to": dst,
                        "usdc": round(per_edge, 6),
                        "tx_count": 1,
                    })
                    settled_counts[src] += 1
                    settled_counts[dst] += 1
                    peer_sets[src].add(dst)
                    peer_sets[dst].add(src)
            seen_prior.add(dedupe_key)
            newly_credited.append(dedupe_key)
        elif is_refunded:
            rescuer = _norm_addr(bill.get("rescuer") or s_row.get("rescuer"))
            raw_rescue_amt = (
                s_row.get("total_amount")
                or bill.get("refunded_units")
                or bill.get("escrow_units")
                or bill.get("amount_units")
            )
            usdc_total = _amount_to_usdc(
                raw_rescue_amt,
                token_addr,
                wld_usd_price=wld_usd_price,
            )
            dedupe_key = f"rescue:{bill_addr}"
            if (
                rescuer
                and rescuer != FOUNDER_WALLET
                and rescuer != creator
                and usdc_total >= MIN_RESCUE_USDC
                and dedupe_key not in seen_prior
            ):
                _ensure_participant(rescuer)
                stewardship_actions.append({
                    "kind": "refundExpired_72h_rescue",
                    "bill": bill_addr,
                    "entity_id": rescuer,
                    "weight": 1.0,
                })
                seen_prior.add(dedupe_key)
                newly_credited.append(dedupe_key)

    if contributions and contributions.get("schema") == "tanda-contributions/v1":
        for entry in contributions.get("contributions", []):
            if not isinstance(entry, dict) or entry.get("status") != "verified":
                continue
            wallet = _norm_addr(entry.get("wallet"))
            ev_hash = str(entry.get("evidence_sha256") or "").strip().lower()
            if not wallet or wallet == FOUNDER_WALLET or not _HEX64_RE.match(ev_hash):
                continue
            dedupe_key = f"contrib:{ev_hash}"
            if dedupe_key in seen_prior:
                continue
            cat = str(entry.get("category") or "ux-feedback").strip()
            weight = CONTRIB_WEIGHT_BY_CATEGORY.get(cat, 1.0)
            _ensure_participant(wallet)
            stewardship_actions.append({
                "kind": f"contribution:{cat}",
                "evidence_sha256": ev_hash,
                "entity_id": wallet,
                "weight": weight,
            })
            seen_prior.add(dedupe_key)
            newly_credited.append(dedupe_key)

    carryover_trickles: list[dict[str, Any]] = []
    ascent_fifo_queue: list[dict[str, Any]] = []
    carryover_provisional_holds: list[dict[str, Any]] = []
    if prev_ledger is not None:
        for tr in prev_ledger.get("carryover_trickles", []):
            if isinstance(tr, dict) and _norm_addr(tr.get("entity_id")) not in ("", FOUNDER_WALLET):
                carryover_trickles.append({
                    "entity_id": _norm_addr(tr["entity_id"]),
                    "due_epoch": int(tr["due_epoch"]),
                    "amount_tanda": float(tr["amount_tanda"]),
                })
        for q in prev_ledger.get("ascent_fifo_queue", []):
            if isinstance(q, dict) and _norm_addr(q.get("entity_id")) not in ("", FOUNDER_WALLET):
                qeid = _norm_addr(q["entity_id"])
                _ensure_participant(qeid, active=False)
                ascent_fifo_queue.append({
                    "entity_id": qeid,
                    "band": int(q["band"]),
                })
        for h in prev_ledger.get("provisional_bistander_holds", []):
            if isinstance(h, dict) and _norm_addr(h.get("entity_id")) not in ("", FOUNDER_WALLET):
                heid = _norm_addr(h["entity_id"])
                _ensure_participant(heid, active=False)
                carryover_provisional_holds.append({
                    "entity_id": heid,
                    "provisional_units": str(h["provisional_units"]),
                })

    # Derive canonical 3/10/25/60 TandaHBS bands for observed participants
    for eid, meta in participants.items():
        c_bills = settled_counts.get(eid, 0)
        c_peers = len(peer_sets.get(eid, set()))
        if c_bills >= 60 and c_peers >= 15:
            meta["band"] = 5
        elif c_bills >= 25 and c_peers >= 8:
            meta["band"] = 4
        elif c_bills >= 10 and c_peers >= 4:
            meta["band"] = 3
        elif c_bills >= 3 and c_peers >= 2:
            meta["band"] = 2
        else:
            meta["band"] = 1
        if (
            meta["role_class"] == "verified_human"
            and meta["band"] >= 2
            and not (meta["ascent_bitmap"] & (1 << meta["band"]))
        ):
            meta["requested_ascent_band"] = meta["band"]

    epoch_input: dict[str, Any] = {
        "epoch_id": int(epoch_id),
        "reserve_tanda": effective_reserve,
        "p_twap_24h_usd": effective_twap,
        "participants": participants,
        "directed_flows_4wk": directed_flows,
        "stewardship_actions": stewardship_actions,
    }
    if carryover_trickles:
        epoch_input["carryover_trickles"] = carryover_trickles
    if ascent_fifo_queue:
        epoch_input["ascent_fifo_queue"] = ascent_fifo_queue
    if carryover_provisional_holds:
        epoch_input["carryover_provisional_holds"] = carryover_provisional_holds
    return epoch_input, newly_credited


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Phase-1 Shadow Epoch input from Chain-480 snapshot & contributions")
    parser.add_argument("--epoch", type=int, required=True, help="Target epoch ID")
    parser.add_argument("--snapshot", type=pathlib.Path, required=True, help="Path to bill_snapshot.json")
    parser.add_argument("--contributions", type=pathlib.Path, help="Optional tanda-contributions/v1 JSON")
    parser.add_argument("--prev-ledger", type=pathlib.Path, help="Optional previous epoch ledger JSON for reserve/bitmap/trickle carryover")
    parser.add_argument("--prior-ids", type=pathlib.Path, help="Optional JSON list of already-credited dedupe IDs")
    parser.add_argument("--prior-ids-out", type=pathlib.Path, help="Optional output path for merged prior+newly credited dedupe IDs")
    parser.add_argument("--wld-usd-price", type=float, default=1.0, help="Verified WLD/USD price for 18-decimal WLD bills")
    parser.add_argument("--p-twap-24h-usd", type=float, default=PIONEER_REF_PRICE_USD, help="24h $TANDA TWAP in USD")
    parser.add_argument("--out", type=pathlib.Path, help="Optional output path for epoch_input JSON")
    args = parser.parse_args(argv)

    snap = json.loads(args.snapshot.read_text(encoding="utf-8"))
    contrib = json.loads(args.contributions.read_text(encoding="utf-8")) if args.contributions else None
    prev_ledger = json.loads(args.prev_ledger.read_text(encoding="utf-8")) if args.prev_ledger else None
    prior = set(json.loads(args.prior_ids.read_text(encoding="utf-8"))) if args.prior_ids else set()

    epoch_input, credited = build_epoch_input_from_sources(
        epoch_id=args.epoch,
        snapshot=snap,
        contributions=contrib,
        prior_credited_ids=prior,
        prev_ledger=prev_ledger,
        p_twap_24h_usd=args.p_twap_24h_usd,
        wld_usd_price=args.wld_usd_price,
    )
    if args.prior_ids_out:
        merged_ids = sorted({str(x).strip().lower() for x in prior if str(x).strip()} | set(credited))
        args.prior_ids_out.parent.mkdir(parents=True, exist_ok=True)
        args.prior_ids_out.write_text(json.dumps(merged_ids, indent=2) + "\n", encoding="utf-8")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(epoch_input, indent=2) + "\n", encoding="utf-8")
    else:
        print(json.dumps({"epoch_input": epoch_input, "newly_credited_ids": credited}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
