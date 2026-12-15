#!/usr/bin/env python3
"""V1-C slice-4 staging — Chain-480 attribution backfill for bill_index.db.

Order t_9d121052 slice 4: upgrade payer/payee + block-timestamp attribution
strictly on World Chain Mainnet (chain_id 480), purge/isolate legacy-chain & synthetic
rows, idempotent backfill so max recorded_at advances past 2026-12-01.

Dry-run first (default): read-only census + verification plan, zero writes.
--apply: writes only the schema-supported attribution fields:
  * bill_index.chain_id -> 480 on receipts verified on mainnet (status=1)
  * settlement_events.recorded_at -> mainnet block timestamp of the
    settlement tx (advances max recorded_at past the 2026-12-01 freeze)
  * isolate (flag, never delete): unverified/legacy-only rows -> ingest_lane
    'quarantine_4801_*'; synthetic rows -> 'quarantine_synthetic'
payer/payee attribution is verification-reported here (receipt.from vs creator,
ERC-20 Transfer log from/to) and served computed from verified chain data at
the API layer — bill_index.db carries no payer/payee columns to write.

Idempotent: re-runs only touch rows whose attribution differs from target.
RPC identity-probed via eth_chainId == 0x1e0 before any query.
"""
import json
import os
import sqlite3
import sys
import urllib.request
from pathlib import Path

RPC = os.environ.get(
    "BILL_INDEX_480_RPC_URL", "https://worldchain-mainnet.g.alchemy.com/public"
)
DB = Path(
    os.environ.get(
        "BILL_INDEX_DB", str(Path(__file__).resolve().parents[1] / "bill_index.db")
    )
)
TRANSFER_TOPIC = (
    "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
)


def rpc(method, params):
    req = urllib.request.Request(
        RPC,
        data=json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    if "error" in d:
        raise RuntimeError(f"{method}: {d['error']}")
    return d["result"]


def hex_to_int(h):
    return int(h, 16)


def log_addr(topic):
    return "0x" + topic[-40:]


def main():
    apply_mode = "--apply" in sys.argv
    chain = rpc("eth_chainId", [])
    if chain.lower() != "0x1e0":
        print(json.dumps({"ok": False, "error": f"rpc chain_id {chain} != 0x1e0"}))
        return 1
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    bills = db.execute(
        "SELECT user_op_hash, tx_hash, bill_address, creator, token, seat_count,"
        " chain_id, status, synthetic, ingest_lane FROM bill_index"
    ).fetchall()
    plan, verified_ts = [], {}
    for row in bills:
        (uoh, tx, addr, creator, token, seats, cid, status, synth, lane) = row
        entry = {"tx": tx, "creator": creator, "chain_id": cid, "synthetic": synth}
        if synth:
            entry["action"] = "quarantine_synthetic"
            plan.append(entry)
            continue
        if not tx:
            entry["action"] = "quarantine_4801_null_tx"
            plan.append(entry)
            continue
        try:
            rec = rpc("eth_getTransactionReceipt", [tx])
        except Exception as exc:  # network/rpc fault: report, never guess
            entry["action"] = "quarantine_4801_rpc_fault"
            entry["error"] = str(exc)
            plan.append(entry)
            continue
        if rec is None:
            entry["action"] = "quarantine_4801_unverified"
            plan.append(entry)
            continue
        if rec.get("status") != "0x1":
            entry["action"] = "quarantine_4801_failed"
            plan.append(entry)
            continue
        blk = rpc("eth_getBlockByNumber", [rec["blockNumber"], False])
        ts = hex_to_int(blk["timestamp"])
        transfers = [
            l
            for l in rec.get("logs", [])
            if l.get("address", "").lower() == (token or "").lower()
            and l.get("topics")
            and l["topics"][0] == TRANSFER_TOPIC
        ]
        entry.update(
            {
                "action": "reattribute_480",
                "block": int(rec["blockNumber"], 16),
                "block_ts": ts,
                "payer_match": rec.get("from", "").lower() == (creator or "").lower(),
                "transfers": [
                    {"from": log_addr(l["topics"][1]), "to": log_addr(l["topics"][2])}
                    for l in transfers[:4]
                ],
            }
        )
        verified_ts[tx] = ts
        plan.append(entry)
    # settlement-level recorded_at plan (mainnet block ts of settlement tx)
    settlements = db.execute(
        "SELECT bill_id, settlement_id, tx_hash FROM settlements"
    ).fetchall()
    s_plan = []
    for bid, sid, stx in settlements:
        ts = verified_ts.get(stx)
        if ts is None:
            try:
                rec = rpc("eth_getTransactionReceipt", [stx])
                if rec and rec.get("status") == "0x1":
                    blk = rpc("eth_getBlockByNumber", [rec["blockNumber"], False])
                    ts = hex_to_int(blk["timestamp"])
                    verified_ts[stx] = ts
            except Exception:
                ts = None
        s_plan.append(
            {"bill_id": bid, "settlement_id": sid, "tx": stx, "recorded_at_ts": ts}
        )
    out = {
        "ok": True,
        "apply": apply_mode,
        "rpc_chain": chain,
        "bills": len(bills),
        "reattribute": sum(1 for p in plan if p["action"] == "reattribute_480"),
        "quarantine": sum(1 for p in plan if p["action"].startswith("quarantine")),
        "plan": plan,
        "settlements": s_plan,
    }
    if apply_mode:
        w = sqlite3.connect(DB, timeout=15)
        for p in plan:
            if p["action"] == "reattribute_480":
                w.execute(
                    "UPDATE bill_index SET chain_id=480 WHERE tx_hash=?", (p["tx"],)
                )
            elif p["action"] == "quarantine_synthetic":
                w.execute(
                    "UPDATE bill_index SET ingest_lane='quarantine_synthetic'"
                    " WHERE tx_hash=? AND ingest_lane NOT LIKE 'quarantine_%'",
                    (p["tx"],),
                )
            else:
                w.execute(
                    "UPDATE bill_index SET ingest_lane=? WHERE tx_hash=?"
                    " AND ingest_lane NOT LIKE 'quarantine_%'",
                    (p["action"], p["tx"]),
                )
        for s in s_plan:
            if s["recorded_at_ts"]:
                iso = datetime_iso(s["recorded_at_ts"])
                w.execute(
                    "UPDATE settlement_events SET recorded_at=? WHERE settlement_id=?"
                    " AND (recorded_at IS NULL OR recorded_at < ?)",
                    (iso, s["settlement_id"], iso),
                )
        w.execute(
            "INSERT INTO indexer_state(key, value, updated_at) VALUES(?,?,?)"
            " ON CONFLICT(key) DO UPDATE SET value=excluded.value,"
            " updated_at=excluded.updated_at",
            ("backfill_480_run", json.dumps({"apply": True, "count": out["reattribute"]}), datetime_iso(int(time.time()))),
        )
        w.commit()
        w.close()
        out["applied"] = True
    print(json.dumps(out, indent=2))
    return 0


def datetime_iso(ts):
    import datetime as _dt

    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


import time  # noqa: E402  (used only in apply-mode run stamp)

if __name__ == "__main__":
    sys.exit(main())