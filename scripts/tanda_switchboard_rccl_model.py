"""TandaSwitchboard RCCL model — pure Python stdlib mirror of contracts/TandaSwitchboard.sol.

Zero PII. Zero TANDA minted. d(PoT)/d(Balance)==0, d(PoT)/d(Spend)==0.
Exact integer arithmetic mirrors the Solidity contract semantics.
"""

# --- Constants (mirror Solidity) ---
RCCL_NUMERATOR_BPS = 8000   # 0.80 in basis points numerator
TORCH0_WLD_BPS = 500        # Torch-0 WLD floor: 5% of gross
BPS_DENOMINATOR = 10000     # basis point denominator
RAIL_A_FEE_BPS = 0          # Rail A fee must be zero

# --- Zero-pinned exclusion parity (6 addresses, lowercase hex) ---
ZERO_PINNED_ADDRESSES = frozenset([
    '0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8',
    '0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1',
    '0x3339c511143da4c1654d6a5210A1BBACFa10e1f3',
    '0x9a59fD7274084429fA11EA5575C509a7682062B3',
    '0xFBF30eB4998048d17321Fb916366469bc6308aCC',
    '0x881D8EF5174CC57393120a9B798462F96d107975',
])

# --- Errors (mirror Solidity custom errors) ---
class ErrZeroAddress(Exception): pass
class ErrDuplicateGuardian(Exception): pass
class ErrNotGuardian(Exception): pass
class ErrNoKeysRemaining(Exception): pass
class ErrZeroCommitment(Exception): pass
class ErrEnvelopeAlreadyAnchored(Exception): pass
class ErrZeroPinnedAddress(Exception): pass
class ErrRcclCapExceeded(Exception): pass
class ErrRailAFeeForbidden(Exception): pass
class ErrUsdcToTorch0Forbidden(Exception): pass
class ErrCovenantSealBroken(Exception): pass


def is_zero_pinned(addr: str) -> bool:
    """Return True for the six zero-pinned exclusion parity addresses.

    Accepts both 20-byte (42-char hex with 0x prefix) and 32-byte padded forms.
    Case-insensitive comparison after normalization.
    """
    if not isinstance(addr, str):
        return False
    a = addr.lower()
    # Normalize: strip 0x prefix, pad to 64 hex chars (32 bytes) for comparison
    raw = a[2:] if a.startswith('0x') else a
    # If it's a 40-char (20-byte) address, left-pad to 64
    if len(raw) == 40:
        raw = '0' * 24 + raw
    elif len(raw) != 64:
        return False
    for pinned in ZERO_PINNED_ADDRESSES:
        p_raw = pinned.lower()[2:]
        if len(p_raw) == 40:
            p_raw = '0' * 24 + p_raw
        if raw == p_raw:
            return True
    return False


def _validate_envelope_bytes(data: bytes | str) -> bytes:
    """Validate and normalize envelope commitment to exactly 32 bytes.

    Accepts bytes (must be exactly 32B) or hex string (with or without 0x prefix,
    must decode to exactly 32B). Rejects anything else as zero-PII violation.
    """
    if isinstance(data, bytes):
        if len(data) != 32:
            raise ErrZeroCommitment('envelope commitment must be exactly 32 bytes')
        return data
    if isinstance(data, str):
        h = data[2:] if data.startswith('0x') else data
        try:
            raw = bytes.fromhex(h)
        except ValueError:
            raise ErrZeroCommitment('envelope commitment hex decode failed')
        if len(raw) != 32:
            raise ErrZeroCommitment('envelope commitment must be exactly 32 bytes')
        return raw
    raise ErrZeroCommitment('envelope commitment must be bytes or hex string')


