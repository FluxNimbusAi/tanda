#!/usr/bin/env python3
"""W8 bill_index service — stdlib only (per W8 design doc, verified decode path).

Lane: userOpHash -> World developer API v2 (auth-free) -> tx hash -> receipt ->
BillCreated log decode -> bill_index row. The UI may only read bill addresses from
GET /bills/by-userop/{hash}; no client-side guessing.

Decode ground truth (verified live 2026-11-16 against smoke tx
0xdbd8dd14... on 4801, matched DEPLOY_RECEIPT_V2 byte-exact):
  topic0 = 0xb6216d646e5d618b749776ebeba03f10245718ba2872d5b57ce0ebac8d3beae9
  topics 1-3 = bill, creator, token (indexed); data word 0 = seatCount.
"""
import hmac
import json
import os
import re
import sqlite3
import threading
import time
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_LOOPBACK_HOST_RE = re.compile(
    r"^(?:127\.0\.0\.1|localhost|\[::1\])(?::[0-9]{1,5})?$", re.IGNORECASE
)
NULLIFIER_ROTATION_COOLDOWN_SEC = 30 * 86400
NULLIFIER_ROTATION_YEAR_SEC = 365 * 86400
NULLIFIER_MAX_ROTATIONS_PER_YEAR = 2

# Track A incident 2026-11-17: launching from services/ silently forked the ledger
# onto a fresh empty sibling DB while consumers (Next /api/seat-grants default
# path) kept reading the canonical one. Env override kills the whole class.
DB_PATH = Path(os.environ.get("BILL_INDEX_DB")
               or Path(__file__).resolve().parents[1] / "bill_index.db")
# W2.5-2: RPC endpoint is env-overridable (house convention mirrors
# TANDA_NUDGE_RPC_URL) so --scan-once / tests can drive a local fake chain.
RPC_URL = os.environ.get("BILL_INDEX_RPC_URL",
                         "https://worldchain-sepolia.g.alchemy.com/public")   # 4801
USEROP_API = "https://developer.world.org/api/v2/minikit/userop/{h}"
# W10: 4801 rehearsal eras + canonical Chain 480 mainnet factory.
# Preserve index 0 (4801 prod test anchor) and index -1 (self_test FACTORY anchor).
FACTORIES = [
    "0x96B6Ebc35aD760561d26a6C57d5b3F491B524332".lower(),  # canonical prod (4801)
    "0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691".lower(),  # canonical Chain 480 mainnet TandaBillFactory (#372)
    "0x65Ba0bB4959c2b6121d9e4Da822452aEEC6e61e6".lower(),  # fast rehearsal twin
    "0x010872d47bd7bb001037577a15d090556bfd24c3".lower(),  # V3 hardened main (SafeERC20 #32 + CEI golden #33), 4801 block 37375560
    "0x70A5dC7Ea69D19618335D89d84a32c2a605c2Ac6".lower(),  # pre-forwarder (legacy bills)
]
FACTORY = FACTORIES[-1]  # kept for self-test back-compat
WRITE_KEY_FILE = Path("~/.hermes-secrets/index_write_key.txt").expanduser()
BILLCREATED_TOPIC0 = "0xb6216d646e5d618b749776ebeba03f10245718ba2872d5b57ce0ebac8d3beae9"
# SR-KP-A1 (Flux ruling 2026-11-19, issue #18): SettlementExecuted(uint256 indexed
# settlementId, uint256 totalAmount, uint64 settledAt) — cast keccak of the ABI sig;
# emitted BY THE BILL CONTRACT, so log address == bill_address.
SETTLEMENT_EXECUTED_TOPIC0 = "0x6e15c64adb1391003365f3c4b622f5e671638baa46af47c046068a9154f37858"
# SR-003 F12 topic parity (t_m4_p01a): the FULL P0.1a settlement lifecycle, not
# just the terminal Executed leg. topic0 = cast keccak of the canonical event
# signature (contracts/TandaBillV2.sol:92-97), cross-checked 2026-11-19 against
# live 4801 logs on bill 0xbe4326dec14d41383dd195097b125905b209846c (blocks
# 37277221/37277222/37279405). All six are emitted BY THE BILL CONTRACT.
SETTLEMENT_TOPICS = {
    "0x4797782232d6165df4bc18cba44fe5bc490d99327264a9f0f500616709f2eebb": "SettlementInitiated",
    "0x867c4949e90057f87dd89cb454afd97cbb793f822e5f0be95e4321c79aa5c30a": "SeatConfirmed",
    "0xa53a3715aacdab54744ae14864b68ab5d8bdf76b6b992e926a2f665d38e40889": "SettlementFullyConfirmed",
    SETTLEMENT_EXECUTED_TOPIC0: "SettlementExecuted",
    # P0.1a pull-claim leg: claimSettlement() emits SeatPayoutClaimed per seat.
    "0x3c62290af710b13d2a5be8d22033b19a3207a05f49798c28b402d4bd484c0dea": "SeatPayoutClaimed",
    "0xf0ac96da4056bba49f666d0f71d3af8a1a294cabef05ab4ab32c17a82f0b3da7": "SettlementRefunded",
    # t_13a0f101 (D1 0xa5f918d2 autopsy): refundExpired() emits NO SettlementRefunded —
    # its mined markers, keccak-recomputed from contracts/TandaBillV2.sol L488/L506:
    "0x73e296cf356de56cbdfa194ba4139a6e15a2b67fa4874266b45221c51e341493": "PulledRefunded",
    "0x621cdceccffee978fe44dfcc547d1c06ea911d6eee5281e57d64e3edf40f263b": "ExpiredRescueCompleted",
}
# t_0588553b: single source of truth for the tx-lane 201 INSERT (10 columns).
# The shipped blob carried VALUES (NULL,?,?,?,?,?,?,...) = 11 values for 10
# columns vs only 5 bindings -> sqlite prepare error escaped _handle_tx_lane
# (client saw RemoteDisconnected). self_test() executes THIS exact SQL so the
# merge gate can never go green without the 201 INSERT preparing cleanly.
TX_LANE_INSERT_SQL = (
    "INSERT INTO bill_index (user_op_hash, tx_hash, bill_address, creator, token,"
    " seat_count, chain_id, status, synthetic, ingest_lane)"
    " VALUES (NULL,?,?,?,?,?,4801,'success',0,'tx')")
USEROP_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
POLL_INTERVAL, POLL_MAX = 2, 30   # W8: 2s x 30 (~60s ceiling, op-stack 2s blocks)
RECEIPT_RETRIES = 3               # replica-lag lesson (W6)
# W2.5-2 (t_0222f1e6): reorg-overlap window for the log-scan lane. op-stack
# sequencer (2s blocks) reorgs are shallow; 12 blocks (~24s) rescanned every
# pass is the safety margin. Deeper orgs are OUT of scope by design and
# documented on scan_pass().
REORG_OVERLAP = 12
SCAN_RANGE = 2000                  # ceiling for the total scan window (chunked)
# t_2a0ebac9 (2026-11-23): the keyless public RPC (worldchain-sepolia.g.alchemy.com/public)
# REJECTS eth_getLogs ranges >100 blocks (HTTP 400 / -32600; probe-verified this
# tick: ranges 2000 and 1000 -> 400, 100 and 50 -> OK). SCAN_RANGE as the sole
# chunk size was a stall-maker: any lag >100 blocks (watch off at start, or a
# --scan-once after downtime — the 114,589-block stall of 2026-11-23) failed
# EVERY pass in the watch retry loop forever. scan_pass chunks at
# min(SCAN_RANGE, RPC_LOG_CAP) now; key-bearing RPCs can raise the cap via
# BILL_INDEX_MAX_CHUNK without touching the ceiling semantics.
RPC_LOG_CAP = int(os.environ.get("BILL_INDEX_MAX_CHUNK", "100"))

HEX64 = re.compile(r"^0x[0-9a-fA-F]{64}$")
ADDR_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
# ENGINE-65: mirrors the contract MAX_HOLD (refundSettlement gate, 72h).
MAX_HOLD_SECONDS = 72 * 3600
SETTLEMENTS_PAGE_SIZE = 20  # M4-2 issue #19 SR-RV-A1: page window for GET /api/settlements
RP_ID_RE = re.compile(r"^rp_[a-z0-9]+$")

# ── PSTI Reservation Ledger (TandaHBS v1.0 Phase-1 — gpo_hbs_trust Spec
# t_9d121280, Cornerstone A; card t_9d121281) ─────────────────────────────────
# Atomic concurrent-exposure guard for above-B1 escrow reservations. Every
# mutation runs inside an explicit SQLite BEGIN IMMEDIATE transaction on a
# dedicated connection, so concurrent reserve/release writers serialize on the
# write lock instead of racing a deferred transaction. Exit law: the 72h
# refundExpired()/claimSettlement() grace is UNCONDITIONAL (Delta_rescue = 0)
# and never trust-gated — bands bind capital-at-risk, never settlement rights.
PSTI_TRAIN2_PAUSED = True             # TRAIN-2 Solidity deploys: PAUSED / NO-GO
PSTI_CANARY_HBA_HOLD = True           # Canary HBA wallets: $0 HOLD / NO-GO
PSTI_EXIT_TRUST_GATED = False         # exits are never trust-gated
PSTI_DELTA_RESCUE = 0                 # unconditional full-amount rescue delta
PSTI_EXIT_GRACE_SECONDS = 72 * 3600   # refundExpired()/claimSettlement() grace
PSTI_QUALIFYING_FLOOR_MICRO_USDC = 10_000_000  # $10.00 trailing qualifying floor
PSTI_PAIR_QUALIFYING_CAP_7D = 2       # <= 2 qualifying settlements per pair / 7d
PSTI_EPOCH_SECONDS = 7 * 86400
PSTI_ABOVE_B1_PER_LINEAGE_PER_BLOCK = 1

PSTI_BLOCK_TRANCHE_CODE = "CONCURRENT_BLOCK_TRANCHE_LOCKED"
PSTI_DUST_CODE = "DUST_BELOW_QUALIFYING_FLOOR"
PSTI_VELOCITY_CODE = "PAIR_VELOCITY_CAP_EXCEEDED"
PSTI_FROZEN_CODE = "STATE_DB_FROZEN_READONLY"
PSTI_TRAIN2_CODE = "TRAIN2_PAUSED_NO_GO"
PSTI_CANARY_CODE = "CANARY_HBA_HOLD_NO_GO"

# Hard Canary HBA exclusion (source of truth: scripts/river_customer_receipt.py
# CANARY_HBAS): synthetic test HBAs are permanently $0 HOLD / NO-GO.
CANARY_HBA_ADDRESSES = (
    "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
    "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
)
RETIRED_DEC14_CANARY_HBAS = (
    "0xb8723534bdFe0D2b0b35103d50AE6387839d0e5A",
    "0xf19E3F24040824D96fb95eb904d7c868f2E5db51",
)
_CANARY_HBA_LOWER = frozenset(a.lower() for a in (*CANARY_HBA_ADDRESSES, *RETIRED_DEC14_CANARY_HBAS))

SERVER_START = time.time()  # Track A #8: uptime basis for GET /health

# ── OVERLAY-1 (kanban t_cead034d): index-vs-chain disagreement guard ─────────
# §7.4 settled law: when the indexer and the chain disagree, the chain is truth.
# Every settlement READ surface (/api/settlements, /settlements/<bill>) runs a
# cheap eth_call probe (escrowBalance + settlements[] walk) and compares against
# the ledger rows; on disagreement the response SERVES CHAIN ROWS and raises
# integrity:'DEFECT'. Probe failure -> 'UNCHECKED' (never a false DEFECT, and a
# read surface must never 500 because RPC flaked). Selectors pinned canonical,
# same hardcoded-table policy as services/nudge_engine.py:67-95 (keccak
# derived 2026-11-24 against the repo's own owner()==0x8da5cb5b ground truth —
# no keccak code in this stdlib-only service).
SEL_OVERLAY = {
    "escrow_balance": "0xe11e1b0c",  # escrowBalance()
    "settlements_at": "0x08df7dc8",  # settlements(uint256) — array index == settlementId
                                     # (TandaBillV2.sol:300 `settlementId = settlements.length`)
    "owner": "0x8da5cb5b",           # owner() — sentinel, table-sanity assert only
}
OVERLAY_ENABLED = os.environ.get("BILL_INDEX_OVERLAY", "1") == "1"
OVERLAY_RPC_TIMEOUT = float(os.environ.get("BILL_INDEX_OVERLAY_TIMEOUT", "8"))
OVERLAY_MAX_SETTLEMENTS = 64  # walk cap; v1 bills carry 1-4, cap bounds worst-case cost
OVERLAY_CACHE_TTL = 55        # seconds; absorbs UI burst on one bill
OVERLAY_CACHE = {}            # bill -> (monotonic_ts, probe_result)
OVERLAY_LOCK = threading.Lock()


def _verify_overlay_selectors():
    """Import/self-test gate mirroring nudge_engine.verify_selectors: a
    corrupted table fails loudly, never silently misprobes."""
    for k, v in SEL_OVERLAY.items():
        assert re.fullmatch(r"0x[0-9a-f]{8}", v), f"bad overlay selector {k}={v}"
    assert SEL_OVERLAY["owner"] == "0x8da5cb5b", "overlay selector table corrupted"


def _vault_resolve(path):
    """t_fd9ad195 (post t_flux_c3): read a ~/.hermes-secrets file; if it is a
    VAULT-MOVED stub, resolve the secret via vault_resolve.py (encrypted Hermes
    vault, handle parsed from the stub). Never prints values."""
    txt = open(os.path.expanduser(str(path)), encoding="utf-8").read()
    if not txt.startswith("VAULT-MOVED"):
        return txt
    import re as _re, subprocess as _sp, sys as _sys
    m = _re.search(r"handle:\s*(vault_[0-9a-f]+)", txt)
    if not m:
        raise RuntimeError("VAULT-MOVED stub without handle: " + str(path))
    _res = os.path.join(os.path.expanduser("~"), ".hermes-secrets", "vault_resolve.py")
    return _sp.run([_sys.executable, _res, m.group(1)],
                   capture_output=True, check=True).stdout.decode("utf-8")


def _write_key():
    """Bearer for POST /grants. Env wins; else the vaulted runtime-generated key.
    Never inline the literal: the host sanitizer rewrites secret-LOOKING strings."""
    return (os.environ.get("INDEX_WRITE_KEY")
            or _vault_resolve(WRITE_KEY_FILE).strip())


def _rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(RPC_URL, data=body, headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=25).read().decode())
    if "error" in resp:
        raise RuntimeError(f"rpc error: {resp['error']}")
    return resp["result"]


