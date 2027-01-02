#!/usr/bin/env python3
"""Blood v0.0.30 formal reference vectors , CCCLP v2.2, RCCL, snapSettleMath.

Deterministic pure-stdlib oracle (seed 20270118). No external dependencies.
Prints a JSON summary when run as main so Python, JS BigInt, and Blood v0.0.30
can verify bit-for-bit parity against the same fixed vectors.

Track 1 , CCCLP v2.2 covenant lifecycle:
  States: BUILDING_ACTIVE -> ACTIVE_SEALED_STEWARD -> SEAL_PAUSED_DORMANT
          (after 13 idle weeks, preserving lifetime history)
          -> PROBATION_REDEEMING (33:1 paydown) -> REDEEMED_HISTORICAL_SCAR.
  Invariants:
    Law A: weekly burst ceiling of +150 bp on seal progress.
    HOLD_ADD_BONUS_ZERO_ON_SLASH: active_bonus_bp == 0 immediately on slash.
    RCCL integer rebate cap: rebate_wei = (8000 * c_basis_wei) // 10000 <= c_basis_wei.
    Key sacrifice counter: strictly non-increasing 2 -> 1 -> 0.

Track 2 , snapSettleMath exact integer split conservation:
  split_exact(total_units, n_seats): remainder = total_units % n_seats gets +1
  to the first remainder seats; sum(shares) == total_units exactly (zero atom
  drift, zero bps fee).
  generate_100k_digest(count=100000, seed=20270118): deterministic LCG feeding
  an FNV-1a 64-bit accumulator and a SHA-256 hex digest over all vectors.
"""

import argparse
import hashlib
import json
import sys

# ===
# Track 1 constants , CCCLP v2.2
# ===

SEED = 20270118

STATE_BUILDING_ACTIVE = "BUILDING_ACTIVE"
STATE_ACTIVE_SEALED_STEWARD = "ACTIVE_SEALED_STEWARD"
STATE_SEAL_PAUSED_DORMANT = "SEAL_PAUSED_DORMANT"
STATE_PROBATION_REDEEMING = "PROBATION_REDEEMING"
STATE_REDEEMED_HISTORICAL_SCAR = "REDEEMED_HISTORICAL_SCAR"

CCCLP_STATES = (
    STATE_BUILDING_ACTIVE,
    STATE_ACTIVE_SEALED_STEWARD,
    STATE_SEAL_PAUSED_DORMANT,
    STATE_PROBATION_REDEEMING,
    STATE_REDEEMED_HISTORICAL_SCAR,
)

# Law A: maximum seal-progress burst per week, in basis points.
LAW_A_WEEKLY_BURST_CEILING_BP = 150

# Idle weeks before a sealed steward decays into dormant (history preserved).
DORMANT_AFTER_IDLE_WEEKS = 13

# Probation paydown ratio: 33 parts repaid per 1 part of scar.
PROBATION_PAYDOWN_NUMERATOR = 33
PROBATION_PAYDOWN_DENOMINATOR = 1

# RCCL integer rebate cap (TandaSwitchboard): numerator bps over 10000.
RCCL_REBATE_NUMERATOR_BPS = 8000
RCCL_BPS_DENOMINATOR = 10000


class CcclpInvariantError(Exception):
    """Raised when a CCCLP transition would violate a covenant invariant."""


def law_a_weekly_progress(current_bp, requested_bp):
    """Law A burst ceiling: weekly progress never exceeds +150 bp.

    Returns the capped increment (min(requested, ceiling)), not an absolute
    level; callers accumulate it. Never negative, never above ceiling.
    """
    if current_bp < 0 or requested_bp < 0:
        raise CcclpInvariantError("negative progress basis points rejected")
    return min(requested_bp, LAW_A_WEEKLY_BURST_CEILING_BP)


def apply_slash(state):
    """HOLD_ADD_BONUS_ZERO_ON_SLASH: a slash zeroes the active bonus instantly.

    Returns (new_state, active_bonus_bp) with active_bonus_bp forced to 0.
    """
    return state, 0


def rccl_rebate_wei(c_basis_wei):
    """TandaSwitchboard RCCL integer rebate cap.

    rebate_wei = (8000 * c_basis_wei) // 10000, which is <= c_basis_wei for
    every non-negative c_basis_wei (non-minting: the rebate can never exceed
    the basis itself).
    """
    if c_basis_wei < 0:
        raise CcclpInvariantError("negative c_basis_wei rejected")
    return (RCCL_REBATE_NUMERATOR_BPS * c_basis_wei) // RCCL_BPS_DENOMINATOR