class TandaSwitchboardModel:
    """Pure Python mirror of contracts/TandaSwitchboard.sol.

    Implements anchor_envelope_commitment, stamp_contribution_rccl,
    verify_batch_covenant_seal, sacrifice_guardian_key, is_zero_pinned,
    and zero-PII envelope validation.
    """

    def __init__(self, guardian_a: str, guardian_b: str):
        if not guardian_a or not guardian_b:
            raise ErrZeroAddress('guardians must be nonzero')
        if guardian_a.lower() == guardian_b.lower():
            raise ErrDuplicateGuardian('guardians must be distinct')
        self.guardian_a = guardian_a
        self.guardian_b = guardian_b
        self.active_key_count = 2
        self.anchored_envelopes: set[bytes] = set()
        self.cumulative_rccl_stamped_micros: dict[str, int] = {}
        self.sealed_batch_roots: dict[int, bytes] = {}

    def owner(self) -> str | None:
        """Returns active guardian address or None when all keys sacrificed."""
        if self.active_key_count == 0:
            return None
        return self.guardian_a if self.guardian_a else self.guardian_b

    def sacrifice_guardian_key(self, caller: str) -> None:
        """Sacrifice one guardian key. Irreversible: 2 -> 1 -> 0."""
        if caller.lower() == self.guardian_a.lower() and self.guardian_a:
            self.guardian_a = ''
            self.active_key_count -= 1
        elif caller.lower() == self.guardian_b.lower() and self.guardian_b:
            self.guardian_b = ''
            self.active_key_count -= 1
        else:
            raise ErrNotGuardian(f'caller {caller} is not an active guardian')

    def anchor_envelope_commitment(self, envelope_commitment: bytes | str, challenge_hash: bytes | str, epoch_id: int) -> bytes:
        """Anchor a zero-PII opaque bytes32 envelope commitment. Replay-rejected."""
        env_bytes = _validate_envelope_bytes(envelope_commitment)
        ch_bytes = _validate_envelope_bytes(challenge_hash)
        if env_bytes == bytes(32):
            raise ErrZeroCommitment('envelope commitment is all-zero bytes')
        if ch_bytes == bytes(32):
            raise ErrZeroCommitment('challenge hash is all-zero bytes')
        if env_bytes in self.anchored_envelopes:
            raise ErrEnvelopeAlreadyAnchored(f'envelope {env_bytes.hex()} already anchored')
        self.anchored_envelopes.add(env_bytes)
        return env_bytes

    def stamp_contribution_rccl(self, contributor: str, c_basis_historical_usd_micros: int, delta_micros: int, evidence_commitment: bytes | str) -> dict:
        """Stamp RCCL contribution at 0.80 * C_basis cap. Monotonic cumulative enforcement."""
        if not contributor:
            raise ErrZeroAddress('contributor must be nonzero')
        ev_bytes = _validate_envelope_bytes(evidence_commitment)
        if ev_bytes == bytes(32):
            raise ErrZeroCommitment('evidence commitment is all-zero bytes')
        if is_zero_pinned(contributor):
            raise ErrZeroPinnedAddress(f'contributor {contributor} is zero-pinned')

        cap = (c_basis_historical_usd_micros * RCCL_NUMERATOR_BPS) // BPS_DENOMINATOR
        key = contributor.lower()
        current = self.cumulative_rccl_stamped_micros.get(key, 0)
        new_cumulative = current + delta_micros
        if new_cumulative > cap:
            raise ErrRcclCapExceeded(f'cumulative {new_cumulative} exceeds cap {cap}')

        self.cumulative_rccl_stamped_micros[key] = new_cumulative
        return {
            'contributor': contributor,
            'c_basis_historical_usd_micros': c_basis_historical_usd_micros,
            'delta_micros': delta_micros,
            'cumulative_after': new_cumulative,
            'cap': cap,
            'evidence_commitment': ev_bytes.hex(),
        }

    def verify_batch_covenant_seal(self, epoch_id: int, rail_a_fee_bps: int, gross_wld_wei: int, torch0_wld_wei: int, usdc_to_torch0: int, epoch_covenant_honored: bool, batch_root: bytes | str) -> bool:
        """Verify batch covenant seal. Works across 2, 1, and 0 keys remaining."""
        br_bytes = _validate_envelope_bytes(batch_root)
        if br_bytes == bytes(32):
            raise ErrZeroCommitment('batch root is all-zero bytes')
        if rail_a_fee_bps != 0:
            raise ErrRailAFeeForbidden(f'rail A fee must be 0, got {rail_a_fee_bps}')
        if usdc_to_torch0 != 0:
            raise ErrUsdcToTorch0Forbidden(f'usdc_to_torch0 must be 0, got {usdc_to_torch0}')
        if not epoch_covenant_honored or (torch0_wld_wei * BPS_DENOMINATOR < gross_wld_wei * TORCH0_WLD_BPS):
            raise ErrCovenantSealBroken('covenant seal broken: covenant not honored or torch-0 floor violated')

        self.sealed_batch_roots[epoch_id] = br_bytes
        return True

    @staticmethod
    def tanda_allocation_of(addr: str) -> int:
        """Pure helper: Tanda allocation is always zero (zero TANDA minted)."""
        return 0

    @staticmethod
    def rail_fee_bps() -> int:
        """Rail A fee is always zero."""
        return 0