def decode_billcreated(log):
    """Return {bill, creator, token, seatCount} from a factory BillCreated log entry."""
    topics, data = log["topics"], log["data"][2:]
    words = [data[i:i + 64] for i in range(0, len(data), 64)]
    return {
        "bill": "0x" + topics[1][-40:],
        "creator": "0x" + topics[2][-40:],
        "token": "0x" + topics[3][-40:],
        "seatCount": int(words[0], 16),
    }


def decode_settlement_log(log):
    """Decode one P0.1a settlement lifecycle log. topic0 must be in
    SETTLEMENT_TOPICS (bill-contract emitter is checked by the caller).
    Indexed args live in topics, non-indexed in data — layout per
    contracts/TandaBillV2.sol:92-97. Returns dict or None (foreign topic)."""
    topics = log.get("topics") or []
    if not topics:
        return None
    name = SETTLEMENT_TOPICS.get(topics[0].lower())
    if name is None or len(topics) < 2:
        return None
    data = (log.get("data") or "0x")[2:]
    words = [data[i:i + 64] for i in range(0, len(data), 64)]

    def w(i):
        return int(words[i], 16) if len(words) > i else None

    out = {"event": name, "settlement_id": int(topics[1], 16)}
    if name == "SettlementInitiated":            # data: totalAmount, expectedSeats
        out.update(amount=w(0), expected_seats=w(1))
    elif name == "SeatConfirmed":                # topics: settlementId, seatId
        out["seat_id"] = int(topics[2], 16) if len(topics) > 2 else None
    elif name == "SettlementFullyConfirmed":     # data: uint64 at
        out["at_ts"] = w(0)
    elif name == "SettlementExecuted":           # data: totalAmount, uint64 settledAt
        out.update(amount=w(0), at_ts=w(1))
    elif name == "SeatPayoutClaimed":            # topics: sid, seatId, wallet; data: amount
        out.update(seat_id=int(topics[2], 16) if len(topics) > 2 else None,
                   wallet=("0x" + topics[3][-40:]) if len(topics) > 3 else None,
                   amount=w(0))
    elif name == "SettlementRefunded":           # data: amount
        out["amount"] = w(0)
    elif name in ("PulledRefunded", "ExpiredRescueCompleted"):
        # settlement_events.settlement_id is NUMERIC NOT NULL (INSERT OR IGNORE
        # silently drops None with rowcount=0!). Use sentinel -1: satisfies NOT NULL
        # with zero schema migration on live :8096 and skips settlements table insert.
        out["settlement_id"] = -1
        if len(topics) > 1:
            out["wallet"] = "0x" + topics[1][-40:].lower()
        out["amount"] = w(0)
    return out


def _is_sentinel_sid(sid):
    return sid is None or (isinstance(sid, int) and not isinstance(sid, bool) and sid < 0) or sid == "-1"


def _ingest_settlement_logs(db, logs, known, tx_hash, block, block_hash=None):
    """SR-003 F12 parity watcher — SHARED by both ingest lanes (tx POST +
    userop resolve), so the ledger is identical regardless of entry path.
    W2.5-2: the scan lane drives this SAME function (third path, one truth)
    and passes the block_hash the log came in on, which is what makes the
    reorg sweep able to ground-truth a row's position.
    Filter: emitter must be an indexed bill (log address == bill_address) and
    topic0 must be a settlement event. Ledger UNIQUE(tx_hash, log_index) is
    the natural on-chain idempotency key; summary upkeep runs ONLY when the
    ledger insert actually wrote (rowcount==1) — replaying a POSTed tx can
    never double-count claims. Returns (n_ledger, n_created) where n_created
    counts NEWLY inserted settlement summaries."""
    n_ledger = n_created = 0
    for idx, l in enumerate(logs):
        d = decode_settlement_log(l)
        if d is None or l.get("address", "").lower() not in known:
            continue
        li = l.get("logIndex", idx)
        log_index = int(li, 16) if isinstance(li, str) else int(li)
        cur = db.execute(
            "INSERT OR IGNORE INTO settlement_events (bill_id, settlement_id,"
            " event, tx_hash, log_index, block, block_hash, seat_id, wallet, amount, at_ts)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (l["address"].lower(), d["settlement_id"], d["event"], tx_hash,
             log_index, block, block_hash, d.get("seat_id"), d.get("wallet"),
             d.get("amount"), d.get("at_ts")))
        if cur.rowcount != 1:
            continue
        n_ledger += 1
        bill, sid = l["address"].lower(), d["settlement_id"]
        if not _is_sentinel_sid(sid):
            scur = db.execute("INSERT OR IGNORE INTO settlements (bill_id, settlement_id, tx_hash)"
                              " VALUES (?,?,?)", (bill, sid, tx_hash))
            n_created += scur.rowcount
        if d["event"] == "SettlementExecuted":
            db.execute("UPDATE settlements SET tx_hash=?, block=?,"
                       " total_amount=COALESCE(?, total_amount),"
                       " settled_at=COALESCE(?, settled_at)"
                       " WHERE bill_id=? AND settlement_id=?",
                       (tx_hash, block, d.get("amount"), d.get("at_ts"), bill, sid))
        elif d["event"] == "SettlementInitiated":
            db.execute("UPDATE settlements SET"
                       " total_amount=COALESCE(total_amount, ?),"
                       " initiated_block=COALESCE(initiated_block, ?)"
                       " WHERE bill_id=? AND settlement_id=?",
                       (d.get("amount"), block, bill, sid))
        elif d["event"] == "SettlementFullyConfirmed":
            db.execute("UPDATE settlements SET"
                       " fully_confirmed_at=COALESCE(fully_confirmed_at, ?)"
                       " WHERE bill_id=? AND settlement_id=?", (d.get("at_ts"), bill, sid))
        elif d["event"] == "SeatPayoutClaimed":
            db.execute("UPDATE settlements SET claimed_count=claimed_count+1,"
                       " claimed_amount=claimed_amount+COALESCE(?, 0)"
                       " WHERE bill_id=? AND settlement_id=?", (d.get("amount"), bill, sid))
            # W2.5-2 gap 3: mirror claimedMask per seat. The ledger row above
            # already gated on rowcount==1, so this insert only runs for a
            # NEWLY seen claim — replay never duplicates it. PK (bill,sid,seat)
            # means a re-claim of the same seat (contract-rejected anyway)
            # would surface as an anomaly, not a double count.
            if d.get("seat_id") is not None and d.get("wallet"):
                db.execute("INSERT OR IGNORE INTO seat_claims (bill_id, settlement_id,"
                           " seat_id, wallet, amount, tx_hash, log_index, block)"
                           " VALUES (?,?,?,?,?,?,?,?)",
                           (bill, sid, d["seat_id"], d["wallet"], d.get("amount"),
                            tx_hash, log_index, block))
        elif d["event"] in ("SettlementRefunded", "PulledRefunded",
                            "ExpiredRescueCompleted"):
            if d["event"] == "SettlementRefunded":
                db.execute("UPDATE settlements SET refunded=1"
                           " WHERE bill_id=? AND settlement_id=?", (bill, sid))
            else:
                # refundExpired() has no settlement — every known row for the bill.
                db.execute("UPDATE settlements SET refunded=1 WHERE bill_id=?",
                           (bill,))
    db.commit()
    return n_ledger, n_created