class CcclpLifecycle:
    """Deterministic CCCLP v2.2 four-state transition machine with history."""

    def __init__(self, seed=SEED):
        self.seed = seed
        self.state = STATE_BUILDING_ACTIVE
        self.seal_progress_bp = 0
        self.active_bonus_bp = 0
        self.idle_weeks = 0
        self.lifetime_epochs = 0          # preserved across dormant + probation
        self.lifetime_history = []        # append-only; never erased
        self.keys_remaining = 2           # 2 -> 1 -> 0, strictly non-increasing
        self.probation_redeemed_units = 0
        self.scar_units = 0

    def _record(self, event):
        self.lifetime_history.append((self.state, event))

    def step_week(self, requested_bp=0, slashed=False, idle=False):
        """Advance one week under the covenant rules. Returns the new state."""
        if slashed:
            # Law A holds even through a slash; bonus is zeroed immediately.
            self.seal_progress_bp += law_a_weekly_progress(
                self.seal_progress_bp, requested_bp)
            self.state, self.active_bonus_bp = apply_slash(self.state)
            self._record("slash")
        else:
            self.seal_progress_bp += law_a_weekly_progress(
                self.seal_progress_bp, requested_bp)
            if self.seal_progress_bp >= 10000 and self.state == STATE_BUILDING_ACTIVE:
                self.state = STATE_ACTIVE_SEALED_STEWARD
                self._record("sealed")

        if idle:
            self.idle_weeks += 1
        else:
            self.idle_weeks = 0

        if (self.state == STATE_ACTIVE_SEALED_STEWARD
                and self.idle_weeks >= DORMANT_AFTER_IDLE_WEEKS):
            # Dormant decay preserves lifetime_epochs and lifetime_history.
            self.state = STATE_SEAL_PAUSED_DORMANT
            self._record("dormant")

        self.lifetime_epochs += 1
        return self.state

    def enter_probation(self, scar_units):
        """Slash into probation: bonus zeroed, scar recorded, history kept."""
        if self.state not in (STATE_ACTIVE_SEALED_STEWARD, STATE_SEAL_PAUSED_DORMANT):
            raise CcclpInvariantError("probation entry requires a sealed or dormant state")
        self.state = STATE_PROBATION_REDEEMING
        self.active_bonus_bp = 0
        self.scar_units = scar_units
        self.probation_redeemed_units = 0
        self._record("probation_entry")
        return self.state

    def paydown(self, payment_units):
        """33:1 paydown against the scar. Returns remaining scar units."""
        if self.state != STATE_PROBATION_REDEEMING:
            raise CcclpInvariantError("paydown requires PROBATION_REDEEMING state")
        if payment_units < 0:
            raise CcclpInvariantError("negative paydown rejected")
        self.probation_redeemed_units += payment_units
        repaid = (payment_units * PROBATION_PAYDOWN_DENOMINATOR) // PROBATION_PAYDOWN_NUMERATOR
        self.scar_units = max(0, self.scar_units - repaid)
        if self.scar_units == 0:
            self.state = STATE_REDEEMED_HISTORICAL_SCAR
            self._record("redeemed")
        return self.scar_units

    def sacrifice_key(self):
        """Guardian key sacrifice: counter strictly non-increasing 2 -> 1 -> 0."""
        if self.keys_remaining <= 0:
            raise CcclpInvariantError("no keys remaining to sacrifice")
        self.keys_remaining -= 1
        self._record("key_sacrifice")
        return self.keys_remaining


# ===
# Track 2 constants , snapSettleMath
# ===

# Deterministic LCG (Knuth MMIX parameters), 64-bit wrapping.
LCG_MULTIPLIER = 6364136223846793005
LCG_INCREMENT = 1442695040888963407
UINT64_MASK = (1 << 64) - 1

# FNV-1a 64-bit offset basis and prime.
FNV_OFFSET_BASIS_64 = 0xCBF29CE484222325
FNV_PRIME_64 = 0x100000001B3


def split_exact(total_units, n_seats):
    """Exact integer split with zero atom drift and zero bps fee.

    remainder = total_units % n_seats; each of the first `remainder` seats
    receives one extra unit. sum(shares) == total_units exactly.
    """
    if n_seats < 1:
        raise ValueError("n_seats must be >= 1")
    if total_units < 0:
        raise ValueError("total_units must be >= 0")
    base, remainder = divmod(total_units, n_seats)
    return [base + (1 if i < remainder else 0) for i in range(n_seats)]


class Lcg64:
    """Deterministic 64-bit linear congruential generator."""

    def __init__(self, seed):
        self.state = seed & UINT64_MASK

    def next(self):
        self.state = (self.state * LCG_MULTIPLIER + LCG_INCREMENT) & UINT64_MASK
        return self.state


def fnv1a_64(data, state=FNV_OFFSET_BASIS_64):
    """FNV-1a 64-bit accumulator over bytes."""
    for byte in data:
        state ^= byte
        state = (state * FNV_PRIME_64) & UINT64_MASK
    return state


def generate_100k_digest(count=100000, seed=SEED):
    """Deterministic vector digest over `count` LCG-generated 8-byte vectors.

    Each vector is the big-endian encoding of one LCG output. Every vector is
    fed into a running FNV-1a 64-bit accumulator and into a SHA-256 stream, so
    Python, JS BigInt, and Blood v0.0.30 can verify bit-for-bit parity.

    Returns dict with fnv1a_64 hex, sha256 hex digest, count, and seed.
    """
    lcg = Lcg64(seed)
    sha = hashlib.sha256()
    fnv_state = FNV_OFFSET_BASIS_64
    for _ in range(count):
        value = lcg.next()
        vec = value.to_bytes(8, "big")
        sha.update(vec)
        fnv_state = fnv1a_64(vec, fnv_state)
    return {
        "count": count,
        "seed": seed,
        "fnv1a_64": format(fnv_state, "016x"),
        "sha256": sha.hexdigest(),
    }


