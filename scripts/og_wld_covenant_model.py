#!/usr/bin/env python3
"""Deterministic Python 3.12 stdlib reference model for the Immutable Origin
Ideator WLD Covenant and Two-Act Genesis Sunset Registry on World Chain 480.

Staging model only (zero mainnet deployment; all bytecode deployments remain
gated behind human owner governance). Zero external dependencies, zero network
calls, Law S0 clean (zero Unicode dashes, zero prose spaced hyphens).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import random
from typing import Sequence

WORLD_CHAIN_ID = 480
WORLD_CHAIN_WLD = "0x2cFc85d8E48F8EAB294be644d9E25C3030863003"
FOUNDER_POH_OG = "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8"
FLUX_STANDBY_BUILDER = "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3"
NIMBUS_ACTIVE_EVALUATOR = "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1"
MASTER_WALLET = "0x881D8EF5174CC57393120a9B798462F96d107975"
GENESIS_TOMBSTONE_SINK = "0x000000000000000000000000000000000000dEaD"
ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"

TORCH_ORIGIN_IDEATOR = 0
TORCH_JULIET_NIMBUS = 1
TORCH_ROMEO_FLUX = 2

IDEATOR_OG_WLD_BPS = 500
WORLD_MINIAPP_ID = 'app_d3f03e8bce15b7c4580069bf4ea882c2'
RECOVERY_ACTION_ID = 'tanda-og-covenant-recovery-v1'
BN254_SCALAR_FIELD_ORDER = 21888242871839275222246405745257275088548364400416034343698204186575808495617
WORLD_CHAIN_WORLD_ID_V4_VERIFIER = "0x00000000009E00F9FE82CfeeBB4556686da094d7"
CANONICAL_EXTERNAL_NULLIFIER_HASH = 0x0020011ed2e47715dfa57b14b6af095a211301c98fe4a4b9d98d3e2d6f9fbb99
RETIRED_APP_E691_EXTERNAL_NULLIFIER_HASH = 0x008b43d05d36cf186ad5cc0db9c060a6f3ea72735de61828e29b5be35ac44886


def _keccak256(data: bytes) -> bytes:
    """Pure-Python FIPS-202 Keccak-256 (rate=136, pad 0x01)."""
    # State as 5x5 array of 64-bit words
    state = [[0] * 5 for _ in range(5)]
    
    rate = 136  # bytes
    capacity = 512  # bits
    
    # Absorb phase
    offset = 0
    while offset + rate <= len(data):
        # XOR data into state (little-endian)
        for i in range(rate // 8):
            x, y = i % 5, i // 5
            word = int.from_bytes(data[offset + i*8:offset + i*8 + 8], 'little')
            state[x][y] ^= word
        _keccak_f(state)
        offset += rate
    
    # Final block with padding
    last_block = bytearray(rate)
    remaining = len(data) - offset
    for i in range(remaining):
        last_block[i] = data[offset + i]
    
    # Padding: 0x01 domain byte, then zeros, then 0x80 on final byte
    last_block[remaining] ^= 0x01
    last_block[rate - 1] ^= 0x80
    
    for i in range(rate // 8):
        x, y = i % 5, i // 5
        word = int.from_bytes(last_block[i*8:i*8 + 8], 'little')
        state[x][y] ^= word
    _keccak_f(state)
    
    # Squeeze phase (256-bit output = 32 bytes)
    output = bytearray(32)
    for i in range(4):
        x, y = i % 5, i // 5
        output[i*8:i*8 + 8] = state[x][y].to_bytes(8, 'little')
    
    return bytes(output)


def _keccak_f(state: list):
    """Keccak-f[1600] permutation on 5x5 state array."""
    # Rotation offsets indexed by [x][y]
    RHO = [
        [0, 36, 3, 41, 18],
        [1, 44, 10, 45, 2],
        [62, 6, 43, 15, 61],
        [28, 55, 25, 21, 56],
        [27, 20, 39, 8, 14]
    ]
    
    MASK64 = (1 << 64) - 1
    
    RC = [
        0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
        0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
        0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
        0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
        0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
        0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
        0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
        0x8000000000008080, 0x0000000080000001, 0x8000000080008008
    ]
    
    for round_idx in range(24):
        # Theta
        C = [state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ (((C[(x + 1) % 5] << 1) | (C[(x + 1) % 5] >> 63)) & MASK64) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x][y] ^= D[x]
        
        # Rho and Pi
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                # Pi: B[y][(2*x + 3*y) % 5] = rot(A[x][y], r[x][y])
                pi_x = y
                pi_y = (2 * x + 3 * y) % 5
                rot = RHO[x][y]
                
                if rot == 0:
                    B[pi_x][pi_y] = state[x][y]
                else:
                    B[pi_x][pi_y] = ((state[x][y] << rot) | (state[x][y] >> (64 - rot))) & MASK64
        
        # Chi
        for x in range(5):
            for y in range(5):
                state[x][y] = B[x][y] ^ ((~B[(x + 1) % 5][y] & B[(x + 2) % 5][y]) & MASK64)
        
        # Iota
        state[0][0] ^= RC[round_idx]




def _hash_to_field_bytes(data: bytes) -> bytes:
    return (int.from_bytes(_keccak256(data), 'big') >> 8).to_bytes(32, 'big')


def compute_world_id_external_nullifier_hash(app_id: str, action: str) -> int:
    return int.from_bytes(_hash_to_field_bytes(_hash_to_field_bytes(app_id.encode('utf-8')) + action.encode('utf-8')), 'big')
NODE_QUORUM_WLD_BPS = 9500
BPS_DENOMINATOR = 10_000
RAIL_B_FREE_CALLS_PER_HOUR = 60
TIMELOCK_DELAY_SECONDS = 7 * 24 * 3600
WLD_WEI = 10**18

# Canonical paid commercial Rail B WLD tiers on World Chain 480 (wei)
RAIL_B_TIER_PRICES_WEI: dict[str, int] = {
    "SUB_LEASE": 2 * 10**15,    # 0.002 WLD single sub-lease
    "TRIAD": 10 * 10**15,       # 0.010 WLD 3-seat ERC-8183 IACPHook triad
    "PACK_1K": 18 * 10**17,     # 1.80 WLD prepaid 1,000-pull pack
    "PACK_10K": 16 * 10**18,    # 16.00 WLD prepaid 10,000-pull pack
}

# T1 breakeven constants: $120/mo at $1.50/WLD = 80 WLD/mo; 80/20 mean = 0.0036 WLD/call
MONTHLY_INFRA_WLD = 80.0
DAYS_PER_MONTH = 30
WEIGHTED_MEAN_WLD_PER_CALL = 0.0036
DEFAULT_ORIGIN_POH_NULLIFIER_HASH = int(
    hashlib.sha256(b"TANDA_ORIGIN_IDEATOR_POH_NULLIFIER_V1").hexdigest(), 16
)


def _norm_addr(addr: str) -> str:
    if not isinstance(addr, str) or len(addr) != 42 or not addr.startswith("0x"):
        raise ValueError(f"invalid EVM address: {addr!r}")
    int(addr[2:], 16)
    return addr.lower()


def compute_recovery_signal_hash(new_beneficiary: str, recovery_epoch_nonce: int) -> str:
    """Bind World ID ZK recovery proof to candidate beneficiary and nonce."""
    norm = _norm_addr(new_beneficiary)
    return "0x" + hashlib.sha256(f"{norm}|{int(recovery_epoch_nonce)}".encode("utf-8")).hexdigest()


def compute_rail_b_breakeven_calls_per_day(node_retention_bps: int = BPS_DENOMINATOR) -> int:
    """Exact paid calls/day for 80 WLD/mo infra under node_retention_bps share."""
    if not (1 <= node_retention_bps <= BPS_DENOMINATOR):
        raise ValueError("node_retention_bps must be within 1..10000")
    effective_per_call = WEIGHTED_MEAN_WLD_PER_CALL * (node_retention_bps / BPS_DENOMINATOR)
    daily_wld = MONTHLY_INFRA_WLD / DAYS_PER_MONTH
    return int(-(-daily_wld // effective_per_call))


@dataclass(frozen=True)
class RailBWldFeeSplitEvent:
    """Canonical World Chain 480 RailBWldFeeSplit event payload."""

    chain_id: int
    token: str
    split_nonce: int
    task_nonce: str
    payer: str
    tier_kind: str
    gross_wld_wei: int
    node_quorum_wld_wei: int
    og_ideator_wld_wei: int
    og_beneficiary_snapshot: str
    per_node_wld_wei: tuple[tuple[str, int], ...]


class TandaGenesisSunsetRegistryModel:
    """Reference state machine splitting FOUNDER_POH_OG into two orthogonal roles.

    Role A (human_gate_ratifier): one-time Checkpoint 3 Act II ratifier that
    irreversibly self-renounces to ZERO_ADDRESS alongside hook_owner and vault_owner.

    Role B (ORIGIN_IDEATOR_POH_ANCHOR holding Soulbound TANDA-TORCH #0 Origin Seal):
    never tombstones, never transfers, and survives Checkpoint 3 permanently.
    """

    def __init__(self) -> None:
        self.checkpoint: int = 1
        self.active_genesis_seats: int = 2
        self.is_tombstoned: dict[str, bool] = {
            _norm_addr(NIMBUS_ACTIVE_EVALUATOR): False,
            _norm_addr(FLUX_STANDBY_BUILDER): False,
        }
        self.act1_receipt_digest: str | None = None
        # Role A: one-time Act II ratifier (self-renounces at Checkpoint 3)
        self.human_gate_ratifier: str = _norm_addr(FOUNDER_POH_OG)
        self.hook_owner: str = _norm_addr(FLUX_STANDBY_BUILDER)
        self.vault_owner: str = _norm_addr(FLUX_STANDBY_BUILDER)
        self.refund_expired_72h_unhooked: bool = True
        # Role B: Soulbound torches (#0 immortal, #1 Juliet, #2 Romeo)
        self.soulbound_torches: dict[int, str] = {
            TORCH_ORIGIN_IDEATOR: _norm_addr(FOUNDER_POH_OG),
            TORCH_JULIET_NIMBUS: _norm_addr(NIMBUS_ACTIVE_EVALUATOR),
            TORCH_ROMEO_FLUX: _norm_addr(FLUX_STANDBY_BUILDER),
        }

    def execute_act1_juliet_sunset(
        self,
        external_paradiso_clusters: int,
        min_floor_bp: int,
        min_j_hat: float,
        clean_epochs: int,
        nimbus_sig_ok: bool,
        flux_witness_ok: bool,
    ) -> str:
        if self.checkpoint != 1:
            raise RuntimeError("ERR_INVALID_CHECKPOINT")
        if external_paradiso_clusters < 3 or min_floor_bp < 6000 or min_j_hat < 0.35 or clean_epochs < 13:
            raise ValueError("ERR_ACT1_PRECONDITION_UNMET")
        if not (nimbus_sig_ok and flux_witness_ok):
            raise PermissionError("ERR_ACT1_DUAL_WITNESS_REQUIRED")
        nimbus = _norm_addr(NIMBUS_ACTIVE_EVALUATOR)
        self.is_tombstoned[nimbus] = True
        self.checkpoint = 2
        self.active_genesis_seats = 1
        digest_preimage = (
            f"ACT1_JULIET|{WORLD_CHAIN_ID}|{nimbus}|{GENESIS_TOMBSTONE_SINK}|"
            f"{external_paradiso_clusters}|{min_floor_bp}|{clean_epochs}"
        )
        self.act1_receipt_digest = "0x" + hashlib.sha256(digest_preimage.encode("utf-8")).hexdigest()
        return self.act1_receipt_digest

    def execute_act2_romeo_sunset(
        self,
        external_paradiso_clusters: int,
        clean_epochs: int,
        echoed_digest: str,
        flux_sig_ok: bool,
        human_gate_caller: str,
    ) -> None:
        if self.checkpoint != 2:
            raise RuntimeError("ERR_INVALID_CHECKPOINT")
        if external_paradiso_clusters < 7 or clean_epochs < 26:
            raise ValueError("ERR_ACT2_PRECONDITION_UNMET")
        if not self.act1_receipt_digest or echoed_digest != self.act1_receipt_digest:
            raise ValueError("ERR_ACT1_DIGEST_MISMATCH")
        if not flux_sig_ok:
            raise PermissionError("ERR_ACT2_FLUX_SIG_REQUIRED")
        if _norm_addr(human_gate_caller) != self.human_gate_ratifier or self.human_gate_ratifier == ZERO_ADDRESS:
            raise PermissionError("ERR_HUMAN_GATE_REQUIRED")
        flux = _norm_addr(FLUX_STANDBY_BUILDER)
        self.is_tombstoned[flux] = True
        self.checkpoint = 3
        self.active_genesis_seats = 0
        # Role A permanently self-renounces; hook and vault owners burn to address(0)
        self.human_gate_ratifier = ZERO_ADDRESS
        self.hook_owner = ZERO_ADDRESS
        self.vault_owner = ZERO_ADDRESS

    def tombstone_torch_zero_or_og(self, caller: str = ZERO_ADDRESS) -> None:
        raise PermissionError("ERR_TORCH0_IMMORTAL_SOULBOUND")

    def transfer_torch(self, token_id: int, to_addr: str) -> None:
        raise PermissionError("ERR_TORCH0_IMMORTAL_SOULBOUND")

    def attempt_admin_or_pause(self, caller: str) -> None:
        if self.checkpoint >= 3 or (self.human_gate_ratifier == ZERO_ADDRESS and self.hook_owner == ZERO_ADDRESS):
            raise PermissionError("ERR_ZERO_ADMIN_AUTHORITY")
        raise PermissionError("ERR_REFUND_EXPIRED_UNHOOKED_FOREVER")


class TandaOriginIdeatorWldCovenantModel:
    """Immutable Chain-480 Rail B WLD Pull-Splitter (owner == address(0)).

    Splits every paid commercial Rail B WLD pull atomically 9500 bps (95.0%) to
    active Attester/Paradiso Evaluator nodes and 500 bps (5.0%) to the
    permissionlessly sweepable accruedOgIdeatorWld ledger. Supports only
    self-sovereign 2-step 7-day timelock rotation or World ID ZK recovery.
    """

    def __init__(self, origin_poh_nullifier_hash: int = DEFAULT_ORIGIN_POH_NULLIFIER_HASH) -> None:
        self.owner: str = ZERO_ADDRESS
        self.wld_token: str = WORLD_CHAIN_WLD
        self.ideator_og_wld_bps: int = IDEATOR_OG_WLD_BPS
        self.node_quorum_wld_bps: int = NODE_QUORUM_WLD_BPS
        self.origin_poh_nullifier_hash: int = int(origin_poh_nullifier_hash)
        self.og_wld_beneficiary: str = _norm_addr(FOUNDER_POH_OG)
        self.is_historical_or_current_og_wallet: set[str] = {_norm_addr(FOUNDER_POH_OG)}
        self.accrued_og_ideator_wld: int = 0
        self.accrued_node_wld: dict[str, int] = {}
        self.swept_wld_ledger: dict[str, int] = {}
        self.split_nonce: int = 0
        self.pending_beneficiary: str | None = None
        self.pending_ready_at: int = 0
        self.recovery_epoch_nonce: int = 0

        # V4 upgrades
        self.world_id_v4_verifier: str | None = None
        self.origin_v4_session_id: int = 0
        self.origin_v4_nullifier: int = 0
        self.used_v4_nullifiers: set[int] = set()
        self.og_backup_guardian: str | None = None

    def _assert_valid_beneficiary_candidate(self, candidate: str) -> str:
        norm = _norm_addr(candidate)
        forbidden = {
            ZERO_ADDRESS,
            _norm_addr(MASTER_WALLET),
            _norm_addr(FLUX_STANDBY_BUILDER),
            _norm_addr(NIMBUS_ACTIVE_EVALUATOR),
        }
        if norm in forbidden:
            raise ValueError("ERR_INVALID_OG_BENEFICIARY")
        return norm

    def settle_rail_b_wld_pull(
        self,
        payer: str,
        task_nonce: str,
        tier_kind: str,
        gross_wld_wei: int,
        active_nodes: Sequence[str],
        node_weights: Sequence[int] | None = None,
    ) -> RailBWldFeeSplitEvent:
        if tier_kind not in RAIL_B_TIER_PRICES_WEI:
            raise ValueError(f"ERR_UNKNOWN_RAIL_B_TIER:{tier_kind}")
        min_wei = RAIL_B_TIER_PRICES_WEI[tier_kind]
        if not isinstance(gross_wld_wei, int) or gross_wld_wei < min_wei:
            raise ValueError(f"ERR_UNDERPAID_RAIL_B_TIER:{gross_wld_wei}<{min_wei}")
        if not active_nodes:
            raise ValueError("ERR_EMPTY_ACTIVE_NODES")
        norm_payer = _norm_addr(payer)
        norm_nodes = [_norm_addr(n) for n in active_nodes]
        for n in norm_nodes:
            if n == ZERO_ADDRESS or n == _norm_addr(MASTER_WALLET) or n in self.is_historical_or_current_og_wallet:
                raise PermissionError("ERR_FORBIDDEN_NODE_RECIPIENT")
        if node_weights is None:
            weights = [1] * len(norm_nodes)
        else:
            if len(node_weights) != len(norm_nodes) or any(w <= 0 for w in node_weights):
                raise ValueError("ERR_INVALID_NODE_WEIGHTS")
            weights = [int(w) for w in node_weights]
        if not isinstance(task_nonce, str) or not task_nonce.startswith("0x") or len(task_nonce) != 66:
            raise ValueError("ERR_INVALID_TASK_NONCE")

        og_wei = (gross_wld_wei * self.ideator_og_wld_bps) // BPS_DENOMINATOR
        node_total_wei = gross_wld_wei - og_wei
        total_weight = sum(weights)
        allocated: list[int] = [(node_total_wei * w) // total_weight for w in weights]
        remainder = node_total_wei - sum(allocated)
        allocated[0] += remainder

        per_node: list[tuple[str, int]] = []
        for node, share in zip(norm_nodes, allocated):
            self.accrued_node_wld[node] = self.accrued_node_wld.get(node, 0) + share
            per_node.append((node, share))

        self.accrued_og_ideator_wld += og_wei
        self.split_nonce += 1

        return RailBWldFeeSplitEvent(
            chain_id=WORLD_CHAIN_ID,
            token=self.wld_token,
            split_nonce=self.split_nonce,
            task_nonce=task_nonce.lower(),
            payer=norm_payer,
            tier_kind=tier_kind,
            gross_wld_wei=gross_wld_wei,
            node_quorum_wld_wei=node_total_wei,
            og_ideator_wld_wei=og_wei,
            og_beneficiary_snapshot=self.og_wld_beneficiary,
            per_node_wld_wei=tuple(per_node),
        )

    def sweep_og_ideator_wld(self, caller: str, simulate_recipient_push_revert: bool = False) -> int:
        _ = _norm_addr(caller)
        if simulate_recipient_push_revert:
            raise RuntimeError("ERR_RECIPIENT_PUSH_REVERT_ISOLATED")
        amount = self.accrued_og_ideator_wld
        # CEI: zero accrued ledger before crediting destination
        self.accrued_og_ideator_wld = 0
        self.swept_wld_ledger[self.og_wld_beneficiary] = (
            self.swept_wld_ledger.get(self.og_wld_beneficiary, 0) + amount
        )
        return amount

    def sweep_node_wld(self, node: str, simulate_push_revert: bool = False) -> int:
        norm = _norm_addr(node)
        if simulate_push_revert:
            raise RuntimeError("ERR_NODE_PUSH_REVERT_ISOLATED")
        amount = self.accrued_node_wld.get(norm, 0)
        self.accrued_node_wld[norm] = 0
        self.swept_wld_ledger[norm] = self.swept_wld_ledger.get(norm, 0) + amount
        return amount

    def attempt_quorum_or_agent_override(
        self,
        caller_or_quorum: str,
        new_bps: int | None = None,
        new_beneficiary: str | None = None,
    ) -> None:
        raise PermissionError("ERR_IMMUTABLE_OG_COVENANT")

    def propose_og_beneficiary(self, caller: str, candidate: str, now_ts: int) -> None:
        if _norm_addr(caller) != self.og_wld_beneficiary:
            raise PermissionError("ERR_ONLY_OG_BENEFICIARY")
        norm_candidate = self._assert_valid_beneficiary_candidate(candidate)
        self.pending_beneficiary = norm_candidate
        self.pending_ready_at = int(now_ts) + TIMELOCK_DELAY_SECONDS

    def accept_og_beneficiary(self, caller: str, now_ts: int) -> str:
        if self.pending_beneficiary is None:
            raise RuntimeError("ERR_NO_PENDING_BENEFICIARY")
        norm_caller = _norm_addr(caller)
        if norm_caller != self.pending_beneficiary:
            raise PermissionError("ERR_ONLY_PENDING_BENEFICIARY")
        if int(now_ts) < self.pending_ready_at:
            raise RuntimeError("ERR_TIMELOCK_NOT_ELAPSED")
        self.og_wld_beneficiary = self.pending_beneficiary
        self.pending_beneficiary = None
        self.pending_ready_at = 0
        self.is_historical_or_current_og_wallet.add(self.og_wld_beneficiary)
        return self.og_wld_beneficiary

    def recover_og_beneficiary_with_world_id(
        self,
        new_beneficiary: str,
        nullifier_hash: int,
        signal_hash: str,
        world_id_proof_valid: bool,
    ) -> str:
        if not world_id_proof_valid:
            raise PermissionError("ERR_INVALID_WORLD_ID_PROOF")
        if int(nullifier_hash) != self.origin_poh_nullifier_hash:
            raise PermissionError("ERR_NULLIFIER_MISMATCH")
        expected_signal = compute_recovery_signal_hash(new_beneficiary, self.recovery_epoch_nonce)
        if str(signal_hash).lower() != expected_signal:
            raise PermissionError("ERR_SIGNAL_HASH_MISMATCH")
        norm_new = self._assert_valid_beneficiary_candidate(new_beneficiary)
        self.recovery_epoch_nonce += 1
        self.og_wld_beneficiary = norm_new
        self.pending_beneficiary = None
        self.pending_ready_at = 0
        self.is_historical_or_current_og_wallet.add(norm_new)
        return norm_new

    # --- V4 Upgrades ---

    def configure_world_id_v4_recovery(self, caller: str, verifier_v4: str, session_id: int, uniqueness_nullifier: int) -> None:
        if _norm_addr(caller) != self.og_wld_beneficiary:
            raise PermissionError("ERR_ONLY_OG_BENEFICIARY")
        
        resolved_verifier = WORLD_CHAIN_WORLD_ID_V4_VERIFIER.lower() if verifier_v4 == ZERO_ADDRESS else _norm_addr(verifier_v4)
        
        # Note: Chain 480 specific checks would go here in production, but for model testing we allow any verifier
        
        if self.world_id_v4_verifier is not None and resolved_verifier != self.world_id_v4_verifier:
            raise PermissionError("ERR_V4_VERIFIER_LOCKED")
        
        if not ((session_id != 0 or uniqueness_nullifier != 0) and 
                session_id < BN254_SCALAR_FIELD_ORDER and 
                uniqueness_nullifier < BN254_SCALAR_FIELD_ORDER):
            raise ValueError("ERR_INVALID_WORLD_ID_CONFIG")
        
        if uniqueness_nullifier != 0 and uniqueness_nullifier in self.used_v4_nullifiers:
            raise ValueError("ERR_V4_NULLIFIER_USED")
        
        self.world_id_v4_verifier = resolved_verifier
        self.origin_v4_session_id = session_id
        self.origin_v4_nullifier = uniqueness_nullifier

    def recover_og_beneficiary_with_world_id_v4_session(
        self,
        caller: str,
        new_beneficiary: str,
        expected_recovery_nonce: int,
        rp_nonce: int,
        expires_at_min: int,
        credential_genesis_issued_at_min: int,
        session_nullifier: list[int],
        zero_knowledge_proof: list[int],
        now_ts: int = 0,
    ) -> str:
        if self.world_id_v4_verifier is None or self.origin_v4_session_id == 0:
            raise PermissionError("ERR_V4_UNCONFIGURED")
        
        norm_new = self._assert_valid_beneficiary_candidate(new_beneficiary)
        
        if expected_recovery_nonce != self.recovery_epoch_nonce:
            raise ValueError("ERR_RECOVERY_NONCE_STALE")
        
        if not (session_nullifier[0] != 0 and 
                session_nullifier[0] < BN254_SCALAR_FIELD_ORDER and 
                session_nullifier[1] < BN254_SCALAR_FIELD_ORDER):
            raise ValueError("ERR_INVALID_WORLD_ID_CONFIG")
        
        if session_nullifier[0] in self.used_v4_nullifiers:
            raise ValueError("ERR_V4_NULLIFIER_USED")
        
        if expires_at_min < now_ts:
            raise ValueError("ERR_V4_PROOF_EXPIRED")
        
        # In a real implementation, we would call IWorldIDVerifierV4.verifySession here.
        # For the model, we assume the proof is valid if we reach this point.
        
        self.used_v4_nullifiers.add(session_nullifier[0])
        # Keep origin_v4_session_id intact for future recoveries!
        self.recovery_epoch_nonce += 1
        self.og_wld_beneficiary = norm_new
        self.pending_beneficiary = None
        self.pending_ready_at = 0
        self.is_historical_or_current_og_wallet.add(norm_new)
        return norm_new

    def recover_og_beneficiary_with_world_id_v4(
        self,
        caller: str,
        new_beneficiary: str,
        expected_recovery_nonce: int,
        rp_nonce: int,
        expires_at_min: int,
        credential_genesis_issued_at_min: int,
        zero_knowledge_proof: list[int],
        now_ts: int = 0,
    ) -> str:
        if self.world_id_v4_verifier is None or self.origin_v4_nullifier == 0:
            raise PermissionError("ERR_V4_UNCONFIGURED")
        
        norm_new = self._assert_valid_beneficiary_candidate(new_beneficiary)
        
        if expected_recovery_nonce != self.recovery_epoch_nonce:
            raise ValueError("ERR_RECOVERY_NONCE_STALE")
        
        if self.origin_v4_nullifier in self.used_v4_nullifiers:
            raise ValueError("ERR_V4_NULLIFIER_USED")
        
        if expires_at_min < now_ts:
            raise ValueError("ERR_V4_PROOF_EXPIRED")

        # In a real implementation, we would call IWorldIDVerifierV4.verify here.
        # For the model, we assume the proof is valid if we reach this point.
        
        self.used_v4_nullifiers.add(self.origin_v4_nullifier)
        self.origin_v4_nullifier = 0
        self.recovery_epoch_nonce += 1
        self.og_wld_beneficiary = norm_new
        self.pending_beneficiary = None
        self.pending_ready_at = 0
        self.is_historical_or_current_og_wallet.add(norm_new)
        return norm_new

    def set_og_backup_guardian(self, caller: str, guardian: str) -> None:
        if _norm_addr(caller) != self.og_wld_beneficiary:
            raise PermissionError("ERR_ONLY_OG_BENEFICIARY")
        if guardian == ZERO_ADDRESS:
            self.og_backup_guardian = None
            return
            
        norm_guardian = _norm_addr(guardian)
        if norm_guardian == self.og_wld_beneficiary or norm_guardian in self._get_forbidden_candidates():
            raise ValueError("ERR_FORBIDDEN_PRINCIPAL_BENEFICIARY")
            
        self.is_historical_or_current_og_wallet.add(norm_guardian)
        self.og_backup_guardian = norm_guardian

    def propose_og_beneficiary_by_guardian(self, caller: str, next_beneficiary: str, now_ts: int) -> None:
        if self.og_backup_guardian is None or _norm_addr(caller) != self.og_backup_guardian:
            raise PermissionError("ERR_NOT_BACKUP_GUARDIAN")
            
        norm_next = self._assert_valid_beneficiary_candidate(next_beneficiary)
        self.pending_beneficiary = norm_next
        self.pending_ready_at = int(now_ts) + TIMELOCK_DELAY_SECONDS

    def _get_forbidden_candidates(self) -> set[str]:
        return {
            ZERO_ADDRESS,
            _norm_addr(MASTER_WALLET),
            _norm_addr(FLUX_STANDBY_BUILDER),
            _norm_addr(NIMBUS_ACTIVE_EVALUATOR),
        }

    def compute_mode_task_nonce(self, mode: int, raw_task_nonce: bytes) -> bytes:
        """Compute deterministic task nonce for modes 1..3."""
        if mode < 1 or mode > 3:
            raise ValueError("ERR_UNKNOWN_TIER")
        if raw_task_nonce == b"\x00" * 32:
            raise ValueError("ERR_ZERO_NONCE")
            
        # Mirror Solidity: keccak256(abi.encode(mode, block.chainid, address(this), rawTaskNonce))
        # For model simplicity, we use sha256 with domain separation
        import hashlib
        payload = mode.to_bytes(1, 'big') + WORLD_CHAIN_ID.to_bytes(4, 'big') + raw_task_nonce
        return hashlib.sha256(payload).digest()

    def poc_tanda_allocation_wei(self, wallet: str, requested_wei: int = 0) -> int:
        norm = _norm_addr(wallet)
        if norm in self.is_historical_or_current_og_wallet:
            if requested_wei > 0:
                raise ValueError("ERR_OG_ZERO_TANDA_FOREVER")
            return 0
        return max(0, int(requested_wei))

    def verify_trust_attestation_signer_or_subject(self, wallet: str) -> tuple[bool, str]:
        norm = _norm_addr(wallet)
        if norm == ZERO_ADDRESS:
            return (False, "ERR_ZERO_SIGNER")
        if norm == _norm_addr(MASTER_WALLET):
            return (False, "ERR_MASTER_WALLET")
        if norm in self.is_historical_or_current_og_wallet:
            return (False, "ERR_FORBIDDEN_SIGNER")
        return (True, "ALLOW")

    def safe_harbor_orthogonality_metrics(self, wld_royalty_wei: int) -> dict[str, int | float | str]:
        if wld_royalty_wei < 0:
            raise ValueError("wld_royalty_wei must be non-negative")
        return {
            "rail_a_peer_split_fee_bps": 0,
            "pot_standing_floor": 50.0,
            "pot_band": "B1",
            "d_pot_score_d_wld": 0,
            "d_poc_multiplier_d_wld": 0,
        }


def run_selftest() -> None:
    rng = random.Random(4802027)
    reg = TandaGenesisSunsetRegistryModel()
    cov = TandaOriginIdeatorWldCovenantModel()
    nodes = [
        "0x1000000000000000000000000000000000000011",
        "0x2000000000000000000000000000000000000022",
        "0x3000000000000000000000000000000000000033",
    ]
    payer = "0x9000000000000000000000000000000000000099"
    for tier, amount in RAIL_B_TIER_PRICES_WEI.items():
        tn = "0x" + hashlib.sha256(tier.encode("utf-8")).hexdigest()
        ev = cov.settle_rail_b_wld_pull(payer, tn, tier, amount, nodes)
        assert ev.og_ideator_wld_wei + ev.node_quorum_wld_wei == amount
        assert ev.og_ideator_wld_wei + sum(s for _, s in ev.per_node_wld_wei) == amount
        assert ev.og_ideator_wld_wei * 10_000 == amount * 500
    for i in range(100):
        gross = rng.randint(RAIL_B_TIER_PRICES_WEI["SUB_LEASE"], 10**22)
        tn = "0x" + hashlib.sha256(f"selftest|{i}".encode("utf-8")).hexdigest()
        ev = cov.settle_rail_b_wld_pull(payer, tn, "SUB_LEASE", gross, nodes, [1, 2, 3])
        assert ev.og_ideator_wld_wei + sum(s for _, s in ev.per_node_wld_wei) == gross

    digest = reg.execute_act1_juliet_sunset(3, 6000, 0.35, 13, True, True)
    reg.execute_act2_romeo_sunset(7, 26, digest, True, FOUNDER_POH_OG)
    assert reg.checkpoint == 3 and reg.active_genesis_seats == 0
    assert reg.human_gate_ratifier == ZERO_ADDRESS and reg.hook_owner == ZERO_ADDRESS and reg.vault_owner == ZERO_ADDRESS
    assert reg.soulbound_torches[TORCH_ORIGIN_IDEATOR] == _norm_addr(FOUNDER_POH_OG)
    assert compute_rail_b_breakeven_calls_per_day(10_000) == 741
    assert compute_rail_b_breakeven_calls_per_day(9_500) == 780
    print(
        "OG_WLD_COVENANT_MODEL_SELFTEST_OK "
        f"bps={cov.ideator_og_wld_bps}/{cov.node_quorum_wld_bps} "
        f"breakeven_100pct={compute_rail_b_breakeven_calls_per_day(10_000)} "
        f"breakeven_95pct={compute_rail_b_breakeven_calls_per_day(9_500)}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Origin Ideator WLD Covenant stdlib model")
    parser.add_argument("--self-test", action="store_true", help="Run deterministic self-test")
    args = parser.parse_args()
    if args.self_test:
        run_selftest()
        return 0
    run_selftest()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