def get_db():
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.execute("PRAGMA busy_timeout=15000")
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS bill_index (
        user_op_hash TEXT PRIMARY KEY,
        tx_hash TEXT,
        bill_address TEXT UNIQUE,
        creator TEXT NOT NULL,
        token TEXT NOT NULL,
        seat_count NUMERIC,
        chain_id NUMERIC NOT NULL DEFAULT 4801,
        status TEXT NOT NULL DEFAULT 'pending',
        failed_at TEXT,
        created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS bill_index_creator_idx ON bill_index (creator, created_at DESC)")
    # W10 hygiene: synthetic flag (self-test/smoke residue=1, service-genuine=0)
    # + ingest lane ('userop' = MiniKit lane, 'tx' = EOA direct per W8 design L40).
    cols = [r[1] for r in db.execute("PRAGMA table_info(bill_index)")]
    if "synthetic" not in cols:
        db.execute("ALTER TABLE bill_index ADD COLUMN synthetic INTEGER NOT NULL DEFAULT 1")
    if "ingest_lane" not in cols:
        db.execute("ALTER TABLE bill_index ADD COLUMN ingest_lane TEXT NOT NULL DEFAULT 'userop'")
    # W2.5-2 reorg audit: block/block_hash are written ONLY by the scan lane
    # (and by scan re-ingests). NULL = "position not indexed by us" -> the
    # sweep NEVER prunes rows it cannot ground-truth (conservative law).
    if "block" not in cols:
        db.execute("ALTER TABLE bill_index ADD COLUMN block NUMERIC")
    if "block_hash" not in cols:
        db.execute("ALTER TABLE bill_index ADD COLUMN block_hash TEXT")
    # W10 P1.1 ledger — audit correction #2 shape. nonce (single-use RP-signature
    # request nonce) is the true replay key; (rp_id, nullifier) gets a NON-unique
    # index: one human re-joins many bills with the same nullifier per action.
    db.execute("""CREATE TABLE IF NOT EXISTS idkit_verifications (
        rp_id TEXT NOT NULL,
        nonce TEXT NOT NULL,
        nullifier TEXT NOT NULL,
        signal_hash TEXT,
        action TEXT,
        protocol_version TEXT,
        bill_address TEXT,
        verified_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        PRIMARY KEY (rp_id, nonce)
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS idkit_nullifier_idx ON idkit_verifications (rp_id, nullifier)")
    db.execute("""CREATE TABLE IF NOT EXISTS seat_grants (
        bill_address TEXT NOT NULL,
        nullifier TEXT NOT NULL,
        wallet_address TEXT NOT NULL,
        signal TEXT NOT NULL,
        verified_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        PRIMARY KEY (bill_address, nullifier),
        UNIQUE (bill_address, wallet_address)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS human_nullifier_bindings (
        nullifier TEXT PRIMARY KEY,
        active_wallet TEXT NOT NULL UNIQUE,
        first_bound_ts INTEGER NOT NULL,
        last_rotated_ts INTEGER NOT NULL,
        rotation_window_start_ts INTEGER NOT NULL,
        rotations_in_window INTEGER NOT NULL DEFAULT 0,
        previous_wallets_json TEXT NOT NULL DEFAULT '[]',
        sticky_quarantined INTEGER NOT NULL DEFAULT 0,
        sticky_defaults INTEGER NOT NULL DEFAULT 0,
        sticky_reason TEXT NOT NULL DEFAULT ''
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS ix_hnb_active_wallet ON human_nullifier_bindings(active_wallet)")
    # SR-KP-A1 (Flux ruling 2026-11-19, issue #18): settlement index written
    # in the same tx-lane as bill_index rows — indexer stays the single
    # audited source for the M3 settlement-vector render (NOT client RPC).
    db.execute("""CREATE TABLE IF NOT EXISTS settlements (
        bill_id TEXT NOT NULL,
        settlement_id NUMERIC NOT NULL,
        user_op_hash TEXT,
        tx_hash TEXT NOT NULL,
        block NUMERIC,
        total_amount NUMERIC,
        settled_at NUMERIC,
        confirmed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        PRIMARY KEY (bill_id, settlement_id)
    )""")
    # SR-003 F12 parity (t_m4_p01a): lifecycle columns on the summary table
    # (additive, ALTER-guarded for pre-parity DBs) + append-only event ledger.
    scols = [r[1] for r in db.execute("PRAGMA table_info(settlements)")]
    for col, decl in (("initiated_block", "NUMERIC"),
                      ("fully_confirmed_at", "NUMERIC"),
                      ("refunded", "INTEGER NOT NULL DEFAULT 0"),
                      ("claimed_count", "NUMERIC NOT NULL DEFAULT 0"),
                      ("claimed_amount", "NUMERIC NOT NULL DEFAULT 0")):
        if col not in scols:
            db.execute(f"ALTER TABLE settlements ADD COLUMN {col} {decl}")
    db.execute("""CREATE TABLE IF NOT EXISTS settlement_events (
        bill_id TEXT NOT NULL,
        settlement_id NUMERIC NOT NULL,
        event TEXT NOT NULL,
        tx_hash TEXT NOT NULL,
        log_index NUMERIC NOT NULL,
        block NUMERIC,
        block_hash TEXT,
        seat_id NUMERIC,
        wallet TEXT,
        amount NUMERIC,
        at_ts NUMERIC,
        recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        UNIQUE (tx_hash, log_index)
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS settlement_events_bill_idx"
               " ON settlement_events (bill_id, block, log_index)")
    # ENGINE-65: timeout-escalation ledger (additive-only; one row per
    # (bill, settlement), escalation is a monotonic latch -> idempotent sweeps).
    db.execute("""CREATE TABLE IF NOT EXISTS settlement_deadlines (
        bill_id TEXT NOT NULL,
        settlement_id NUMERIC NOT NULL,
        initiated_at NUMERIC NOT NULL,
        max_hold_until NUMERIC NOT NULL,
        refunded_seen INTEGER NOT NULL DEFAULT 0,
        escalated INTEGER NOT NULL DEFAULT 0,
        UNIQUE (bill_id, settlement_id)
    )""")
    # W2.5-2 gap 2: block_hash on the ledger for pre-existing DBs (additive).
    if "block_hash" not in [r[1] for r in db.execute("PRAGMA table_info(settlement_events)")]:
        db.execute("ALTER TABLE settlement_events ADD COLUMN block_hash TEXT")
    # W2.5-2 gap 1: scan-lane checkpoint. One row per key; last_indexed_block
    # is the head ATTESTED by the most recent completed scan pass. A restart
    # resumes at last_indexed_block + 1 - REORG_OVERLAP (overlap replay is
    # idempotent via the ledger's UNIQUE(tx_hash, log_index) + rowcount guard).
    db.execute("""CREATE TABLE IF NOT EXISTS indexer_state (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
    )""")
    # W2.5-2 gap 3 (P0.1a): per-seat SeatClaimed state — the indexer mirror of
    # Settlement.claimedMask (contracts/TandaBillV2.sol:55,354-371). One row
    # per (bill, settlement, seat) that pulled its payout; written by EVERY
    # ingest lane from SeatPayoutClaimed, pruned ONLY by the reorg sweep.
    # claimed_count on the summary stays the fast-path aggregate; this table
    # is the auditable per-seat truth.
    db.execute("""CREATE TABLE IF NOT EXISTS seat_claims (
        bill_id TEXT NOT NULL,
        settlement_id NUMERIC NOT NULL,
        seat_id NUMERIC NOT NULL,
        wallet TEXT NOT NULL,
        amount NUMERIC,
        tx_hash TEXT NOT NULL,
        log_index NUMERIC NOT NULL,
        block NUMERIC,
        claimed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        PRIMARY KEY (bill_id, settlement_id, seat_id),
        UNIQUE (tx_hash, log_index)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS app_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts INTEGER NOT NULL,
        kind TEXT NOT NULL,
        source TEXT,
        bill_id TEXT,
        wallet TEXT
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS ix_events_ts ON app_events(ts)")
    # PSTI reservation ledger (TandaHBS v1.0 Phase-1, t_9d121281): atomic
    # concurrent-exposure guard for above-B1 escrow reservations. Mutations run
    # on a dedicated BEGIN IMMEDIATE connection (see _psti_conn helpers).
    db.execute("""CREATE TABLE IF NOT EXISTS lineage_reservations (
        reservation_id TEXT PRIMARY KEY,
        lineage TEXT NOT NULL,
        counterparty TEXT NOT NULL,
        pair_key TEXT NOT NULL,
        bill_address TEXT,
        chain_id NUMERIC NOT NULL DEFAULT 480,
        block NUMERIC,
        band TEXT NOT NULL DEFAULT 'B2',
        amount_usdc NUMERIC NOT NULL,
        qualifying INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active',
        created_at NUMERIC NOT NULL,
        released_at NUMERIC,
        exit_grace_until NUMERIC NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS lineage_reservations_lineage_block_idx"
               " ON lineage_reservations (lineage, chain_id, block, status)")
    db.execute("CREATE INDEX IF NOT EXISTS lineage_reservations_pair_idx"
               " ON lineage_reservations (pair_key, created_at)")
    return db


def _meta_get(db, key, default=None):
    """Read a checkpoint value; digit-only values surface as int."""
    row = db.execute("SELECT value FROM indexer_state WHERE key=?", (key,)).fetchone()
    if row is None:
        return default
    v = row["value"] if isinstance(row, sqlite3.Row) else row[0]
    return int(v) if v.isdigit() else v


def _meta_set(db, key, value):
    db.execute("INSERT INTO indexer_state (key, value, updated_at)"
               " VALUES (?,?,strftime('%Y-%m-%dT%H:%M:%SZ','now'))"
               " ON CONFLICT(key) DO UPDATE SET value=excluded.value,"
               " updated_at=excluded.updated_at", (key, str(value)))
    db.commit()


def _psti_conn():
    """Dedicated connection for the PSTI ledger (BEGIN IMMEDIATE lane)."""
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute("PRAGMA busy_timeout=15000")
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_lineage_schema(conn):
    """Idempotent schema for the reservation ledger (mirrors get_db())."""
    conn.execute("""CREATE TABLE IF NOT EXISTS lineage_reservations (
        reservation_id TEXT PRIMARY KEY,
        lineage TEXT NOT NULL,
        counterparty TEXT NOT NULL,
        pair_key TEXT NOT NULL,
        bill_address TEXT,
        chain_id NUMERIC NOT NULL DEFAULT 480,
        block NUMERIC,
        band TEXT NOT NULL DEFAULT 'B2',
        amount_usdc NUMERIC NOT NULL,
        qualifying INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'active',
        created_at NUMERIC NOT NULL,
        released_at NUMERIC,
        exit_grace_until NUMERIC NOT NULL
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS lineage_reservations_lineage_block_idx"
                 " ON lineage_reservations (lineage, chain_id, block, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS lineage_reservations_pair_idx"
                 " ON lineage_reservations (pair_key, created_at)")


def _state_freeze_active(conn):
    """True when the state.db freeze latch is set (indexer_state.state_freeze=1)."""
    try:
        row = conn.execute("SELECT value FROM indexer_state"
                           " WHERE key='state_freeze'").fetchone()
    except sqlite3.OperationalError:
        return False
    return row is not None and str(row[0]).strip() == "1"


def psti_posture():
    """Current PSTI guard posture (TRAIN-2 PAUSED, Canary HBA $0 HOLD)."""
    return {
        "train2": "PAUSED_NO_GO" if PSTI_TRAIN2_PAUSED else "ACTIVE",
        "canary_hba": "HOLD_NO_GO" if PSTI_CANARY_HBA_HOLD else "ACTIVE",
        "exit_trust_gated": PSTI_EXIT_TRUST_GATED,
        "delta_rescue": PSTI_DELTA_RESCUE,
    }


def reserve_lineage_exposure(lineage, counterparty, amount_usdc, *, block=None,
                             chain_id=480, bill_address=None, band="B2", lane=None,
                             now_ts=None):
    """Atomic above-B1 escrow reservation (PSTI Cornerstone A).

    Enforces, inside one BEGIN IMMEDIATE transaction:
      * at most 1 ACTIVE above-B1 reservation per human lineage per Chain-480
        block (B1 reservations never consume the slot) — else
        CONCURRENT_BLOCK_TRANCHE_LOCKED;
      * trailing qualifying floor $10.00 (10_000_000 micro-USDC): sub-floor dust
        never qualifies and never counts toward band/velocity headroom —
        DUST_BELOW_QUALIFYING_FLOOR;
      * <= 2 qualifying settlements per counterparty pair per 7d epoch before
        upward band/velocity headroom counts — PAIR_VELOCITY_CAP_EXCEEDED.
    Strictly read-only under state.db freeze; TRAIN-2 / Canary HBA NO-GO.
    """
    now_ts = int(now_ts if now_ts is not None else time.time())
    lineage = str(lineage).strip()
    counterparty = str(counterparty).strip()
    band = str(band).strip().upper()
    if not lineage or not counterparty:
        return {"ok": False, "code": "INVALID_LINEAGE_KEY"}
    amount_usdc = int(amount_usdc)
    if amount_usdc <= 0:
        return {"ok": False, "code": "INVALID_AMOUNT"}
    # NO-GO posture gates (never reach the ledger).
    if lane and str(lane).strip().lower().replace("_", "-") in ("train-2", "train2"):
        return {"ok": False, "code": PSTI_TRAIN2_CODE, "posture": "PAUSED_NO_GO"}
    hay = " ".join((lineage, counterparty, str(bill_address or ""))).lower()
    if any(a in hay for a in _CANARY_HBA_LOWER):
        return {"ok": False, "code": PSTI_CANARY_CODE, "posture": "HOLD_NO_GO"}
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        if _state_freeze_active(conn):
            return {"ok": False, "code": PSTI_FROZEN_CODE, "read_only": True}
        conn.execute("BEGIN IMMEDIATE")
        try:
            # (1) at most 1 ACTIVE above-B1 reservation per lineage per block.
            if band != "B1":
                if block is None:
                    dup = conn.execute(
                        "SELECT reservation_id FROM lineage_reservations"
                        " WHERE lineage=? AND chain_id=? AND block IS NULL"
                        " AND status='active' AND band!='B1' LIMIT 1",
                        (lineage, int(chain_id))).fetchone()
                else:
                    dup = conn.execute(
                        "SELECT reservation_id FROM lineage_reservations"
                        " WHERE lineage=? AND chain_id=? AND block=?"
                        " AND status='active' AND band!='B1' LIMIT 1",
                        (lineage, int(chain_id), int(block))).fetchone()
                if dup is not None:
                    conn.execute("ROLLBACK")
                    return {"ok": False, "code": PSTI_BLOCK_TRANCHE_CODE,
                            "lineage": lineage, "block": block,
                            "holding": dup["reservation_id"]}
            # (2) trailing qualifying floor: sub-$10 dust never qualifies.
            qualifying = 1 if amount_usdc >= PSTI_QUALIFYING_FLOOR_MICRO_USDC else 0
            if not qualifying:
                conn.execute("ROLLBACK")
                return {"ok": False, "code": PSTI_DUST_CODE,
                        "amount_usdc": amount_usdc,
                        "floor_usdc": PSTI_QUALIFYING_FLOOR_MICRO_USDC}
            # (3) <= 2 qualifying settlements per counterparty pair per 7d epoch
            # (released reservations have exited the commitment and do not count).
            pair_key = "::".join(sorted((lineage, counterparty)))
            epoch_start = now_ts - PSTI_EPOCH_SECONDS
            pair_n = conn.execute(
                "SELECT COUNT(*) AS n FROM lineage_reservations"
                " WHERE pair_key=? AND qualifying=1 AND created_at>=?"
                " AND status!='released'", (pair_key, epoch_start)).fetchone()["n"]
            if pair_n >= PSTI_PAIR_QUALIFYING_CAP_7D:
                conn.execute("ROLLBACK")
                return {"ok": False, "code": PSTI_VELOCITY_CODE, "pair_key": pair_key,
                        "count_7d": pair_n, "cap": PSTI_PAIR_QUALIFYING_CAP_7D}
            reservation_id = "lr_" + uuid.uuid4().hex[:20]
            conn.execute(
                "INSERT INTO lineage_reservations (reservation_id, lineage,"
                " counterparty, pair_key, bill_address, chain_id, block, band,"
                " amount_usdc, qualifying, status, created_at, exit_grace_until)"
                " VALUES (?,?,?,?,?,?,?,?,?,?, 'active', ?, ?)",
                (reservation_id, lineage, counterparty, pair_key, bill_address,
                 int(chain_id), block, band, amount_usdc, qualifying, now_ts,
                 now_ts + PSTI_EXIT_GRACE_SECONDS))
            conn.execute("COMMIT")
            return {"ok": True, "reservation_id": reservation_id,
                    "qualifying": qualifying, "pair_key": pair_key,
                    "amount_usdc": amount_usdc, "band": band, "created_at": now_ts,
                    "exit_grace_until": now_ts + PSTI_EXIT_GRACE_SECONDS}
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def release_lineage_exposure(reservation_id, reason="released", now_ts=None):
    """Explicitly release a reservation (exits the commitment; frees the
    per-lineage/per-block above-B1 slot). Read-only under state.db freeze."""
    now_ts = int(now_ts if now_ts is not None else time.time())
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        if _state_freeze_active(conn):
            return {"ok": False, "code": PSTI_FROZEN_CODE, "read_only": True}
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT reservation_id FROM lineage_reservations"
                               " WHERE reservation_id=?", (reservation_id,)).fetchone()
            if row is None:
                conn.execute("ROLLBACK")
                return {"ok": False, "code": "RESERVATION_NOT_FOUND"}
            conn.execute("UPDATE lineage_reservations SET status='released',"
                         " released_at=? WHERE reservation_id=?", (now_ts, reservation_id))
            conn.execute("COMMIT")
            return {"ok": True, "reservation_id": reservation_id,
                    "status": "released", "reason": reason}
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def exit_grace_active(reservation_id, now_ts=None):
    """True iff the reservation exists and is still inside its 72h exit grace.
    Unconditional and never trust-gated (Delta_rescue = 0) — bands never gate
    settlement rights."""
    now_ts = int(now_ts if now_ts is not None else time.time())
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        row = conn.execute("SELECT exit_grace_until FROM lineage_reservations"
                           " WHERE reservation_id=?", (reservation_id,)).fetchone()
        if row is None:
            return False
        return now_ts <= int(row["exit_grace_until"])
    finally:
        conn.close()


def claim_settlement_exit(reservation_id, now_ts=None):
    """Mirror of the on-chain claimSettlement() exit: unconditional within the
    72h grace, never trust-gated (Delta_rescue = 0). Does NOT consume the
    reservation lock — the exit is a right, not a release. The audit event is
    best-effort and suppressed under state.db freeze."""
    now_ts = int(now_ts if now_ts is not None else time.time())
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        row = conn.execute("SELECT status, exit_grace_until FROM lineage_reservations"
                           " WHERE reservation_id=?", (reservation_id,)).fetchone()
        if row is None:
            return {"ok": False, "code": "RESERVATION_NOT_FOUND"}
        grace_until = int(row["exit_grace_until"])
        if now_ts > grace_until:
            return {"ok": False, "code": "CLAIM_GRACE_EXPIRED",
                    "exit_grace_until": grace_until}
        if not _state_freeze_active(conn):
            try:
                conn.execute("INSERT INTO app_events (ts, kind, source, bill_id, wallet)"
                             " VALUES (?,?,?,?,?)",
                             (now_ts, "psti_claim_exit", "bill_index",
                              reservation_id, None))
                conn.commit()
            except sqlite3.OperationalError:
                pass  # audit is best-effort; the exit right never depends on it
        return {"ok": True, "trust_gated": PSTI_EXIT_TRUST_GATED,
                "delta_rescue": PSTI_DELTA_RESCUE, "exit_grace_until": grace_until,
                "lock_status": row["status"]}
    finally:
        conn.close()


def refund_expired_lineage(reservation_id, now_ts=None):
    """Mirror of the on-chain refundExpired() rescue: unconditional once the
    72h grace has elapsed (Delta_rescue = 0, never trust-gated). Under
    state.db freeze the rescue VERDICT stands but the ledger write is
    suppressed (strict read-only)."""
    now_ts = int(now_ts if now_ts is not None else time.time())
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        row = conn.execute("SELECT exit_grace_until FROM lineage_reservations"
                           " WHERE reservation_id=?", (reservation_id,)).fetchone()
        if row is None:
            return {"ok": False, "code": "RESERVATION_NOT_FOUND"}
        grace_until = int(row["exit_grace_until"])
        if now_ts <= grace_until:
            return {"ok": False, "code": "REFUND_GRACE_NOT_REACHED",
                    "exit_grace_until": grace_until}
        if _state_freeze_active(conn):
            return {"ok": True, "read_only": True, "written": False,
                    "delta_rescue": PSTI_DELTA_RESCUE,
                    "trust_gated": PSTI_EXIT_TRUST_GATED, "status": "expired"}
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("UPDATE lineage_reservations SET status='expired',"
                         " released_at=? WHERE reservation_id=?", (now_ts, reservation_id))
            conn.execute("COMMIT")
            return {"ok": True, "read_only": False, "written": True,
                    "delta_rescue": PSTI_DELTA_RESCUE,
                    "trust_gated": PSTI_EXIT_TRUST_GATED, "status": "expired"}
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def expire_lineage_reservations(now_ts=None):
    """Unconditional 72h rescue sweep: every 'active' reservation past its exit
    grace becomes 'expired' (Delta_rescue = 0, never trust-gated; idempotent).
    Read-only under state.db freeze."""
    now_ts = int(now_ts if now_ts is not None else time.time())
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        if _state_freeze_active(conn):
            return {"ok": False, "code": PSTI_FROZEN_CODE, "read_only": True}
        conn.execute("BEGIN IMMEDIATE")
        try:
            cur = conn.execute(
                "UPDATE lineage_reservations SET status='expired', released_at=?"
                " WHERE status='active' AND exit_grace_until<=?", (now_ts, now_ts))
            n = cur.rowcount
            conn.execute("COMMIT")
            return {"ok": True, "expired": n, "delta_rescue": PSTI_DELTA_RESCUE}
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def list_lineage_reservations(lineage=None, pair_key=None, status=None):
    """Read-only ledger view (works under state.db freeze)."""
    conn = _psti_conn()
    try:
        _ensure_lineage_schema(conn)
        sql = "SELECT * FROM lineage_reservations WHERE 1=1"
        args = []
        if lineage:
            sql += " AND lineage=?"
            args.append(lineage)
        if pair_key:
            sql += " AND pair_key=?"
            args.append(pair_key)
        if status:
            sql += " AND status=?"
            args.append(status)
        sql += " ORDER BY created_at DESC"
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


# ── W2.5-2 scan lane: checkpoint + overlap window + reorg sweep ──────────────

# Bill rows created by block-scan have no userOpHash (EOA deploys land in a
# plain tx); user_op_hash is NULL for them — SQLite treats NULLs as distinct
# in the PK index (probe-verified), so many scan rows coexist.
SCAN_BILL_INSERT_SQL = (
    "INSERT OR IGNORE INTO bill_index (user_op_hash, tx_hash, bill_address,"
    " creator, token, seat_count, chain_id, status, synthetic, ingest_lane,"
    " block, block_hash) VALUES (NULL,?,?,?,?,?,4801,'success',0,'scan',?,?)")


def _recompute_settlement(db, bill_id, settlement_id):
    """Rebuild ONE settlement summary purely from surviving ledger rows.
    Used by the reorg sweep only; the ingest fast path keeps its incremental
    deltas. Ledger-first = deterministic: same surviving events always fold
    to the same summary, regardless of insert order or lane."""
    if _is_sentinel_sid(settlement_id):
        sids = [r["settlement_id"] for r in db.execute(
            "SELECT settlement_id FROM settlements WHERE bill_id=?", (bill_id,)
        ).fetchall()]
        for sid in sids:
            _recompute_settlement(db, bill_id, sid)
        return bool(sids)
    rows = db.execute(
        "SELECT settlement_id, event, tx_hash, log_index, block, amount, at_ts"
        " FROM settlement_events"
        " WHERE bill_id=? AND (settlement_id=?"
        "  OR (settlement_id=-1 AND event IN ('PulledRefunded','ExpiredRescueCompleted')))"
        " ORDER BY block, log_index",
        (bill_id, settlement_id)).fetchall()
    sid_rows = [r for r in rows if not _is_sentinel_sid(r["settlement_id"])]
    if not sid_rows:
        db.execute("DELETE FROM settlements WHERE bill_id=? AND settlement_id=?",
                   (bill_id, settlement_id))
        db.execute("DELETE FROM seat_claims WHERE bill_id=? AND settlement_id=?",
                   (bill_id, settlement_id))
        return False
    init = ex = fully = None
    refunded = 0
    claims = []
    for r in rows:  # ordered scan: last write wins per event leg
        if r["event"] == "SettlementInitiated":
            init = r
        elif r["event"] == "SettlementExecuted":
            ex = r
        elif r["event"] == "SettlementFullyConfirmed":
            fully = r
        elif r["event"] in ("SettlementRefunded", "PulledRefunded",
                            "ExpiredRescueCompleted"):
            refunded = 1
        elif r["event"] == "SeatPayoutClaimed":
            claims.append(r)
    db.execute(
        "UPDATE settlements SET tx_hash=?, block=?, initiated_block=?,"
        " total_amount=?, fully_confirmed_at=?, settled_at=?, refunded=?,"
        " claimed_count=?, claimed_amount=? WHERE bill_id=? AND settlement_id=?",
        ((ex or sid_rows[0])["tx_hash"], (ex or sid_rows[0])["block"],
         init["block"] if init else None,
         (ex or init)["amount"] if (ex or init) else None,
         fully["at_ts"] if fully else None,
         ex["at_ts"] if ex else None, refunded,
         len(claims), sum((c["amount"] or 0) for c in claims),
         bill_id, settlement_id))
    # Per-seat state follows the ledger: a claim row whose ledger twin was
    # pruned is an orphan by definition and must vanish with it.
    db.execute(
        "DELETE FROM seat_claims WHERE bill_id=? AND settlement_id=?"
        " AND NOT EXISTS (SELECT 1 FROM settlement_events e"
        " WHERE e.tx_hash=seat_claims.tx_hash AND e.log_index=seat_claims.log_index)",
        (bill_id, settlement_id))
    return True


def _reorg_sweep(db, head):
    """Prune ledger rows whose recorded block is no longer canonical within
    the overlap window [head - REORG_OVERLAP + 1, head]. Ground truth per
    row: its stored block_hash vs eth_getBlockByNumber. Rows with NULL
    block_hash were never positioned by the scan lane -> NEVER swept
    (conservative law; they are receipt-backed). Bill rows orphaned the same
    way flip to status='reorged' (never deleted: bill_address UNIQUE preserves
    the audit trail even if a rerolled deploy re-lands beside it).
    Returns (n_events_pruned, n_bills_reorged)."""
    lo = max(0, head - REORG_OVERLAP + 1)
    canon = {}

    def canonical_hash(n):
        if n not in canon:
            blk = _rpc("eth_getBlockByNumber", [hex(n), False])
            canon[n] = (blk or {}).get("hash")
        return canon[n]

    n_pruned = 0
    pairs = set()
    for r in db.execute(
            "SELECT rowid AS rid, bill_id, settlement_id, block, block_hash"
            " FROM settlement_events WHERE block>=? AND block<=?"
            " AND block_hash IS NOT NULL", (lo, head)):
        if canonical_hash(r["block"]) != r["block_hash"]:
            db.execute("DELETE FROM settlement_events WHERE rowid=?", (r["rid"],))
            pairs.add((r["bill_id"], r["settlement_id"]))
            n_pruned += 1
    for bill_id, sid in pairs:
        _recompute_settlement(db, bill_id, sid)
    n_bills = 0
    for r in db.execute(
            "SELECT rowid AS rid, block, block_hash FROM bill_index"
            " WHERE block>=? AND block<=? AND block_hash IS NOT NULL"
            " AND status <> 'reorged'", (lo, head)):
        if canonical_hash(r["block"]) != r["block_hash"]:
            db.execute("UPDATE bill_index SET status='reorged' WHERE rowid=?", (r["rid"],))
            n_bills += 1
    db.commit()
    return n_pruned, n_bills


def _timeout_sweep(db, now_ts=None):
    """ENGINE-65 settlement-timeout escalation (clock + DB only, NO RPC —
    stricter than _reorg_sweep which needs canonical-block reads). Mirrors
    the rowcount/idempotency law: UNIQUE(bill_id, settlement_id) + the
    monotonic escalated latch guarantee ONE app_event per timed-out
    settlement, forever. Initiation truth is read from the LEDGER event
    (at_ts), never from the summary, per the contract-state-is-authority
    law. Refunded or settled rows can never escalate (checked at
    escalation time, not just at track time)."""
    now = int(now_ts if now_ts is not None else time.time())
    for r in db.execute(
            "SELECT s.bill_id, s.settlement_id, e.at_ts"
            " FROM settlements s"
            " JOIN settlement_events e ON e.bill_id = s.bill_id"
            "   AND e.settlement_id = s.settlement_id"
            "   AND e.event = 'SettlementInitiated'"
            " WHERE s.settled_at IS NULL AND e.at_ts IS NOT NULL"):
        db.execute(
            "INSERT INTO settlement_deadlines"
            " (bill_id, settlement_id, initiated_at, max_hold_until)"
            " VALUES (?,?,?,?)"
            " ON CONFLICT(bill_id, settlement_id) DO NOTHING",
            (r["bill_id"], r["settlement_id"], r["at_ts"], r["at_ts"] + MAX_HOLD_SECONDS))
    db.execute(
        "UPDATE settlement_deadlines SET refunded_seen=1 WHERE EXISTS ("
        " SELECT 1 FROM settlement_events e WHERE e.bill_id=settlement_deadlines.bill_id"
        "  AND ((e.event='SettlementRefunded' AND e.settlement_id=settlement_deadlines.settlement_id)"
        "   OR e.event IN ('PulledRefunded','ExpiredRescueCompleted')))")
    n_esc = 0
    for d in db.execute(
            "SELECT bill_id, settlement_id FROM settlement_deadlines"
            " WHERE escalated=0 AND refunded_seen=0 AND max_hold_until < ?",
            (now,)).fetchall():
        row = db.execute(
            "SELECT settled_at, refunded FROM settlements"
            " WHERE bill_id=? AND settlement_id=?",
            (d["bill_id"], d["settlement_id"])).fetchone()
        if row is None or row["settled_at"] is not None or row["refunded"]:
            continue
        creator = db.execute(
            "SELECT creator FROM bill_index WHERE bill_address=?",
            (d["bill_id"],)).fetchone()
        db.execute("UPDATE settlement_deadlines SET escalated=1"
                   " WHERE bill_id=? AND settlement_id=?",
                   (d["bill_id"], d["settlement_id"]))
        if creator:
            # whitelist-legal event: ('action','n2c') already permitted by
            # KINDS/SOURCES — ops attribution to the bill creator, local lane.
            db.execute(
                "INSERT INTO app_events (ts, kind, source, bill_id, wallet)"
                " VALUES (?,?,?,?,?)",
                (now, "action", "n2c", d["bill_id"], creator["creator"]))
        n_esc += 1
    tracked = db.execute("SELECT count(*) c FROM settlement_deadlines").fetchone()["c"]
    return {"tracked": tracked, "escalated": n_esc}


def scan_pass(db, head=None):
    """One hardened indexer pass: sweep orphans -> ingest
    [last_indexed_block + 1 - REORG_OVERLAP .. head] through the shared
    lane-agnostic ingest -> persist checkpoint. Overlap replay is a no-op by
    construction (UNIQUE(tx_hash, log_index) + rowcount guard), which is what
    makes reorg recovery safe: after a sweep the canonical re-mine re-lands
    the rerolled rows inside the same window. Reorgs DEEPER than
    REORG_OVERLAP blocks are out of scope by design (op-stack 2s sequencer
    keeps orgs shallow); surface one via reindex from a chosen START_BLOCK.
    First-ever pass (no checkpoint): floor at head - REORG_OVERLAP — history
    stays owned by the request-driven lanes unless BILL_INDEX_START_BLOCK is
    set for an explicit backfill.
    Returns a machine-checkable summary dict (printed by --scan-once)."""
    if head is None:
        head = int(_rpc("eth_blockNumber", []), 16)
    last = _meta_get(db, "last_indexed_block")
    env_start = os.environ.get("BILL_INDEX_START_BLOCK")
    if last is None:
        from_block = int(env_start) if env_start else max(0, head - REORG_OVERLAP)
    else:
        from_block = max(0, last + 1 - REORG_OVERLAP)
    pruned, bills_reorged = _reorg_sweep(db, head)
    deadlines = _timeout_sweep(db)
    known = {r[0].lower() for r in db.execute(
        "SELECT bill_address FROM bill_index WHERE bill_address IS NOT NULL")}
    n_events = n_bills = 0
    factory_set = {f.lower() for f in FACTORIES}
    lo = from_block
    chunk = min(SCAN_RANGE, RPC_LOG_CAP)  # t_2a0ebac9: never exceed the RPC range cap
    while lo <= head:
        hi = min(lo + chunk - 1, head)
        logs = _rpc("eth_getLogs", [{"fromBlock": hex(lo), "toBlock": hex(hi),
                                     "address": sorted(factory_set | known)}])
        new_bills = False
        for l in logs:
            if l["address"].lower() not in factory_set:
                continue
            if not l.get("topics") or l["topics"][0].lower() != BILLCREATED_TOPIC0:
                continue
            d = decode_billcreated(l)
            blk = int(l["blockNumber"], 16)
            cur = db.execute(SCAN_BILL_INSERT_SQL,
                             (l["transactionHash"], d["bill"].lower(), d["creator"].lower(),
                              d["token"].lower(), d["seatCount"], blk, l.get("blockHash")))
            if cur.rowcount == 1:
                n_bills += 1
                known.add(d["bill"].lower())
                new_bills = True
        # A bill minted in THIS chunk may already settle in this chunk; the
        # address filter we just queried with could not have known it. Re-query
        # once with the widened set (bounded: only when a new bill landed).
        if new_bills:
            logs = _rpc("eth_getLogs", [{"fromBlock": hex(lo), "toBlock": hex(hi),
                                         "address": sorted(factory_set | known)}])
        by_tx = {}
        for l in logs:
            if not l.get("topics") or l["topics"][0].lower() not in SETTLEMENT_TOPICS:
                continue
            key = (l["transactionHash"], int(l["blockNumber"], 16), l.get("blockHash"))
            by_tx.setdefault(key, []).append(l)
        for (tx, blk, bhash) in sorted(by_tx, key=lambda k: (k[1], k[0])):
            n, _c = _ingest_settlement_logs(db, by_tx[(tx, blk, bhash)], known, tx, blk, bhash)
            n_events += n
        _meta_set(db, "last_indexed_block", hi)  # per-chunk: crash resumes at chunk edge
        db.commit()
        lo = hi + 1
    return {"head": head, "from": from_block, "pruned_events": pruned,
            "bills_reorged": bills_reorged, "events_ingested": n_events,
            "bills_ingested": n_bills}


def watch_loop(stop=None, interval=None, max_passes=None):
    """Resident scan lane, OFF unless BILL_INDEX_WATCH=1 at service start.
    One DB pass at a time (get_db per iteration re-reads the checkpoint). A
    failed pass logs and retries — the sweep/ingest pair is idempotent, so a
    retry after a half-written chunk cannot double-count."""
    if interval is None:
        interval = float(os.environ.get("BILL_INDEX_WATCH_INTERVAL", "5"))
    passes = 0
    while True:
        try:
            out = scan_pass(get_db())
            print(f"[watch] {json.dumps(out)}", flush=True)
        except Exception as e:
            print(f"[watch] pass failed: {e!r} (retrying)", flush=True)
        passes += 1
        if max_passes is not None and passes >= max_passes:
            return passes
        if stop is not None:
            if stop.wait(interval):
                return passes
        else:
            time.sleep(interval)


WATCH_STOP = threading.Event()


# ── OVERLAY-1 machinery (t_cead034d) ─────────────────────────────────────────

def _eth_call_overlay(to, data):
    """Overlay-lane eth_call with its OWN short timeout — a UI read must not
    inherit the 25s ingest timeout."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": to, "data": data}, "latest"]}).encode()
    req = urllib.request.Request(RPC_URL, data=body,
                                 headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=OVERLAY_RPC_TIMEOUT).read().decode())
    if "error" in resp:
        raise RuntimeError(f"rpc error: {resp['error']}")
    return resp.get("result") or "0x"


def _decode_settlement_ret(ret):
    """Decode the abi.encode of struct Settlement (TandaBillV2.sol:56-67) as
    returned by settlements(i). 9 static head words + payouts[] tail:
    [total, payoutsOffset, settledAt, initiatedAt, expectedMask, confirmedMask,
     claimedMask, fullyConfirmedAt, refunded]. None if shorter than head."""
    data = (ret or "0x")[2:]
    if len(data) < 9 * 64:
        return None
    w = [data[i:i + 64] for i in range(0, len(data), 64)]
    poff = int(w[1], 16) // 32
    n = int(w[poff], 16) if poff < len(w) else 0
    payouts = [int(x, 16) for x in w[poff + 1:poff + 1 + n]]
    return {"total_amount": int(w[0], 16), "settled_at": int(w[2], 16),
            "initiated_at": int(w[3], 16), "expected_mask": int(w[4], 16),
            "confirmed_mask": int(w[5], 16), "claimed_mask": int(w[6], 16),
            "fully_confirmed_at": int(w[7], 16), "refunded": int(w[8], 16) != 0,
            "payouts": payouts}


def _chain_overlay_probe(bill):
    """escrowBalance() + settlements[0..] walk via eth_call. Array end is a
    revert / short-return on index i>0 (expected); a revert or empty answer at
    i==0 alongside a non-decodable escrow getter means no bill contract there —
    raise so the caller serves 'UNCHECKED'. Transport errors always raise —
    never silent-truncate a walk count (that would fabricate a count DEFECT)."""
    esc = _eth_call_overlay(bill, SEL_OVERLAY["escrow_balance"])
    if len(esc[2:]) < 64:
        raise RuntimeError("bill has no on-chain contract data (escrowBalance() empty)")
    settlements = []
    truncated = False
    for i in range(OVERLAY_MAX_SETTLEMENTS):
        try:
            ret = _eth_call_overlay(bill, SEL_OVERLAY["settlements_at"] + W64(i))
        except Exception as e:
            if "revert" in str(e).lower() and i > 0:
                break  # out-of-range array read = end of settlements[]
            raise
        d = _decode_settlement_ret(ret)
        if d is None:
            if i == 0:
                raise RuntimeError("settlements(0) unreadable on a contract that answered escrow")
            break
        d["settlement_id"] = i
        d["claimed_count"] = d["claimed_mask"].bit_count()
        d["claimed_seats"] = [b for b in range(min(d["expected_mask"].bit_length(), 256))
                              if (d["claimed_mask"] >> b) & 1]
        settlements.append(d)
    else:
        truncated = True  # walked to the cap without seeing the array end
    return {"escrow_balance": int(esc[2:66], 16), "settlements": settlements,
            "truncated": truncated}


def W64(i):
    return hex(int(i))[2:].rjust(64, "0")


def _overlay_probe_cached(bill):
    now = time.monotonic()
    with OVERLAY_LOCK:
        hit = OVERLAY_CACHE.get(bill)
        if hit and now - hit[0] < OVERLAY_CACHE_TTL:
            return hit[1]
    probe = _chain_overlay_probe(bill)
    with OVERLAY_LOCK:
        OVERLAY_CACHE[bill] = (now, probe)
        if len(OVERLAY_CACHE) > 512:  # bound the cache; evict expired first
            for k in [k for k, (ts, _) in OVERLAY_CACHE.items()
                      if now - ts >= OVERLAY_CACHE_TTL]:
                OVERLAY_CACHE.pop(k, None)
    return probe


def _dense_rank(expected_mask, seat_id):
    return (int(expected_mask) & ((1 << int(seat_id)) - 1)).bit_count()


def _seat_chain_payout(cs, seat_id):
    emask = int(cs.get("expected_mask", 0))
    if not ((emask >> int(seat_id)) & 1):
        return None
    rank = _dense_rank(emask, seat_id)
    payouts = cs.get("payouts") or []
    return payouts[rank] if rank < len(payouts) else None


def _chain_rows(bill, probe):
    """Chain-derived settlement rows mirroring the `settlements` summary
    columns, plus source:'chain' provenance. tx_hash/block are ledger-only
    fields — NULL on chain rows (never forge index values from chain data)."""
    out = []
    for cs in probe["settlements"]:
        claimed_amt = 0
        for b in cs["claimed_seats"]:
            amt = _seat_chain_payout(cs, b)
            if amt is not None:
                claimed_amt += amt
        out.append({
            "bill_id": bill, "settlement_id": cs["settlement_id"],
            "user_op_hash": None, "tx_hash": None, "block": None,
            "total_amount": cs["total_amount"],
            "settled_at": cs["settled_at"] or None,
            "confirmed_at": None, "initiated_block": None,
            "fully_confirmed_at": cs["fully_confirmed_at"] or None,
            "refunded": 1 if cs["refunded"] else 0,
            "claimed_count": cs["claimed_count"],
            "claimed_amount": claimed_amt,
            "source": "chain",
        })
    return out


def _chain_claims(bill, probe):
    """Per-seat claim mirror derived from claimedMask x payouts (wallets are
    ledger-only — chain claims carry seat_id + amount)."""
    out = []
    for cs in probe["settlements"]:
        for b in cs["claimed_seats"]:
            out.append({"bill_id": bill, "settlement_id": cs["settlement_id"],
                        "seat_id": b,
                        "amount": _seat_chain_payout(cs, b),
                        "source": "chain"})
    return out


def _overlay_check(db, bill, index_rows):
    """Returns (integrity, payload, defects). None when disabled by env —
    surfaces then keep their exact pre-OVERLAY shape. NEVER raises: probe
    failure downgrades to 'UNCHECKED' with the index rows served as-is."""
    if not OVERLAY_ENABLED:
        return None, None, None
    try:
        probe = _overlay_probe_cached(bill)
    except Exception as e:
        return "UNCHECKED", {"reason": str(e)[:180]}, []
    if probe["truncated"]:  # cap reached: count is a floor, no disagreement claim
        return "UNCHECKED", {"reason": "settlements walk hit OVERLAY_MAX_SETTLEMENTS"}, []
    chain = probe["settlements"]
    defects = []
    if len(chain) != len(index_rows):
        defects.append(f"settlement_count: chain={len(chain)} index={len(index_rows)}")
    by_sid = {int(r["settlement_id"]): r for r in index_rows}
    for cs in chain:
        sid = cs["settlement_id"]
        ir = by_sid.get(sid)
        if ir is None:
            defects.append(f"settlement_{sid}: on chain, absent from index")
            continue
        ia = ir.get("total_amount")
        if ia is not None and int(ia) != cs["total_amount"]:
            defects.append(f"settlement_{sid}: total_amount chain={cs['total_amount']} index={int(ia)}")
        ies = ir.get("settled_at")
        if (ies is None and cs["settled_at"]) or (ies is not None and int(ies) != cs["settled_at"]):
            defects.append(f"settlement_{sid}: settled_at chain={cs['settled_at']} index={ies}")
        if bool(ir.get("refunded") or 0) != cs["refunded"]:
            defects.append(f"settlement_{sid}: refunded flag chain={cs['refunded']} index={bool(ir.get('refunded') or 0)}")
        db_seats = {int(r[0]) for r in db.execute(
            "SELECT seat_id FROM seat_claims WHERE bill_id=? AND settlement_id=?", (bill, sid))}
        if db_seats != set(cs["claimed_seats"]):
            defects.append(f"settlement_{sid}: claimedMask chain={sorted(cs['claimed_seats'])} index={sorted(db_seats)}")
    payload = {"escrow_balance": probe["escrow_balance"], "n_settlements": len(chain),
               "settlements": _chain_rows(bill, probe), "claims": _chain_claims(bill, probe)}
    return ("DEFECT" if defects else "OK"), payload, defects


def _overlay_terminal_status(bill):
    """#366 (Guru rank-1): chain truth COMPOSES terminal state for event-less
    Router self-rescues. refundExpired() via the Router emits no settlement
    event the ledger scans, so _recompute_settlement never writes a refunded
    row and the bill stays 'created'/'joined' forever in /bills-for (the
    Closeout Hub / roster feed) — the core 72h trust promise goes invisible.

    Returns 'refunded'/'executed' when the CACHED chain probe reports a terminal
    settlement for this bill, else None. Ledger-first is preserved: this only
    supplies the STATUS word, never forges tx_hash/block (those stay ledger-only).
    Probe failure (free-RPC 429 / timeout) -> None == UNCHECKED: the caller keeps
    the ledger state and still answers 200, never a 5xx (Guru condition 2). The
    probe cache (_overlay_probe_cached) satisfies the terminal-state caching
    condition (Guru condition 1) — a settled/refunded bill is stable, so repeat
    reads inside the TTL never re-hit the RPC."""
    if not OVERLAY_ENABLED:
        return None
    try:
        probe = _overlay_probe_cached(bill)
    except Exception:
        return None  # UNCHECKED — degrade to ledger state, never raise/5xx
    if probe.get("truncated"):
        return None
    for cs in probe["settlements"]:
        if cs["refunded"]:
            return "refunded"
        if cs["settled_at"]:
            return "executed"
    return None


def resolve_userop(db, user_op_hash):
    """Poll userop endpoint -> tx hash -> receipt -> decode. Idempotent; returns row."""
    row = db.execute("SELECT * FROM bill_index WHERE user_op_hash=?", (user_op_hash,)).fetchone()
    if row and row["bill_address"]:
        return dict(row)
    for attempt in range(POLL_MAX):
        try:
            req = urllib.request.Request(USEROP_API.format(h=user_op_hash))
            data = json.loads(urllib.request.urlopen(req, timeout=25).read().decode())
        except Exception:
            # non-JSON / transient — guard per verified assumption; keep polling
            time.sleep(POLL_INTERVAL)
            continue
        status = (data.get("status") or "").lower()
        if status == "success":
            tx_hash = data.get("transaction_hash")
            rec = None
            for _ in range(RECEIPT_RETRIES):
                rec = _rpc("eth_getTransactionReceipt", [tx_hash])
                if rec:
                    break
                time.sleep(2)
            if not rec:
                continue
            logs = [l for l in rec["logs"]
                    if l["address"].lower() in FACTORIES and l["topics"][0].lower() == BILLCREATED_TOPIC0]
            if not logs:
                db.execute("UPDATE bill_index SET status='no_event' WHERE user_op_hash=?", (user_op_hash,))
                db.commit()
                return None
            d = decode_billcreated(logs[0])
            db.execute("""UPDATE bill_index SET tx_hash=?, bill_address=?, creator=COALESCE(creator,?),
                token=?, seat_count=?, status='success' WHERE user_op_hash=?""",
                (tx_hash, d["bill"], d["creator"], d["token"], d["seatCount"], user_op_hash))
            db.commit()
            # SR-003 F12 parity (t_m4_p01a): the SAME lifecycle watcher runs on
            # the userop lane, so ledger contents never depend on entry path.
            known = {r[0].lower() for r in db.execute(
                "SELECT bill_address FROM bill_index WHERE bill_address IS NOT NULL")}
            blk = rec.get("blockNumber")
            try:
                _ingest_settlement_logs(db, rec["logs"], known, tx_hash,
                                        int(blk, 16) if blk else None)
            except sqlite3.Error:
                db.rollback()  # bill row committed; parity retried via POST /bills/tx
            return db.execute("SELECT * FROM bill_index WHERE user_op_hash=?", (user_op_hash,)).fetchone()
        if status == "failed":
            db.execute("UPDATE bill_index SET status='failed', failed_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE user_op_hash=?",
                       (user_op_hash,))
            db.commit()
            return db.execute("SELECT * FROM bill_index WHERE user_op_hash=?", (user_op_hash,)).fetchone()
        time.sleep(POLL_INTERVAL)
    db.execute("UPDATE bill_index SET status='timeout' WHERE user_op_hash=?", (user_op_hash,))
    db.commit()
    return db.execute("SELECT * FROM bill_index WHERE user_op_hash=?", (user_op_hash,)).fetchone()


def bind_or_rotate_global_nullifier(
    db: sqlite3.Connection,
    nullifier: str,
    wallet: str,
    now_ts: int | None = None,
    *,
    commit: bool = True,
) -> tuple[int, dict]:
    """Enforce global 1:1 human nullifier -> active_wallet binding with 30d cooldown & max 2/yr."""
    nul = (nullifier or "").strip().lower()
    w = (wallet or "").strip().lower()
    ts = int(time.time() if now_ts is None else now_ts)
    if not HEX64.match(nul):
        return 400, {"error": "bad nullifier"}
    if not ADDR_RE.match(w):
        return 400, {"error": "bad wallet address"}

    wallet_owner = db.execute(
        "SELECT nullifier FROM human_nullifier_bindings WHERE active_wallet=?",
        (w,),
    ).fetchone()
    if wallet_owner and wallet_owner["nullifier"].lower() != nul:
        return 409, {"error": "wallet already bound to a different human nullifier"}

    row = db.execute(
        "SELECT * FROM human_nullifier_bindings WHERE nullifier=?",
        (nul,),
    ).fetchone()
    if not row:
        db.execute(
            "INSERT INTO human_nullifier_bindings ("
            "nullifier, active_wallet, first_bound_ts, last_rotated_ts, "
            "rotation_window_start_ts, rotations_in_window, previous_wallets_json, "
            "sticky_quarantined, sticky_defaults, sticky_reason"
            ") VALUES (?,?,?,?,?,?,?,?,?,?)",
            (nul, w, ts, ts, ts, 0, "[]", 0, 0, ""),
        )
        if commit:
            db.commit()
        return 200, {
            "status": "bound",
            "wallet": w,
            "nullifier": nul,
            "sticky_quarantined": False,
            "sticky_defaults": 0,
            "rotations_in_window": 0,
        }

    if row["active_wallet"].lower() == w:
        return 200, {
            "status": "already_bound",
            "wallet": w,
            "nullifier": nul,
            "sticky_quarantined": bool(row["sticky_quarantined"]),
            "sticky_defaults": int(row["sticky_defaults"]),
            "rotations_in_window": int(row["rotations_in_window"]),
        }

    elapsed_since_last = ts - int(row["last_rotated_ts"])
    if elapsed_since_last < NULLIFIER_ROTATION_COOLDOWN_SEC:
        return 429, {
            "error": "nullifier wallet rotation cooldown active (30d)",
            "retry_after_sec": max(1, NULLIFIER_ROTATION_COOLDOWN_SEC - elapsed_since_last),
        }

    win_start = int(row["rotation_window_start_ts"])
    win_count = int(row["rotations_in_window"])
    if ts - win_start >= NULLIFIER_ROTATION_YEAR_SEC:
        win_start = ts
        win_count = 0
    if win_count >= NULLIFIER_MAX_ROTATIONS_PER_YEAR:
        return 429, {"error": "nullifier annual wallet rotation cap reached (max 2/yr)"}

    try:
        prev_list = json.loads(row["previous_wallets_json"] or "[]")
        if not isinstance(prev_list, list):
            prev_list = []
    except Exception:
        prev_list = []
    old_w = row["active_wallet"].lower()
    prev_norm = [str(p).lower() for p in prev_list if isinstance(p, str)]
    if old_w not in prev_norm:
        prev_norm.append(old_w)

    new_win_count = win_count + 1
    db.execute(
        "UPDATE human_nullifier_bindings "
        "SET active_wallet=?, last_rotated_ts=?, rotation_window_start_ts=?, "
        "rotations_in_window=?, previous_wallets_json=? "
        "WHERE nullifier=?",
        (w, ts, win_start, new_win_count, json.dumps(prev_norm), nul),
    )
    if commit:
        db.commit()
    return 200, {
        "status": "rotated",
        "wallet": w,
        "previous_wallet": old_w,
        "nullifier": nul,
        "sticky_quarantined": bool(row["sticky_quarantined"]),
        "sticky_defaults": int(row["sticky_defaults"]),
        "rotations_in_window": new_win_count,
    }


def flag_nullifier_standing(
    db: sqlite3.Connection,
    nullifier_or_wallet: str,
    *,
    quarantined: bool = False,
    add_defaults: int = 0,
    reason: str = "",
) -> bool:
    """Propagate quarantine/default standing flags onto the global human nullifier row."""
    key = (nullifier_or_wallet or "").strip().lower()
    if not key:
        return False
    row = db.execute(
        "SELECT * FROM human_nullifier_bindings WHERE nullifier=? OR active_wallet=?",
        (key, key),
    ).fetchone()
    if not row:
        for cand in db.execute("SELECT * FROM human_nullifier_bindings").fetchall():
            try:
                prevs = json.loads(cand["previous_wallets_json"] or "[]")
            except Exception:
                prevs = []
            if any(isinstance(p, str) and p.lower() == key for p in prevs):
                row = cand
                break
    if not row:
        return False
    next_q = 1 if (quarantined or int(row["sticky_quarantined"])) else 0
    next_d = max(0, int(row["sticky_defaults"]) + max(0, int(add_defaults)))
    next_reason = reason.strip() if reason.strip() else str(row["sticky_reason"] or "")
    db.execute(
        "UPDATE human_nullifier_bindings "
        "SET sticky_quarantined=?, sticky_defaults=?, sticky_reason=? "
        "WHERE nullifier=?",
        (next_q, next_d, next_reason, row["nullifier"]),
    )
    db.commit()
    return True


def query_human_verified(db: sqlite3.Connection, wallet: str) -> dict:
    """Server-side truth for /api/hbs-standing & /api/human-verified."""
    w = (wallet or "").strip().lower()
    grant_count_row = db.execute(
        "SELECT COUNT(*) AS n FROM seat_grants WHERE wallet_address=?",
        (w,),
    ).fetchone()
    seat_grant_count = int(grant_count_row["n"]) if grant_count_row else 0

    active = db.execute(
        "SELECT * FROM human_nullifier_bindings WHERE active_wallet=?",
        (w,),
    ).fetchone()
    if active:
        quarantined = bool(active["sticky_quarantined"])
        return {
            "wallet": w,
            "verified_human": not quarantined,
            "active_binding": True,
            "rotated_away": False,
            "sticky_quarantined": quarantined,
            "sticky_defaults": int(active["sticky_defaults"]),
            "sticky_reason": str(active["sticky_reason"] or ""),
            "rotations_in_window": int(active["rotations_in_window"]),
            "nullifier_prefix": str(active["nullifier"])[:10],
            "seat_grant_count": seat_grant_count,
        }

    for cand in db.execute("SELECT * FROM human_nullifier_bindings").fetchall():
        try:
            prevs = json.loads(cand["previous_wallets_json"] or "[]")
        except Exception:
            prevs = []
        if any(isinstance(p, str) and p.lower() == w for p in prevs):
            return {
                "wallet": w,
                "verified_human": False,
                "active_binding": False,
                "rotated_away": True,
                "sticky_quarantined": bool(cand["sticky_quarantined"]),
                "sticky_defaults": int(cand["sticky_defaults"]),
                "sticky_reason": str(cand["sticky_reason"] or ""),
                "rotations_in_window": int(cand["rotations_in_window"]),
                "nullifier_prefix": str(cand["nullifier"])[:10],
                "seat_grant_count": seat_grant_count,
            }

    legacy_rows = db.execute(
        "SELECT nullifier FROM seat_grants WHERE wallet_address=?",
        (w,),
    ).fetchall()
    for sg in legacy_rows:
        bound_elsewhere = db.execute(
            "SELECT * FROM human_nullifier_bindings WHERE nullifier=?",
            (sg["nullifier"].lower(),),
        ).fetchone()
        if not bound_elsewhere:
            return {
                "wallet": w,
                "verified_human": True,
                "active_binding": True,
                "rotated_away": False,
                "sticky_quarantined": False,
                "sticky_defaults": 0,
                "sticky_reason": "",
                "rotations_in_window": 0,
                "nullifier_prefix": str(sg["nullifier"])[:10],
                "seat_grant_count": seat_grant_count,
            }

    return {
        "wallet": w,
        "verified_human": False,
        "active_binding": False,
        "rotated_away": False,
        "sticky_quarantined": False,
        "sticky_defaults": 0,
        "sticky_reason": "",
        "rotations_in_window": 0,
        "nullifier_prefix": None,
        "seat_grant_count": seat_grant_count,
    }


MAX_JSON_BODY_BYTES = 65536


def _read_json_body(handler, max_bytes=MAX_JSON_BODY_BYTES):
    hdrs = getattr(handler, "headers", None)
    raw_cl = hdrs.get("Content-Length", "0") if hdrs is not None else "0"
    try:
        n = int(raw_cl)
    except (TypeError, ValueError):
        return None, (400, {"error": "bad content-length"})
    if n < 0:
        return None, (400, {"error": "bad content-length"})
    if n > max_bytes:
        return None, (413, {"error": "body too large"})
    try:
        body = json.loads(handler.rfile.read(n).decode("utf-8"))
    except Exception:
        return None, (400, {"error": "invalid json"})
    return body, None


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _host_allowed(self):
        hdrs = getattr(self, "headers", None)
        if hdrs is None:
            return True
        host = hdrs.get("Host")
        if host is None:
            return True
        host_s = host.strip()
        if not host_s:
            return False
        if _LOOPBACK_HOST_RE.fullmatch(host_s):
            return True
        override = (os.environ.get("BILL_INDEX_ALLOW_HOST") or "").strip()
        if not override:
            return False
        if override in ("*", "1", "true", "TRUE"):
            return True
        host_only = (
            host_s.rsplit(":", 1)[0]
            if (not host_s.startswith("[") and ":" in host_s)
            else host_s
        )
        allowed = {item.strip().lower() for item in override.split(",") if item.strip()}
        return host_s.lower() in allowed or host_only.lower() in allowed

    def do_POST(self):
        if not self._host_allowed():
            return self._json(403, {"error": "forbidden host"})
        hdrs = getattr(self, "headers", None)
        if hdrs is not None and not self._authed():
            if hdrs.get("Origin") is not None or (hdrs.get("Sec-Fetch-Site") or "").strip().lower() == "cross-site":
                return self._json(403, {"error": "cross-origin POST requires bearer auth"})
        if self.path == "/api/track":
            # G2G-6 (analytics funnel): keyed event ingest. The BROWSER NEVER
            # HOLDS THE KEY - the Next /api/track route proxies server-side
            # (notify-route posture). ts is server-clock; client clocks lie.
            if not self._authed():
                return self._json(401, {"error": "bad write key"})
            body, err = _read_json_body(self, max_bytes=4096)
            if err is not None:
                return self._json(*err)
            return self._track_insert(body)
        if self.path == "/grants":
            return self._handle_grant()
        if self.path == "/bills/tx":
            return self._handle_tx_lane()
        if self.path != "/bills":
            return self._json(404, {"error": "not found"})
        body, err = _read_json_body(self)
        if err is not None:
            return self._json(*err)
        if not isinstance(body, dict):
            return self._json(400, {"error": "object required"})
        h = body.get("user_op_hash", "")
        if not HEX64.match(h):
            return self._json(400, {"error": "bad user_op_hash"})
        db = get_db()
        # insert pending row; resolve in background thread (202 semantics per W8)
        db.execute("""INSERT OR IGNORE INTO bill_index (user_op_hash, creator, token, chain_id,
                       synthetic, ingest_lane) VALUES (?,?,?,?,0,'userop')""",
                   (h.lower(), body.get("creator", ""), body.get("token", ""), int(body.get("chain_id", 4801))))
        db.commit()
        def _poll(h):
            try:
                resolve_userop(get_db(), h)
            except Exception as e:
                db2 = get_db()
                db2.execute("UPDATE bill_index SET status='error' WHERE user_op_hash=?", (h,))
                db2.commit()
        threading.Thread(target=_poll, args=(h.lower(),), daemon=True).start()
        return self._json(202, {"status": "accepted", "user_op_hash": h.lower()})

    def _handle_tx_lane(self):
        body, err = _read_json_body(self)
        if err is not None:
            return self._json(*err)
        if not isinstance(body, dict):
            return self._json(400, {"error": "object required"})
        th = body.get("tx_hash", "")
        if not HEX64.match(th):
            return self._json(400, {"error": "bad tx_hash"})
        try:
            rec = _rpc("eth_getTransactionReceipt", [th])
        except Exception as e:
            return self._json(502, {"error": f"rpc: {e}"})
        if not rec or rec.get("status") not in ("0x1", "0x01"):
            return self._json(422, {"error": "no receipt or failed tx"})
        logs = [l for l in rec["logs"]
                if l["address"].lower() in FACTORIES
                and l["topics"][0].lower() == BILLCREATED_TOPIC0]
        db = get_db()
        d = decode_billcreated(logs[0]) if logs else None
        # SR-KP-A1 watcher, SR-003 F12 widened (t_m4_p01a): the FULL lifecycle
        # (all six P0.1a topics) ingests through the shared lane-agnostic
        # _ingest_settlement_logs; ledger UNIQUE(tx_hash, log_index) makes
        # repeat POSTs idempotent and the rowcount-guard forbids double count.
        known = {r[0].lower() for r in
                 db.execute("SELECT bill_address FROM bill_index WHERE bill_address IS NOT NULL")}
        if d:
            known.add(d["bill"].lower())
        slogs = [l for l in rec["logs"]
                 if l.get("topics") and len(l["topics"]) > 1
                 and l["topics"][0].lower() in SETTLEMENT_TOPICS
                 and l["address"].lower() in known]
        blk = rec.get("blockNumber")
        block = int(blk, 16) if blk else None
        try:
            _, n_settle = _ingest_settlement_logs(db, rec["logs"], known, th, block)
        except sqlite3.Error as e:
            db.rollback()
            return self._json(503, {"error": f"settlement write failed: {e}"})
        if not logs and not slogs:
            return self._json(422, {"error": "no BillCreated/SettlementExecuted in receipt"})
        if not d:
            return self._json(200, {"settlements_recorded": n_settle, "tx_hash": th})
        existing = db.execute("SELECT * FROM bill_index WHERE bill_address=?", (d["bill"],)).fetchone()
        if existing:
            return self._json(200, dict(existing))
        # SR-KP-A2 (Flux ruling 2026-11-19, issue #17): a concurrent writer on
        # the same bill must never escape as IntegrityError/TypeError — that
        # killed the handler thread mid-response and the client saw
        # RemoteDisconnected (T13 class). Wrap, roll back, reconcile by read.
        try:
            db.execute(TX_LANE_INSERT_SQL,
                       (th, d["bill"], d["creator"], d["token"], d["seatCount"]))
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()  # lost the race; winner's row is authoritative
        except sqlite3.Error as e:  # never die silently on the socket
            db.rollback()
            return self._json(503, {"error": f"tx-lane write failed: {e}"})
        row = db.execute("SELECT * FROM bill_index WHERE bill_address=?",
                         (d["bill"],)).fetchone()
        if not row:
            return self._json(503, {"error": "tx-lane write lost; retry"})
        return self._json(201, dict(row))

    def _authed(self):
        raw = (self.headers.get("Authorization") or "").strip()
        if raw[:7].lower() != "bearer ":
            return False
        got = raw[7:].strip()
        if not got:
            return False
        try:
            expected = _write_key()
        except OSError:
            return False
        return bool(expected) and hmac.compare_digest(
            got.encode("utf-8"), expected.encode("utf-8")
        )

    def _handle_grant(self):
        """W10 P1.1 ingest: verified-proof rows land ONLY through this writer
        (single-writer invariant, correction #4). Cryptographic gate (keccak
        signal_hash assert) already passed upstream in /api/verify-proof; this
        re-checks structure + format binding and enforces ledger keys."""
        if not self._authed():
            return self._json(401, {"error": "bad write key"})
        b, err = _read_json_body(self)
        if err is not None:
            return self._json(*err)
        if not isinstance(b, dict):
            return self._json(400, {"error": "object required"})
        rp, nonce = b.get("rp_id", ""), b.get("nonce", "")
        nul, sig = b.get("nullifier", ""), (b.get("signal") or "")
        wallet, bill = b.get("wallet_address", "").lower(), b.get("bill_address", "").lower()
        if not RP_ID_RE.match(rp):
            return self._json(400, {"error": "bad rp_id"})
        if not HEX64.match(nonce):
            return self._json(400, {"error": "bad nonce"})
        if not HEX64.match(nul):
            return self._json(400, {"error": "bad nullifier"})
        if not (ADDR_RE.match(wallet) and ADDR_RE.match(bill)):
            return self._json(400, {"error": "bad wallet/bill address"})
        parts = sig.split(":")
        if len(parts) != 2 or parts[0].lower() != bill or parts[1].lower() != wallet:
            return self._json(400, {"error": "signal must be bill:wallet (exact)"})
        db = get_db()
        try:
            db.execute("INSERT INTO idkit_verifications (rp_id, nonce, nullifier, signal_hash, action, protocol_version, bill_address) VALUES (?,?,?,?,?,?,?)",
                       (rp, nonce.lower(), nul.lower(), (b.get("signal_hash") or "").lower(),
                        b.get("action", ""), b.get("protocol_version", ""), bill))
        except sqlite3.IntegrityError:
            # CRITICAL: the failed INSERT left an implicit transaction open;
            # without rollback this connection holds a write lock and the next
            # request dies with 'database is locked' (correction #4, live-caught
            # in the 2026-11-16 /grants matrix — case 4 poisoned case 5).
            db.rollback()
            return self._json(409, {"error": "nonce already used (replay)"})
        # 1) Reject if `wallet` is already bound to a DIFFERENT human nullifier on this bill.
        wallet_owner = db.execute(
            "SELECT nullifier FROM seat_grants WHERE bill_address=? AND wallet_address=?",
            (bill, wallet),
        ).fetchone()
        if wallet_owner and wallet_owner["nullifier"].lower() != nul.lower():
            db.rollback()
            return self._json(409, {"error": "wallet already seated by a different human"})
        g_code, g_res = bind_or_rotate_global_nullifier(db, nul.lower(), wallet, commit=False)
        if g_code != 200:
            db.rollback()
            return self._json(g_code, g_res)
        # 2) Check if this human `nullifier` already holds a grant on this bill (re-grant or SC-2 wallet rotation).
        existing_nul = db.execute(
            "SELECT wallet_address FROM seat_grants WHERE bill_address=? AND nullifier=?",
            (bill, nul.lower()),
        ).fetchone()
        if existing_nul:
            prev_wallet = existing_nul["wallet_address"].lower()
            if prev_wallet == wallet:
                db.commit()  # keep the ledger row: this human really did re-verify
                return self._json(200, {"status": "already_granted", "bill": bill, "wallet": wallet})
            try:
                db.execute(
                    "UPDATE seat_grants SET wallet_address=?, signal=?, verified_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') "
                    "WHERE bill_address=? AND nullifier=?",
                    (wallet, f"{bill}:{wallet}", bill, nul.lower()),
                )
            except sqlite3.IntegrityError:
                db.rollback()
                return self._json(409, {"error": "wallet already seated by a different human"})
            db.commit()
            return self._json(
                200,
                {
                    "status": "rotated",
                    "bill": bill,
                    "wallet": wallet,
                    "previous_wallet": prev_wallet,
                    "nullifier": nul.lower(),
                },
            )
        try:
            db.execute("INSERT INTO seat_grants (bill_address, nullifier, wallet_address, signal) VALUES (?,?,?,?)",
                       (bill, nul.lower(), wallet, f"{bill}:{wallet}"))
        except sqlite3.IntegrityError:
            db.rollback()
            return self._json(409, {"error": "wallet already seated by a different human"})
        db.commit()
        return self._json(200, {"status": "granted", "bill": bill, "wallet": wallet, "nullifier": nul.lower()})

    def _apply_overlay(self, db, bill, index_rows, out):
        """OVERLAY-1 (§7.4): annotate a settlement response with the chain
        probe result. DEFECT -> chain rows replace the served summary rows
        (and claims where the surface has them); OK/UNCHECKED -> index rows
        stand. Env-disabled: response shape is byte-identical to pre-OVERLAY."""
        integrity, payload, defects = _overlay_check(db, bill, index_rows)
        if integrity is None or payload is None:  # env-disabled: pre-OVERLAY shape
            return out
        out["integrity"] = integrity
        if integrity == "UNCHECKED":
            out["chain"] = payload
            return out
        out["chain"] = {"escrow_balance": payload["escrow_balance"],
                        "n_settlements": payload["n_settlements"]}
        if integrity == "DEFECT":
            out["defects"] = defects
            out["settlements"] = payload["settlements"]
            if "claims" in out:
                out["claims"] = payload["claims"]
        return out

    def _handle_health(self):
        """Track A #8: liveness/readiness probe. Local-only by design — never
        touches RPC or the userop API, so upstream flakiness can't poison
        health. Auth-free: exposes counters and uptime only, no secrets."""
        db = get_db()
        return self._json(200, {
            "status": "ok",
            "service": "bill_index",
            "chain_id": 4801,
            "uptime_s": round(time.time() - SERVER_START, 1),
            "db": "ok",
            "bills_indexed": db.execute("SELECT COUNT(*) FROM bill_index").fetchone()[0],
            "bills_resolved": db.execute(
                "SELECT COUNT(*) FROM bill_index WHERE status='success'").fetchone()[0],
            "seat_grants": db.execute("SELECT COUNT(*) FROM seat_grants").fetchone()[0],
            "verifications": db.execute("SELECT COUNT(*) FROM idkit_verifications").fetchone()[0],
            "settlements": db.execute("SELECT COUNT(*) FROM settlements").fetchone()[0],
            # W2.5-2: scan-lane checkpoint (None until the first watch pass).
            "last_indexed_block": _meta_get(db, "last_indexed_block"),
            # OVERLAY-1 config token (no RPC touched — health stays local-only).
            "overlay": "on" if OVERLAY_ENABLED else "off",
        })

    SOURCES = ("n1", "n2a", "n2b", "n2c", "n3a", "n3b",
               "organic", "share", "notify_sent")
    KINDS = ("open", "action", "notify_sent")

    def _track_insert(self, body):
        if not isinstance(body, dict):
            return self._json(400, {"error": "object required"})
        kind = body.get("kind", "")
        source = body.get("source", "")
        if kind not in self.KINDS or source not in self.SOURCES:
            return self._json(400, {"error": "kind/source not whitelisted"})
        bill = (body.get("bill") or "").lower()
        wallet = (body.get("wallet") or "").lower()
        if bill and not ADDR_RE.match(bill):
            return self._json(400, {"error": "bad bill"})
        if wallet and not ADDR_RE.match(wallet):
            return self._json(400, {"error": "bad wallet"})
        db = get_db()
        db.execute("INSERT INTO app_events (ts, kind, source, bill_id, wallet) VALUES (?,?,?,?,?)",
                   (int(time.time()), kind, source, bill or None, wallet or None))
        # 90-day retention, cheap prune every insert (dev-scale volumes)
        db.execute("DELETE FROM app_events WHERE ts < ? - 90*86400", (int(time.time()),))
        db.commit()
        return self._json(201, {"ok": True})

    def _handle_funnel(self):
        """GET /api/funnel?days=7 -> aggregate-only open-rate view (auth-free
        like /api/grants: numbers, never raw rows; no wallet ever returned)."""
        qs = self.path.split("?", 1)[1] if "?" in self.path else ""
        params = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
        try:
            days = max(1, min(30, int(params.get("days", "7"))))
        except ValueError:
            return self._json(400, {"error": "bad days"})
        since = int(time.time()) - days * 86400
        db = get_db()
        def grp(kind):
            rows = db.execute(
                "SELECT source, count(*) c FROM app_events WHERE kind=? AND ts>=? GROUP BY source",
                (kind, since)).fetchall()
            return {r["source"]: r["c"] for r in rows}
        opens = grp("open")
        sent = grp("notify_sent")
        funnel = {}
        for src in ("n1", "n2a", "n2b", "n2c", "n3a", "n3b"):
            s_n = sent.get(src, 0)
            o_n = opens.get(src, 0)
            funnel[src] = {"sent": s_n, "opens": o_n,
                           "open_rate": round(o_n / s_n, 4) if s_n else None}
        badge_eligible = any(v["open_rate"] is not None and v["open_rate"] >= 0.15
                             for v in funnel.values())
        return self._json(200, {"days": days, "funnel": funnel,
                                "organic_opens": opens.get("organic", 0),
                                "share_opens": opens.get("share", 0),
                                "badge_bar_15pct_any": badge_eligible})

    def _handle_deadlines(self):
        """ENGINE-65 GET /api/settlements/deadlines — aggregate-only
        (SR-RV-A1, same posture as /api/funnel): counts + per-bill timeout
        masks; wallet addresses NEVER appear in the payload."""
        now = int(time.time())
        db = get_db()
        one = lambda q, *a: db.execute(q, a).fetchone()["c"] if a else db.execute(q).fetchone()["c"]  # noqa: E731
        bills = [{"bill": r["bill_id"], "settlement": int(r["settlement_id"]),
                  "past_due": 1 if r["max_hold_until"] < now else 0,
                  "escalated": r["escalated"], "refunded": r["refunded_seen"]}
                 for r in db.execute(
                     "SELECT bill_id, settlement_id, max_hold_until, escalated,"
                     " refunded_seen FROM settlement_deadlines"
                     " ORDER BY max_hold_until LIMIT 50")]
        return self._json(200, {
            "total_tracked": one("SELECT count(*) c FROM settlement_deadlines"),
            "open": one("SELECT count(*) c FROM settlement_deadlines d WHERE"
                        " d.refunded_seen=0 AND EXISTS (SELECT 1 FROM settlements s"
                        " WHERE s.bill_id=d.bill_id AND s.settlement_id=d.settlement_id"
                        " AND s.settled_at IS NULL)"),
            "past_max_hold": one("SELECT count(*) c FROM settlement_deadlines"
                                 " WHERE max_hold_until < ?", now),
            "escalated": one("SELECT count(*) c FROM settlement_deadlines"
                             " WHERE escalated=1"),
            "refunded_seen": one("SELECT count(*) c FROM settlement_deadlines"
                                 " WHERE refunded_seen=1"),
            "bills": bills})

    def _qp(self):
        qs = self.path.split("?", 1)[1] if "?" in self.path else ""
        return dict(p.split("=", 1) for p in qs.split("&") if "=" in p)

    def _handle_bills_for(self):
        """RANK15 (t_64696f38 audit leg 3): GET /api/bills-for?address=0x<wallet>
        -> address-keyed bill trail. Shape mirrors the miniapp local lane
        exactly ({address, bills:[{bill_id,status,amount_units,tx_hash}], count}).
        SR-RV-A1 read posture: table-missing degrades to empty list at 200."""
        addr = self._qp().get("address", "").lower()
        if not ADDR_RE.match(addr):
            return self._json(400, {"error": "address must be 0x + 40 hex"})
        db = get_db()
        bills, seen = [], set()
        try:
            rows = db.execute(
                "SELECT s.bill_id, s.total_amount AS amount_units, s.tx_hash,"
                " s.settled_at, s.fully_confirmed_at, s.refunded"
                " FROM settlements s WHERE EXISTS (SELECT 1 FROM seat_grants g"
                "  WHERE lower(g.bill_address)=lower(s.bill_id)"
                "  AND lower(g.wallet_address)=?)"
                " OR EXISTS (SELECT 1 FROM bill_index b"
                "  WHERE lower(b.bill_address)=lower(s.bill_id)"
                "  AND lower(b.creator)=? AND b.status='success')"
                " ORDER BY COALESCE(s.settled_at, s.fully_confirmed_at) DESC,"
                "  s.settlement_id DESC", (addr, addr)).fetchall()
            for r in rows:
                bid = str(r["bill_id"]).lower()
                if bid in seen:
                    continue  # latest settlement per bill only
                seen.add(bid)
                if r["refunded"]:
                    st = "refunded"
                elif r["settled_at"] is not None:
                    st = "executed"
                elif r["fully_confirmed_at"] is not None:
                    st = "fully_confirmed"
                else:
                    st = "initiated"
                bills.append({"bill_id": bid, "status": st,
                              "amount_units": r["amount_units"], "tx_hash": r["tx_hash"]})
        except sqlite3.Error:
            pass  # pre-bootstrap DB: fresh legs below still answer
        try:
            for r in db.execute(
                    "SELECT lower(bill_address) b FROM bill_index"
                    " WHERE lower(creator)=? AND status='success'"
                    " AND bill_address IS NOT NULL", (addr,)):
                if r["b"] not in seen:
                    seen.add(r["b"])
                    # #366: an event-less Router self-rescue has no ledger row;
                    # let cached chain truth compose the terminal status word.
                    bills.append({"bill_id": r["b"],
                                  "status": _overlay_terminal_status(r["b"]) or "created",
                                  "amount_units": None, "tx_hash": None})
            for r in db.execute(
                    "SELECT lower(bill_address) b FROM seat_grants"
                    " WHERE lower(wallet_address)=?", (addr,)):
                if r["b"] not in seen:
                    seen.add(r["b"])
                    bills.append({"bill_id": r["b"],
                                  "status": _overlay_terminal_status(r["b"]) or "joined",
                                  "amount_units": None, "tx_hash": None})
        except sqlite3.Error:
            pass
        return self._json(200, {"address": addr, "bills": bills,
                                "count": len(bills), "via": "indexer"})

    def _handle_claims_addr(self):
        """RANK15 (t_64696f38 audit leg 3): GET /api/claims?address=0x<wallet>
        -> wallet's unclaimed pull pool across indexed bills. Membership math
        and emission shape mirror the miniapp local lane; bill-level pool only,
        per-seat payout never fabricated (chain-side)."""
        addr = self._qp().get("address", "").lower()
        if not ADDR_RE.match(addr):
            return self._json(400, {"error": "address must be 0x + 40 hex"})
        db = get_db()
        claims = []
        try:
            rows = db.execute(
                "SELECT s.bill_id AS bill, s.settlement_id,"
                " (s.total_amount - s.claimed_amount) AS unclaimed_units,"
                " s.settled_at FROM settlements s"
                " WHERE s.refunded=0 AND s.settled_at IS NOT NULL"
                "  AND (s.total_amount - s.claimed_amount) > 0"
                "  AND EXISTS (SELECT 1 FROM seat_grants g"
                "   WHERE lower(g.bill_address)=lower(s.bill_id)"
                "   AND lower(g.wallet_address)=?)"
                "  AND NOT EXISTS (SELECT 1 FROM seat_claims c"
                "   WHERE lower(c.bill_id)=lower(s.bill_id)"
                "   AND c.settlement_id=s.settlement_id"
                "   AND lower(c.wallet)=?)"
                " ORDER BY s.bill_id, s.settlement_id", (addr, addr)).fetchall()
            claims = [{"bill": str(r["bill"]).lower(),
                       "settlement_id": r["settlement_id"],
                       "unclaimed_units": r["unclaimed_units"],
                       "settled_at": r["settled_at"]} for r in rows]
        except sqlite3.Error:
            return self._json(200, {"address": addr, "claims": [], "count": 0,
                                    "bill_count": 0, "total_unclaimed_units": 0,
                                    "indexed": False,
                                    "note": "settlements/seat_claims index not built yet"})
        total = sum(c["unclaimed_units"] or 0 for c in claims)
        return self._json(200, {"address": addr, "claims": claims,
                                "count": len(claims),
                                "bill_count": len({c["bill"] for c in claims}),
                                "total_unclaimed_units": total, "indexed": True})

    def _handle_human_verified(self):
        parsed = urllib.parse.urlparse(self.path)
        qp = urllib.parse.parse_qs(parsed.query)
        wallet = (qp.get("wallet") or [""])[0].strip().lower()
        if not ADDR_RE.match(wallet):
            return self._json(400, {"error": "bad wallet"})
        return self._json(200, query_human_verified(get_db(), wallet))

    def do_GET(self):
        if not self._host_allowed():
            return self._json(403, {"error": "forbidden host"})
        hdrs = getattr(self, "headers", None)
        if hdrs is not None and (hdrs.get("Sec-Fetch-Site") or "").strip().lower() == "cross-site":
            return self._json(403, {"error": "cross-site GET forbidden"})
        if self.path.startswith("/api/human-verified"):
            return self._handle_human_verified()
        if self.path.startswith("/api/funnel"):
            return self._handle_funnel()
        if self.path.startswith("/api/bills-for"):
            return self._handle_bills_for()
        if self.path.startswith("/api/claims"):
            return self._handle_claims_addr()
        if self.path == "/health":
            return self._handle_health()
        if self.path.startswith("/api/grants"):
            # M4-1a (t_3aed711f, Flux GO 2026-11-20): auth-free bill-scoped
            # grants READ view - same SR-RV-A1 posture as /api/settlements.
            # The keyed /grants lane (write + authenticated read) is untouched.
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            bill = dict(p.split("=", 1) for p in qs.split("&") if "=" in p).get("bill", "").lower()
            if not ADDR_RE.match(bill):
                return self._json(400, {"error": "bad bill"})
            db = get_db()
            rows = db.execute("SELECT wallet_address, nullifier, verified_at FROM seat_grants WHERE bill_address=?", (bill,)).fetchall()
            return self._json(200, {"grants": {r["wallet_address"]: {"nullifier": r["nullifier"], "verified_at": r["verified_at"]} for r in rows}})
        if self.path.startswith("/grants"):
            if not self._authed():
                return self._json(401, {"error": "bad write key"})
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            bill = dict(p.split("=", 1) for p in qs.split("&") if "=" in p).get("bill", "").lower()
            if not ADDR_RE.match(bill):
                return self._json(400, {"error": "bad bill"})
            db = get_db()
            rows = db.execute("SELECT wallet_address, nullifier, verified_at FROM seat_grants WHERE bill_address=?", (bill,)).fetchall()
            return self._json(200, {"grants": {r["wallet_address"]: {"nullifier": r["nullifier"], "verified_at": r["verified_at"]} for r in rows}})
        if self.path.startswith("/api/settlements/deadlines"):
            return self._handle_deadlines()
        if self.path.startswith("/api/settlements"):
            # M4-2 / issue #19 SR-RV-A1 (t_m4_p01a): canonical query-form read
            # GET /api/settlements?bill=0x<addr>&page=<n> — auth-free local
            # read (same posture as /health), paginated (page_size=20).
            # Malformed page/address -> 400; bill with no rows -> [] (200).
            qs = self.path.split("?", 1)[1] if "?" in self.path else ""
            qp = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
            bill = qp.get("bill", "").lower()
            if not ADDR_RE.match(bill):
                return self._json(400, {"error": "bad bill"})
            page = qp.get("page", "1")
            if not re.fullmatch(r"[1-9][0-9]*", page):
                return self._json(400, {"error": "bad page"})
            pno = int(page)
            off = (pno - 1) * SETTLEMENTS_PAGE_SIZE
            db = get_db()
            # OVERLAY-1: compare against the FULL bill summary set (not the
            # page window) — chain truth is window-independent; page slice is
            # derived in Python from the same read (kills the COUNT(*) leg).
            full = [dict(r) for r in db.execute(
                "SELECT * FROM settlements WHERE lower(bill_id)=? ORDER BY settlement_id",
                (bill,))]
            srows = full[off:off + SETTLEMENTS_PAGE_SIZE]
            erows = [dict(r) for r in db.execute(
                "SELECT settlement_id, event, tx_hash, log_index, block, seat_id,"
                " wallet, amount, at_ts, recorded_at FROM settlement_events"
                " WHERE lower(bill_id)=? ORDER BY block, log_index LIMIT ? OFFSET ?",
                (bill, SETTLEMENTS_PAGE_SIZE, off))]
            out = self._apply_overlay(db, bill, full, {
                "bill": bill, "page": pno, "page_size": SETTLEMENTS_PAGE_SIZE,
                "total_settlements": len(full),
                "total_events": db.execute(
                    "SELECT COUNT(*) FROM settlement_events WHERE lower(bill_id)=?", (bill,)).fetchone()[0],
                "settlements": srows, "events": erows,
            })
            return self._json(200, out)
        if self.path.startswith("/settlements/"):
            # SR-003 F12 (t_m4_p01a): per-bill lifecycle readout — summary rows
            # (additive parity cols) + append-only event ledger. W2.5-2: plus
            # per-seat SeatClaimed state (P0.1a pull-claim mirror). Auth-free
            # and local-only, same posture as /health.
            bill = self.path.split("?", 1)[0].split("/")[-1].lower()
            if not ADDR_RE.match(bill):
                return self._json(400, {"error": "bad bill"})
            db = get_db()
            rows = [dict(r) for r in db.execute(
                "SELECT * FROM settlements WHERE lower(bill_id)=? ORDER BY settlement_id",
                (bill,))]
            events = [dict(e) for e in db.execute(
                "SELECT settlement_id, event, tx_hash, log_index, block, block_hash,"
                " seat_id, wallet, amount, at_ts, recorded_at FROM settlement_events"
                " WHERE bill_id=? ORDER BY block, log_index", (bill,))]
            claims = [dict(c) for c in db.execute(
                "SELECT settlement_id, seat_id, wallet, amount, tx_hash, log_index,"
                " block, claimed_at FROM seat_claims WHERE bill_id=?"
                " ORDER BY settlement_id, seat_id", (bill,))]
            out = self._apply_overlay(db, bill, rows, {"bill": bill, "settlements": rows,
                                                       "events": events, "claims": claims})
            return self._json(200, out)
        if not self.path.startswith("/bills/by-userop/"):
            return self._json(404, {"error": "not found"})
        h = self.path.split("?", 1)[0].split("/")[-1].lower()
        if not HEX64.match(h):
            return self._json(400, {"error": "bad user_op_hash"})
        db = get_db()
        row = db.execute("SELECT * FROM bill_index WHERE user_op_hash=?", (h,)).fetchone()
        if not row:
            return self._json(404, {"user_op_hash": h, "status": "unknown"})
        out = dict(row)
        out["bill_address"] = out["bill_address"]  # only source the UI may use
        return self._json(200, out)

    def log_message(self, fmt, *args):
        pass


def self_test():
    """Decode-path test against live smoke tx (no userOpHash available in artifacts)."""
    tx = "0xdbd8dd14884d97231a9e8e89da99ec9ca26746a02a9d6dcdc911fb3cfd7d14cd"
    expected_bill = "0x" + "db8e84c552954862bda7e0e8cc5571356b0eddc5"
    rec = _rpc("eth_getTransactionReceipt", [tx])
    logs = [l for l in rec["logs"] if l["address"].lower() == FACTORY and l["topics"][0].lower() == BILLCREATED_TOPIC0]
    assert len(logs) == 1, f"expected 1 factory log, got {len(logs)}"
    d = decode_billcreated(logs[0])
    assert d["bill"].lower() == expected_bill.lower(), f"bill mismatch: {d['bill']}"
    assert d["seatCount"] == 1, f"seatCount mismatch: {d['seatCount']}"
    # storage + endpoint-shape test (no network)
    db = get_db()
    db.execute("INSERT OR IGNORE INTO bill_index (user_op_hash, creator, token) VALUES (?,?,?)",
               ("0x" + "ab" * 32, "test_creator", "test_token"))
    db.commit()
    row = db.execute("SELECT status FROM bill_index WHERE user_op_hash=?", ("0x" + "ab" * 32,)).fetchone()
    assert row["status"] == "pending"
    # t_0588553b regression: exercise the tx-lane 201 INSERT with the handler's
    # exact 5 bindings (bill_address is UNIQUE -> fresh random probe bill; the
    # probe row is deleted so the canonical ledger keeps zero residue).
    probe_tx, probe_bill = "0x" + os.urandom(32).hex(), "0x" + os.urandom(20).hex()
    db.execute(TX_LANE_INSERT_SQL, (probe_tx, probe_bill, "selftest", "selftest", 1))
    p = db.execute("SELECT status, ingest_lane, chain_id, seat_count, synthetic"
                   " FROM bill_index WHERE tx_hash=?", (probe_tx,)).fetchone()
    assert p["status"] == "success" and p["ingest_lane"] == "tx" and p["chain_id"] == 4801 \
        and p["seat_count"] == 1 and p["synthetic"] == 0, dict(p)
    db.execute("DELETE FROM bill_index WHERE tx_hash=?", (probe_tx,))
    db.commit()
    assert db.execute("SELECT COUNT(*) FROM bill_index WHERE tx_hash=?", (probe_tx,)).fetchone()[0] == 0
    # SR-003 F12 parity probe (t_m4_p01a): synthetic full lifecycle (Initiated,
    # 2x SeatConfirmed, FullyConfirmed, Executed, 2x SeatPayoutClaimed) on a
    # fresh probe bill, ingested TWICE through the shared watcher to pin the
    # rowcount-guard: replay must add zero ledger rows and zero summary deltas.
    pbill, ptx = "0x" + os.urandom(20).hex(), "0x" + os.urandom(32).hex()
    db.execute("INSERT OR IGNORE INTO bill_index (user_op_hash, bill_address, creator)"
               " VALUES (?,?,?)", ("0x" + os.urandom(32).hex(), pbill, "selftest"))
    _w = lambda i: hex(i)[2:].rjust(64, "0")
    n2t = {v: k for k, v in SETTLEMENT_TOPICS.items()}
    logs = [
        {"address": pbill, "topics": [n2t["SettlementInitiated"], "0x7"],
         "data": "0x" + _w(1500000) + _w(3), "logIndex": "0x0"},
        {"address": pbill, "topics": [n2t["SeatConfirmed"], "0x7", "0x1"], "logIndex": "0x1"},
        {"address": pbill, "topics": [n2t["SeatConfirmed"], "0x7", "0x2"], "logIndex": "0x2"},
        {"address": pbill, "topics": [n2t["SettlementFullyConfirmed"], "0x7"],
         "data": "0x" + _w(1700000000), "logIndex": "0x3"},
        {"address": pbill, "topics": [n2t["SeatPayoutClaimed"], "0x7", "0x1", "0x" + "11" * 20],
         "data": "0x" + _w(500000), "logIndex": "0x4"},
        {"address": pbill, "topics": [n2t["SettlementExecuted"], "0x7"],
         "data": "0x" + _w(1500000) + _w(1700000100), "logIndex": "0x5"},
        {"address": pbill, "topics": [n2t["SeatPayoutClaimed"], "0x7", "0x2", "0x" + "22" * 20],
         "data": "0x" + _w(500000), "logIndex": "0x6"},
    ]
    known_p = {pbill.lower()}
    got = _ingest_settlement_logs(db, logs, known_p, ptx, 999)
    assert got == (7, 1), f"parity pass1 expected (7,1), got {got}"
    got2 = _ingest_settlement_logs(db, logs, known_p, ptx, 999)
    assert got2 == (0, 0), f"parity replay expected (0,0), got {got2}"
    s = db.execute("SELECT claimed_count, claimed_amount, refunded, total_amount,"
                   " fully_confirmed_at, settled_at, initiated_block"
                   " FROM settlements WHERE bill_id=?", (pbill,)).fetchone()
    assert s["claimed_count"] == 2 and s["claimed_amount"] == 1000000 \
        and s["total_amount"] == 1500000 and s["settled_at"] == 1700000100 \
        and s["fully_confirmed_at"] == 1700000000 and s["initiated_block"] == 999, dict(s)
    e = db.execute("SELECT amount, wallet FROM settlement_events WHERE event="
                   "'SeatPayoutClaimed' AND seat_id=2").fetchone()
    assert e["amount"] == 500000 and e["wallet"] == "0x" + "22" * 20, dict(e)
    # W2.5-2 probes (offline): per-seat SeatClaimed mirror + checkpoint KV.
    sc = db.execute("SELECT seat_id, wallet FROM seat_claims WHERE bill_id=?"
                    " ORDER BY seat_id", (pbill,)).fetchall()
    assert [dict(r) for r in sc] == [{"seat_id": 1, "wallet": "0x" + "11" * 20},
                                     {"seat_id": 2, "wallet": "0x" + "22" * 20}], [dict(r) for r in sc]
    assert db.execute("SELECT COUNT(*) FROM seat_claims WHERE bill_id=?",
                      (pbill,)).fetchone()[0] == 2, "claim replay must not duplicate seats"
    _meta_set(db, "selftest_probe", "x")
    assert _meta_get(db, "selftest_probe") == "x"
    db.execute("DELETE FROM indexer_state WHERE key='selftest_probe'")
    db.commit()
    db.execute("DELETE FROM settlement_events WHERE bill_id=?", (pbill,))
    db.execute("DELETE FROM settlements WHERE bill_id=?", (pbill,))
    db.execute("DELETE FROM seat_claims WHERE bill_id=?", (pbill,))
    db.execute("DELETE FROM bill_index WHERE bill_address=?", (pbill,))
    db.commit()
    assert db.execute("SELECT COUNT(*) FROM settlement_events WHERE bill_id=?",
                      (pbill,)).fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM seat_claims WHERE bill_id=?",
                      (pbill,)).fetchone()[0] == 0
    # OVERLAY-1 offline probes (t_cead034d): selector table sanity + Settlement
    # struct decode vector built against the exact TandaBillV2.sol:56-67 layout
    # (9 head words, payouts tail at offset 9*32, mask 0b101 -> popcount 2).
    _verify_overlay_selectors()
    _vec = (_w(1500000) + _w(9 * 32) + _w(1700000100) + _w(1700000000)
            + _w(0b111) + _w(0b111) + _w(0b101) + _w(1700000050) + _w(0)
            + _w(3) + _w(500000) + _w(600000) + _w(900000))
    _d0 = _decode_settlement_ret("0x" + _vec)
    assert _d0 is not None, "vector head must decode"
    assert _d0["total_amount"] == 1500000 and _d0["settled_at"] == 1700000100 \
        and _d0["initiated_at"] == 1700000000 and _d0["expected_mask"] == 0b111 \
        and _d0["claimed_mask"] == 0b101 and _d0["claimed_mask"].bit_count() == 2 \
        and _d0["fully_confirmed_at"] == 1700000050 and _d0["refunded"] is False \
        and _d0["payouts"] == [500000, 600000, 900000], _d0
    assert _decode_settlement_ret("0x" + _vec[:8 * 64]) is None, "short head must reject"
    print("SELF_TEST PASS: decode matches DEPLOY_RECEIPT_V2 smoke bill byte-exact; "
          "storage OK; tx-lane 201 INSERT prepares with 5/5 bindings; "
          "SR-003 F12 lifecycle parity + replay idempotency OK; "
          "W2.5-2 seat_claims mirror + indexer_state checkpoint OK (probe rows cleaned); "
          "OVERLAY-1 selector table + Settlement struct decode vector OK")
    return d


if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        self_test()
    elif "--scan-once" in sys.argv:
        # W2.5-2: single hardened pass (restart-from-checkpoint entrypoint).
        # Stdout = exactly one JSON summary line (machine-checked by tests/ops).
        print(json.dumps(scan_pass(get_db())))
    else:
        get_db()
        PORT = int(__import__("os").environ.get("BILL_INDEX_PORT", "8096"))  # W10: match miniapp BILL_INDEX_URL default; 8091 was drift-bait
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
        if os.environ.get("BILL_INDEX_WATCH") == "1":
            threading.Thread(target=watch_loop, kwargs={"stop": WATCH_STOP},
                             daemon=True, name="bill-index-watch").start()
        print(f"bill_index service on http://127.0.0.1:{PORT} "
              f"(GET /health, POST /bills, GET /bills/by-userop/{'{hash}'}, "
              f"watch={'on' if os.environ.get('BILL_INDEX_WATCH') == '1' else 'off'})")
        srv.serve_forever()