# ===
# Oracle summary (Track 1 + Track 2) for cross-language parity checks
# ===

def build_reference_vectors():
    """Build the full deterministic reference vector set."""
    # Track 1: lifecycle walk, Law A, slash bonus zeroing, dormant history,
    # 33:1 paydown to REDEEMED_HISTORICAL_SCAR, key sacrifice monotonicity.
    lc = CcclpLifecycle(seed=SEED)
    trace = []
    for week in range(70):
        requested = LAW_A_WEEKLY_BURST_CEILING_BP * 3  # over ceiling on purpose
        new_state = lc.step_week(requested_bp=requested, idle=(week >= 20))
        trace.append({
            "week": week,
            "state": new_state,
            "seal_progress_bp": lc.seal_progress_bp,
            "active_bonus_bp": lc.active_bonus_bp,
            "idle_weeks": lc.idle_weeks,
            "lifetime_epochs": lc.lifetime_epochs,
        })

    # Slash zeroes the bonus immediately (HOLD_ADD_BONUS_ZERO_ON_SLASH).
    lc.active_bonus_bp = 500
    lc.state, lc.active_bonus_bp = apply_slash(lc.state)
    bonus_after_slash = lc.active_bonus_bp
    assert bonus_after_slash == 0

    # Probation paydown to REDEEMED_HISTORICAL_SCAR at 33:1.
    probation = CcclpLifecycle(seed=SEED)
    for week in range(67):
        probation.step_week(requested_bp=LAW_A_WEEKLY_BURST_CEILING_BP)
    probation.enter_probation(scar_units=PROBATION_PAYDOWN_DENOMINATOR * 3)
    scar_after = None
    guard = 0
    while probation.state == STATE_PROBATION_REDEEMING and guard < 1000:
        scar_after = probation.paydown(PROBATION_PAYDOWN_NUMERATOR)
        guard += 1

    # Key sacrifice counter strictly non-increasing.
    keys = CcclpLifecycle(seed=SEED)
    key_trace = [keys.keys_remaining]
    for _ in range(2):
        key_trace.append(keys.sacrifice_key())

    # RCCL rebate cap sweep across 0..10^18 (sampled deterministically).
    rccl_ok = True
    rccl_samples = []
    probes = [0, 1, 9999, 10000, 8000, 2**63]
    step = 10**18 // 997  # deterministic coarse sweep
    probes += list(range(0, 10**18 + 1, max(step, 1)))[:998]
    for c in sorted(set(probes)):
        rebate = rccl_rebate_wei(c)
        if rebate > c:
            rccl_ok = False
        if len(rccl_samples) < 5:
            rccl_samples.append({"c_basis_wei": c, "rebate_wei": rebate})

    # Track 2: split conservation across N=2..256 and the 100k digest.
    split_ok = True
    for n in range(2, 257):
        for total in (0, 1, n - 1, n, n + 1, 10**12 + n):
            shares = split_exact(total, n)
            if sum(shares) != total or len(shares) != n:
                split_ok = False
    digest = generate_100k_digest(count=100000, seed=SEED)

    return {
        "seed": SEED,
        "track1_ccclp_v2_2": {
            "law_a_weekly_burst_ceiling_bp": LAW_A_WEEKLY_BURST_CEILING_BP,
            "dormant_after_idle_weeks": DORMANT_AFTER_IDLE_WEEKS,
            "probation_paydown_ratio": "33:1",
            "states": list(CCCLP_STATES),
            "trace_tail": trace[-5:],
            "bonus_after_slash_bp": bonus_after_slash,
            "final_state_after_paydown": probation.state,
            "scar_units_after_paydown": probation.scar_units,
            "lifetime_epochs_preserved": probation.lifetime_epochs > 0,
            "key_sacrifice_trace": key_trace,
            "rccl_rebate_cap_holds": rccl_ok,
            "rccl_samples": rccl_samples,
        },
        "track2_snapsettlemath": {
            "split_conservation_ok": split_ok,
            "digest": digest,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Blood v0.0.30 CCCLP/RCCL/snapSettleMath reference vectors")
    parser.add_argument("--count", type=int, default=100000,
                        help="vector count for generate_100k_digest (default 100000)")
    parser.add_argument("--seed", type=int, default=SEED,
                        help=f"LCG seed (default {SEED})")
    args = parser.parse_args(argv)

    vectors = build_reference_vectors()
    if args.count != 100000 or args.seed != SEED:
        vectors["track2_snapsettlemath"]["digest"] = generate_100k_digest(
            count=args.count, seed=args.seed)
    json.dump(vectors, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())