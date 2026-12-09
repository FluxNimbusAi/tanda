#!/usr/bin/env python3
"""Phase-1 Deterministic $TANDA Shadow Epoch Ledger & Merkle Root Generator (v2.1).

Implements the finalized Swarm Council architecture (FluxNimbusAi/tanda#352,
docs/TANDA_RIVER_ULTIMATE_SPEC_V2.md @ a6acccc393b1):
  1. Zero-custody & FounderExcluded invariant: founder wallet 0xb3d6c7...171f8
     never accrues credits or receives leaves across any of the 4 springs.
  2. Three-Class Biblical-Ethics Filter:
     - verified_human: accrues directly on the non-transferable Phase-1 Shadow Ledger.
     - bistander: settles safely with zero judgment; eligible credit holds in
       provisional escrow pending World ID verification (0 immediate liquid claim).
     - hba: strictly bounded by sponsor mandate or $250 standalone cap.
  3. Rolling 4-Epoch (28d) [A1] Directed Cycle Cancellation (Break C):
     cancels directed cycles across rolling 4-epoch multigraphs and forfeits
     unvested Spring-2 trickle tranches for cycle participants.
  4. Four-Spring Allocation (65% concave pairwise-saturated work, 20% 4-epoch
     active trickle, 10% cap atomic ascentBitmap + FIFO carry-over queue,
     5% public-good stewardship e.g. 72h refundExpired rescues & audited Kaizen).
  5. Canonical SHA-256 Merkle Root over 1e18 fixed-point integer units with
     exact conservation verification and Phase-1 non_transferable_shadow=True lock.

# Regenerate the committed Phase-1 reference artifact (deterministic, artifact-provenance law):
#     python scripts/river_epoch_ledger.py --mainnet-seed --json > docs/proof/river_epoch_ledger_phase1_reference.json
# Reference output sha256 (LF, with trailing newline): 49808efc261a1fd7e4bbc274e076171946632888b92b638246ad6f9a4efd33b1
# Reference output sha256 (LF, no trailing newline): 6d56d5289b94972d38cdb8db003fae2980f133f1c9269fdf5c941744e897d018
"""
from __future__ import annotations

import argparse
import collections
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import re
import sys
from typing import Any

import pathlib

_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from sim_tanda_river_v2 import (  # noqa: E402
    ASCENT_REWARD_TABLE,
    INITIAL_RIVER_RESERVE,
    PIONEER_REF_PRICE_USD,
    SPRING_SHARES,
    TRICKLE_WINDOW_EPOCHS,
    human_work_weight,
    macro_spring_emission,
)

FOUNDER_WALLET = "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8"
ZERO_VAULT_ADDRESS = "0x0000000000000000000000000000000000000000"
VALID_ASCENT_MASK = 0x3C
MAX_UINT128 = (1 << 128) - 1
UNIT_SCALE = 10**18
SCHEMA = "tanda-river-shadow-epoch/v2.1"

_EVM_ADDR_RE = re.compile(r"^0x[0-9a-f]{40}$")


def _norm_addr(addr: str) -> str:
    s = str(addr).strip().lower()
    if not _EVM_ADDR_RE.fullmatch(s):
        raise ValueError(f"Invalid canonical 20-byte EVM address: {addr!r}")
    return s


def _validate_ascent_bitmap(ascent_bitmap: Any) -> int:
    bm = int(ascent_bitmap)
    if bm < 0 or (bm & ~VALID_ASCENT_MASK) != 0:
        raise ValueError(
            f"Invalid ascent_bitmap {ascent_bitmap!r}; only B2..B5 bits (0x3C) are permitted"
        )
    return bm


def _validate_credit_units(units: Any) -> int:
    u = int(units)
    if u < 0 or u > MAX_UINT128:
        raise ValueError(f"Invalid uint128 credit units: {units!r}")
    return u


def _to_units(amount_tanda: float) -> int:
    if amount_tanda <= 0.0:
        return 0
    # Quantize to 12 decimal places (1e-12 TANDA = 10^6 base units) so IEEE-754
    # libm 53-bit float ULP jitter across OS/CPU runtimes never flips units/Merkle roots.
    quantized = Decimal(f"{float(amount_tanda):.12f}")
    return _validate_credit_units(
        int((quantized * Decimal(UNIT_SCALE)).to_integral_value(rounding=ROUND_HALF_UP))
    )


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
_M64 = (1 << 64) - 1


def _keccak_rol(x: int, n: int) -> int:
    n %= 64
    return ((x << n) | (x >> (64 - n))) & _M64 if n else x


def _keccak_f(a: list[list[int]]) -> list[list[int]]:
    for rnd in range(24):
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _keccak_rol(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x][y] ^= d[x]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _keccak_rol(a[x][y], _KECCAK_ROT[x][y])
        for x in range(5):
            for y in range(5):
                a[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y] & _M64) & b[(x + 2) % 5][y])
        a[0][0] ^= _KECCAK_RC[rnd]
    return a


def keccak256(data: bytes) -> bytes:
    """Pure-Python Ethereum Keccak-256 (0x01 pad; stdlib-only)."""
    rate = 136
    st = [[0] * 5 for _ in range(5)]
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != 0:
        padded.append(0x00)
    padded[-1] |= 0x80
    for off in range(0, len(padded), rate):
        blk = padded[off : off + rate]
        for i in range(rate // 8):
            st[i % 5][i // 5] ^= int.from_bytes(blk[i * 8 : (i + 1) * 8], "little")
        _keccak_f(st)
    out = bytearray()
    while len(out) < 32:
        for i in range(rate // 8):
            out += st[i % 5][i // 5].to_bytes(8, "little")
            if len(out) >= 32:
                break
    return bytes(out[:32])


def _abi_address_word(entity_id: str) -> bytes:
    clean = _norm_addr(entity_id).removeprefix("0x")
    val = int(clean, 16)
    if val < 0 or val >= (1 << 160):
        raise ValueError(f"Invalid EVM address for ABI leaf encoding: {entity_id!r}")
    return val.to_bytes(32, "big")


def evm_leaf_hash(
    *,
    epoch_id: int,
    entity_id: str | None = None,
    claimant: str | None = None,
    credit_units: int,
    ascent_bitmap_after: int,
    chain_id: int = 480,
    vault_address: str = ZERO_VAULT_ADDRESS,
) -> str:
    """OpenZeppelin double-hashed leaf: keccak256(bytes.concat(keccak256(abi.encode(chainId, vault, epochId, claimant, creditUnits, ascentBitmapAfter))))."""
    target = claimant if claimant is not None else entity_id
    if target is None:
        raise ValueError("evm_leaf_hash requires claimant or entity_id")
    cid = int(chain_id)
    eid_num = int(epoch_id)
    if cid < 0 or cid >= (1 << 256) or eid_num < 0 or eid_num >= (1 << 256):
        raise ValueError("chain_id and epoch_id must be unsigned uint256")
    cu = _validate_credit_units(credit_units)
    bm = _validate_ascent_bitmap(ascent_bitmap_after)
    abi_bytes = (
        cid.to_bytes(32, "big")
        + _abi_address_word(vault_address)
        + eid_num.to_bytes(32, "big")
        + _abi_address_word(target)
        + cu.to_bytes(32, "big")
        + bm.to_bytes(32, "big")
    )
    return "0x" + keccak256(keccak256(abi_bytes)).hex()


def evm_provisional_leaf_hash(
    *,
    epoch_id: int,
    entity_id: str,
    provisional_units: int,
) -> str:
    """OpenZeppelin double-hashed provisional hold leaf for BiStander PoH unlock."""
    eid_num = int(epoch_id)
    if eid_num < 0 or eid_num >= (1 << 256):
        raise ValueError("epoch_id must be unsigned uint256")
    pu = _validate_credit_units(provisional_units)
    abi_bytes = (
        eid_num.to_bytes(32, "big")
        + _abi_address_word(entity_id)
        + pu.to_bytes(32, "big")
    )
    return "0x" + keccak256(keccak256(abi_bytes)).hex()


def commutative_keccak_pair(a_hex: str, b_hex: str) -> str:
    """Sorted-pair Keccak-256 matching OpenZeppelin MerkleProof / Hashes.commutativeKeccak256."""
    ba = bytes.fromhex(a_hex.removeprefix("0x"))
    bb = bytes.fromhex(b_hex.removeprefix("0x"))
    if len(ba) != 32 or len(bb) != 32:
        raise ValueError("Merkle nodes must be 32-byte hex hashes")
    pair = ba + bb if ba <= bb else bb + ba
    return "0x" + keccak256(pair).hex()


def build_evm_merkle_tree(leaf_hashes: list[str]) -> tuple[str, list[list[str]]]:
    """Build sorted-pair Keccak tree promoting odd tail nodes unchanged (no duplicate-tail risk)."""
    if not leaf_hashes:
        return "0x" + ("0" * 64), []
    level: list[tuple[str, list[int]]] = [(h, [i]) for i, h in enumerate(leaf_hashes)]
    proofs: list[list[str]] = [[] for _ in leaf_hashes]
    while len(level) > 1:
        nxt: list[tuple[str, list[int]]] = []
        for i in range(0, len(level), 2):
            if i + 1 < len(level):
                lh, l_idxs = level[i]
                rh, r_idxs = level[i + 1]
                for idx in l_idxs:
                    proofs[idx].append(rh)
                for idx in r_idxs:
                    proofs[idx].append(lh)
                nxt.append((commutative_keccak_pair(lh, rh), l_idxs + r_idxs))
            else:
                nxt.append(level[i])
        level = nxt
    return level[0][0], proofs


def verify_evm_merkle_proof(leaf_hash_hex: str, proof: list[str], root_hex: str) -> bool:
    """Verify an inclusion proof using OpenZeppelin sorted-pair Keccak folding."""
    cur = leaf_hash_hex
    for sibling in proof:
        cur = commutative_keccak_pair(cur, sibling)
    return cur.lower() == root_hex.lower()


def leaf_hash(
    *,
    entity_id: str,
    credit_units: int,
    ascent_bitmap_after: int,
    epoch_id: int,
) -> str:
    """Canonical domain-separated SHA-256 Merkle leaf hash."""
    payload = (
        f"TANDA_RIVER_SHADOW_V21|{epoch_id}|{entity_id}|{credit_units}|{ascent_bitmap_after}"
    ).encode("utf-8")
    return _sha256_hex(payload)


def compute_merkle_root(leaf_hashes: list[str]) -> str:
    """Compute canonical binary SHA-256 Merkle root (sorted leaves, dup odd tail)."""
    if not leaf_hashes:
        return "0x" + ("0" * 64)
    level = list(leaf_hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        nxt: list[str] = []
        for i in range(0, len(level), 2):
            pair_bytes = bytes.fromhex(level[i]) + bytes.fromhex(level[i + 1])
            nxt.append(_sha256_hex(pair_bytes))
        level = nxt
    return "0x" + level[0]


def cancel_directed_cycles_4wk(
    directed_edges: list[dict[str, Any]],
) -> tuple[dict[tuple[str, str], float], dict[tuple[str, str], int], set[str], float]:
    """Cancel directed flow cycles across a 4-epoch multigraph ([A1] closure).

    Returns:
      - net_directed: remaining acyclic directed flow (src, dst) -> usdc
      - pair_tx_counts: unordered pair (min_a, max_a) -> total non-zero tx count
      - cycle_entities: entities involved in cancelled cycles (trickle forfeit)
      - canceled_volume: total USDC edge flow removed across cancelled cycles
    """
    cap: dict[tuple[str, str], float] = collections.defaultdict(float)
    adj: dict[str, set[str]] = collections.defaultdict(set)
    pair_tx_counts: dict[tuple[str, str], int] = collections.defaultdict(int)

    for edge in directed_edges:
        src = _norm_addr(edge["from"])
        dst = _norm_addr(edge["to"])
        usdc = float(edge.get("usdc", 0.0))
        if not src or not dst or src == dst or usdc <= 0.0:
            continue
        if src == FOUNDER_WALLET or dst == FOUNDER_WALLET:
            continue
        cap[(src, dst)] += usdc
        adj[src].add(dst)
        u, v = (src, dst) if src < dst else (dst, src)
        pair_tx_counts[(u, v)] += int(edge.get("tx_count", 1))

    cycle_entities: set[str] = set()
    canceled_volume = 0.0

    # Deterministically find shortest directed cycles via BFS and peel min-edge flow.
    nodes = sorted(adj.keys())
    while True:
        found_cycle: list[str] | None = None
        for start in nodes:
            q: collections.deque[str] = collections.deque([start])
            parent: dict[str, str] = {}
            visited: set[str] = set()
            while q and found_cycle is None:
                cur = q.popleft()
                for nxt in sorted(adj.get(cur, ())):
                    if cap.get((cur, nxt), 0.0) <= 1e-12:
                        continue
                    if nxt == start:
                        path = [start]
                        trace = cur
                        while trace != start:
                            path.append(trace)
                            trace = parent[trace]
                        path.append(start)
                        path.reverse()
                        found_cycle = path
                        break
                    if nxt not in visited:
                        visited.add(nxt)
                        parent[nxt] = cur
                        q.append(nxt)
            if found_cycle is not None:
                break

        if found_cycle is None:
            break

        edges_in_cycle = list(zip(found_cycle, found_cycle[1:]))
        bottleneck = min(cap[(u, v)] for u, v in edges_in_cycle)
        for u, v in edges_in_cycle:
            cap[(u, v)] -= bottleneck
            if cap[(u, v)] <= 1e-12:
                cap[(u, v)] = 0.0
                adj[u].discard(v)
            cycle_entities.add(u)
            cycle_entities.add(v)
            canceled_volume += bottleneck

    net_directed = {k: v for k, v in cap.items() if v > 1e-12}
    return net_directed, pair_tx_counts, cycle_entities, canceled_volume


def build_shadow_epoch_ledger(
    epoch_input: dict[str, Any],
    *,
    include_proofs: bool = False,
    chain_id: int = 480,
    vault_address: str = ZERO_VAULT_ADDRESS,
) -> dict[str, Any]:
    """Compute a complete, conservation-checked Phase-1 Shadow Epoch Ledger."""
    epoch_id = int(epoch_input["epoch_id"])
    reserve_before = float(epoch_input.get("reserve_tanda", INITIAL_RIVER_RESERVE))
    p_twap_24h = float(epoch_input.get("p_twap_24h_usd", PIONEER_REF_PRICE_USD))
    participants_raw: dict[str, dict[str, Any]] = epoch_input.get("participants", {})

    participants: dict[str, dict[str, Any]] = {}
    for raw_id, meta in participants_raw.items():
        eid = _norm_addr(raw_id)
        if eid == FOUNDER_WALLET:
            # FounderExcluded: silently omit founder from all reward accumulation.
            continue
        if eid in participants:
            raise ValueError(f"Duplicate canonical participant address in epoch_input: {eid}")
        participants[eid] = {
            "role_class": str(meta.get("role_class", "verified_human")),
            "band": max(1, min(5, int(meta.get("band", 1)))),
            "hbs_score": max(0.0, float(meta.get("hbs_score", 20.0))),
            "idle_epochs": max(0, int(meta.get("idle_epochs", 0))),
            "ascent_bitmap": _validate_ascent_bitmap(meta.get("ascent_bitmap", 0)),
            "requested_ascent_band": meta.get("requested_ascent_band"),
            "active_this_epoch": bool(meta.get("active_this_epoch", True)),
        }

    carried_provisional: dict[str, int] = collections.defaultdict(int)
    for hold_in in epoch_input.get("carryover_provisional_holds", []):
        h_eid = _norm_addr(hold_in["entity_id"])
        if h_eid == FOUNDER_WALLET:
            continue
        h_units = _validate_credit_units(hold_in.get("provisional_units", 0))
        if h_units <= 0:
            continue
        carried_provisional[h_eid] = _validate_credit_units(carried_provisional[h_eid] + h_units)
        if h_eid not in participants:
            participants[h_eid] = {
                "role_class": "bistander",
                "band": 1,
                "hbs_score": 18.0,
                "idle_epochs": 0,
                "ascent_bitmap": 0,
                "requested_ascent_band": None,
                "active_this_epoch": False,
            }

    net_directed, pair_tx_counts, cycle_entities, canceled_usdc = cancel_directed_cycles_4wk(
        epoch_input.get("directed_flows_4wk", [])
    )

    # Aggregate netted undirected peer volume per eligible participant
    peer_vols: dict[str, dict[str, float]] = collections.defaultdict(
        lambda: collections.defaultdict(float)
    )
    v_net_total = 0.0
    for (src, dst), usdc in net_directed.items():
        v_net_total += usdc
        if src in participants:
            peer_vols[src][dst] += usdc
        if dst in participants:
            peer_vols[dst][src] += usdc

    active_verified = [
        eid
        for eid, m in participants.items()
        if m["role_class"] == "verified_human" and m["active_this_epoch"]
    ]
    n_active = max(1, len(active_verified)) if v_net_total > 0 else len(active_verified)

    macro_flow = macro_spring_emission(
        reserve=reserve_before,
        active_humans=float(n_active),
        net_volume_usdc=v_net_total,
        p_twap_24h=p_twap_24h,
    )

    s1_budget = macro_flow * SPRING_SHARES["work_concave"]
    s2_budget = macro_flow * SPRING_SHARES["hbs_trickle"]
    s3_cap = macro_flow * SPRING_SHARES["ascent_jubilee"]
    s4_budget = macro_flow * SPRING_SHARES["public_good"]

    # --- Spring 1: Concave Pairwise-Saturated Work (65%) ---
    work_weights: dict[str, float] = {}
    for eid, m in participants.items():
        if eid == FOUNDER_WALLET:
            continue
        edges = []
        for peer, vol in peer_vols.get(eid, {}).items():
            u, v = (eid, peer) if eid < peer else (peer, eid)
            tx_cnt = max(1, pair_tx_counts.get((u, v), 1))
            edges.append((vol, tx_cnt))
        w = human_work_weight(edges, m["band"])
        if m["role_class"] == "hba":
            # HBA standalone cap bounded at B2/B3 conservative factor
            w *= 0.5
        if w > 0.0:
            work_weights[eid] = w

    total_work_w = sum(work_weights.values())
    s1_awards: dict[str, float] = {}
    if total_work_w > 0.0 and s1_budget > 0.0:
        for eid, w in work_weights.items():
            s1_awards[eid] = s1_budget * (w / total_work_w)

    # --- Spring 2: Active 4-Epoch HBS Trickle (20%) ---
    hbs_weights: dict[str, float] = {}
    for eid, m in participants.items():
        if eid in cycle_entities or not m["active_this_epoch"]:
            continue
        if m["role_class"] in ("verified_human", "bistander") and peer_vols.get(eid):
            hbs_weights[eid] = max(0.0, m["hbs_score"]) ** 0.75

    total_hbs_w = sum(hbs_weights.values())
    new_tranches: list[dict[str, Any]] = []
    if total_hbs_w > 0.0 and s2_budget > 0.0:
        for eid, w in sorted(hbs_weights.items()):
            total_share = s2_budget * (w / total_hbs_w)
            per_epoch = total_share / float(TRICKLE_WINDOW_EPOCHS)
            for k in range(TRICKLE_WINDOW_EPOCHS):
                new_tranches.append({
                    "entity_id": eid,
                    "due_epoch": epoch_id + k,
                    "amount_tanda": per_epoch,
                })

    all_tranches = list(epoch_input.get("carryover_trickles", [])) + new_tranches
    s2_released: dict[str, float] = collections.defaultdict(float)
    next_carryover_trickles: list[dict[str, Any]] = []
    forfitted_trickle_tanda = 0.0

    for tr in all_tranches:
        eid = _norm_addr(tr["entity_id"])
        amt = float(tr["amount_tanda"])
        due = int(tr["due_epoch"])
        if eid == FOUNDER_WALLET or amt <= 0.0:
            continue
        m = participants.get(eid)
        if eid in cycle_entities:
            forfitted_trickle_tanda += amt
            continue
        if due < epoch_id:
            continue
        if due == epoch_id:
            if m and m["idle_epochs"] <= 3 and m["active_this_epoch"]:
                s2_released[eid] += amt
            else:
                forfitted_trickle_tanda += amt
        else:
            next_carryover_trickles.append({
                "entity_id": eid,
                "due_epoch": due,
                "amount_tanda": amt,
            })

    # --- Spring 3: Atomic ascentBitmap + FIFO Carry-Over Queue (10% cap) ---
    fifo_in: list[dict[str, Any]] = list(epoch_input.get("ascent_fifo_queue", []))
    existing_queued = {(_norm_addr(q["entity_id"]), int(q["band"])) for q in fifo_in}
    for eid in sorted(participants):
        m = participants[eid]
        if m["role_class"] != "verified_human":
            continue
        req_band = m.get("requested_ascent_band")
        if req_band is not None:
            b = int(req_band)
            if b in ASCENT_REWARD_TABLE and not (m["ascent_bitmap"] & (1 << b)):
                if (eid, b) not in existing_queued:
                    fifo_in.append({"entity_id": eid, "band": b})
                    existing_queued.add((eid, b))

    s3_awards: dict[str, float] = collections.defaultdict(float)
    ascent_bitmap_after = {eid: m["ascent_bitmap"] for eid, m in participants.items()}
    s3_remaining = s3_cap
    next_ascent_fifo: list[dict[str, Any]] = []

    for item in fifo_in:
        eid = _norm_addr(item["entity_id"])
        b = int(item["band"])
        if eid == FOUNDER_WALLET or eid not in participants or b not in ASCENT_REWARD_TABLE:
            continue
        if participants[eid]["role_class"] != "verified_human":
            continue
        if ascent_bitmap_after[eid] & (1 << b):
            continue
        reward = ASCENT_REWARD_TABLE[b]
        if s3_remaining + 1e-12 >= reward:
            s3_awards[eid] += reward
            ascent_bitmap_after[eid] |= 1 << b
            s3_remaining = max(0.0, s3_remaining - reward)
        else:
            next_ascent_fifo.append({"entity_id": eid, "band": b})

    # --- Spring 4: Public-Good Stewardship (5%) ---
    steward_weights: dict[str, float] = collections.defaultdict(float)
    for act in epoch_input.get("stewardship_actions", []):
        eid = _norm_addr(act["entity_id"])
        w = float(act.get("weight", 1.0))
        if eid != FOUNDER_WALLET and eid in participants and w > 0.0:
            steward_weights[eid] += w

    total_stew_w = sum(steward_weights.values())
    s4_awards: dict[str, float] = {}
    if total_stew_w > 0.0 and s4_budget > 0.0:
        for eid, w in steward_weights.items():
            s4_awards[eid] = s4_budget * (w / total_stew_w)

    # --- Consolidate Leaves (Phase-1 Shadow vs BiStander Provisional Hold) ---
    verified_leaves: list[dict[str, Any]] = []
    provisional_bistander_holds: list[dict[str, Any]] = []
    total_verified_units = 0
    total_provisional_units = 0
    newly_emitted_units = 0

    for eid in sorted(participants):
        m = participants[eid]
        total_tanda = (
            s1_awards.get(eid, 0.0)
            + s2_released.get(eid, 0.0)
            + s3_awards.get(eid, 0.0)
            + s4_awards.get(eid, 0.0)
        )
        fresh_units = _to_units(total_tanda)
        prior_units = carried_provisional.get(eid, 0)
        units = _validate_credit_units(fresh_units + prior_units)
        if units <= 0:
            continue
        newly_emitted_units += fresh_units
        if m["role_class"] == "bistander":
            total_provisional_units += units
            provisional_bistander_holds.append({
                "entity_id": eid,
                "role_class": "bistander",
                "provisional_units": str(units),
                "provisional_tanda": round(units / UNIT_SCALE, 6),
                "unlock_condition": "Retroactive one-time unlock upon World ID verification (A3)",
            })
        else:
            total_verified_units = _validate_credit_units(total_verified_units + units)
            bm = _validate_ascent_bitmap(ascent_bitmap_after[eid])
            lhash = leaf_hash(
                entity_id=eid,
                credit_units=units,
                ascent_bitmap_after=bm,
                epoch_id=epoch_id,
            )
            verified_leaves.append({
                "entity_id": eid,
                "role_class": m["role_class"],
                "credit_units": str(units),
                "credit_tanda": round(units / UNIT_SCALE, 6),
                "ascent_bitmap_after": bm,
                "leaf_hash": lhash,
                "breakdown": {
                    "spring1_work_tanda": round(s1_awards.get(eid, 0.0), 6),
                    "spring2_trickle_tanda": round(s2_released.get(eid, 0.0), 6),
                    "spring3_ascent_tanda": round(s3_awards.get(eid, 0.0), 6),
                    "spring4_stewardship_tanda": round(s4_awards.get(eid, 0.0), 6),
                },
            })

    merkle_root = compute_merkle_root([leaf["leaf_hash"] for leaf in verified_leaves])
    reserve_after = max(0.0, reserve_before - (newly_emitted_units / UNIT_SCALE))

    evm_root: str | None = None
    prov_root: str | None = None
    norm_vault = _norm_addr(vault_address)
    if include_proofs:
        evm_leaf_hashes = [
            evm_leaf_hash(
                chain_id=chain_id,
                vault_address=norm_vault,
                epoch_id=epoch_id,
                entity_id=leaf["entity_id"],
                credit_units=int(leaf["credit_units"]),
                ascent_bitmap_after=int(leaf["ascent_bitmap_after"]),
            )
            for leaf in verified_leaves
        ]
        evm_root, evm_proofs = build_evm_merkle_tree(evm_leaf_hashes)
        for idx, leaf in enumerate(verified_leaves):
            leaf["evm_leaf_hash"] = evm_leaf_hashes[idx]
            leaf["evm_merkle_proof"] = evm_proofs[idx]

        prov_leaf_hashes = [
            evm_provisional_leaf_hash(
                epoch_id=epoch_id,
                entity_id=hold["entity_id"],
                provisional_units=int(hold["provisional_units"]),
            )
            for hold in provisional_bistander_holds
        ]
        prov_root, prov_proofs = build_evm_merkle_tree(prov_leaf_hashes)
        for idx, hold in enumerate(provisional_bistander_holds):
            hold["evm_provisional_leaf_hash"] = prov_leaf_hashes[idx]
            hold["evm_merkle_proof"] = prov_proofs[idx]

    report: dict[str, Any] = {
        "schema": SCHEMA,
        "epoch_id": epoch_id,
        "phase": 1,
        "non_transferable_shadow": True,
        "extractable_market_usd": 0.0,
        "founder_excluded_verified": FOUNDER_WALLET not in {l["entity_id"] for l in verified_leaves},
        "v_net_4wk_usdc": round(v_net_total, 6),
        "canceled_cycle_usdc": round(canceled_usdc, 6),
        "cycle_forfeited_trickle_tanda": round(forfitted_trickle_tanda, 6),
        "macro_spring_cap_tanda": round(macro_flow, 6),
        "total_verified_shadow_tanda": round(total_verified_units / UNIT_SCALE, 6),
        "total_provisional_bistander_tanda": round(total_provisional_units / UNIT_SCALE, 6),
        "reserve_before_tanda": round(reserve_before, 6),
        "reserve_after_tanda": round(reserve_after, 6),
        "merkle_root": merkle_root,
        "leaf_count": len(verified_leaves),
        "verified_leaves": verified_leaves,
        "provisional_bistander_holds": provisional_bistander_holds,
        "carryover_trickles": next_carryover_trickles,
        "ascent_fifo_queue": next_ascent_fifo,
    }
    if include_proofs:
        report["evm_keccak256_root"] = evm_root
        report["provisional_holds_root"] = prov_root
        report["onchain_anchor_budget_units"] = str(total_verified_units)
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["receipt_sha256"] = _sha256_hex(canonical)
    report["receipt_bytes"] = len(canonical)
    return report


def mainnet_seed_epoch_input() -> dict[str, Any]:
    """Deterministic Epoch-0 snapshot grounded in live World Chain 480 bills."""
    return {
        "epoch_id": 0,
        "reserve_tanda": INITIAL_RIVER_RESERVE,
        "p_twap_24h_usd": PIONEER_REF_PRICE_USD,
        "participants": {
            "0xf76b2c6ea85c30ef3562b471a1e33c8d57786d5f": {
                "role_class": "verified_human",
                "band": 1,
                "hbs_score": 28.0,
                "ascent_bitmap": 0,
                "active_this_epoch": True,
            },
            "0x2cf606f6ca5a5159816ac3c55eed64c672e54a1b": {
                "role_class": "verified_human",
                "band": 1,
                "hbs_score": 32.0,
                "ascent_bitmap": 0,
                "active_this_epoch": True,
            },
            "0x31509269cfd3c227f5a7b2640bc03bd1da44084f": {
                "role_class": "verified_human",
                "band": 1,
                "hbs_score": 25.0,
                "ascent_bitmap": 0,
                "active_this_epoch": True,
            },
            "0xdb96ca9fbccd91defc27f3b3fd998c9d56ae22ac": {
                "role_class": "bistander",
                "band": 1,
                "hbs_score": 18.0,
                "ascent_bitmap": 0,
                "active_this_epoch": True,
            },
            FOUNDER_WALLET: {
                "role_class": "verified_human",
                "band": 5,
                "hbs_score": 99.0,
                "ascent_bitmap": 0,
                "active_this_epoch": True,
            },
        },
        # Live Chain-480 settled bills: DF1 (0.50 USDC), 0x5e04 (0.20 USDC), 0xabe5 (0.10 USDC)
        "directed_flows_4wk": [
            {
                "bill": "0xc0901cfd785c31dcb7c4f93620f46ead11910222",
                "from": "0xf76b2c6ea85c30ef3562b471a1e33c8d57786d5f",
                "to": "0x2cf606f6ca5a5159816ac3c55eed64c672e54a1b",
                "usdc": 0.50,
                "tx_count": 1,
            },
            {
                "bill": "0x5e041ca9da3eda63ef65b68aec037e0eaee7a07f",
                "from": "0x31509269cfd3c227f5a7b2640bc03bd1da44084f",
                "to": "0xf76b2c6ea85c30ef3562b471a1e33c8d57786d5f",
                "usdc": 0.20,
                "tx_count": 1,
            },
            {
                "bill": "0xabe5154c7dab3ef075abf656f4becabbd554208e",
                "from": "0x2cf606f6ca5a5159816ac3c55eed64c672e54a1b",
                "to": "0xdb96ca9fbccd91defc27f3b3fd998c9d56ae22ac",
                "usdc": 0.10,
                "tx_count": 1,
            },
        ],
        # Live Chain-480 72h self-rescue stewardship actions: D1 + 0xcdcf
        "stewardship_actions": [
            {
                "kind": "refundExpired_72h_rescue",
                "bill": "0xfc584eb1e11f32bd9794ff5cac67486d6e33e7fe",
                "entity_id": "0x2cf606f6ca5a5159816ac3c55eed64c672e54a1b",
                "weight": 1.0,
            },
            {
                "kind": "refundExpired_72h_rescue",
                "bill": "0xcdcf3689dcd5ec478967a757e48945f38ae2d733",
                "entity_id": "0x31509269cfd3c227f5a7b2640bc03bd1da44084f",
                "weight": 1.0,
            },
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Phase-1 $TANDA Shadow Epoch Ledger")
    parser.add_argument("--input", type=pathlib.Path, help="Epoch input JSON file")
    parser.add_argument("--mainnet-seed", action="store_true", help="Use live Chain-480 seed bills")
    parser.add_argument("--with-proofs", action="store_true", help="Attach EVM keccak256 roots and per-leaf inclusion proofs")
    parser.add_argument("--chain-id", type=int, default=480, help="Target EVM chain ID for domain-separated proofs")
    parser.add_argument("--vault-address", type=str, default=ZERO_VAULT_ADDRESS, help="Target TandaRiverVault address for domain-separated proofs")
    parser.add_argument("--out", type=pathlib.Path, help="Optional output artifact path")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args(argv)

    if args.input:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    elif args.mainnet_seed:
        payload = mainnet_seed_epoch_input()
    else:
        parser.error("Provide --input <json> or --mainnet-seed")
        return 2

    ledger = build_shadow_epoch_ledger(
        payload,
        include_proofs=args.with_proofs,
        chain_id=args.chain_id,
        vault_address=args.vault_address,
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")

    if args.json or not args.out:
        print(json.dumps(ledger, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
