// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title TandaSwitchboard
/// @notice RCCL 0.80 stamping, Lock-2 progressive key sacrifice, envelope anchoring, and covenant seal verification.
///         Pure zero-import contract. Zero PII. Zero TANDA minted. d(PoT)/d(Balance)==0, d(PoT)/d(Spend)==0.
contract TandaSwitchboard {
    // --- Constants ---
    uint256 public constant RCCL_NUMERATOR_BPS = 8000;   // 0.80 in basis points numerator
    uint256 public constant TORCH0_WLD_BPS = 500;         // Torch-0 WLD floor: 5% of gross
    uint256 public constant BPS_DENOMINATOR = 10000;      // basis point denominator
    uint16 public constant RAIL_A_FEE_BPS = 0;            // Rail A fee must be zero

    // --- Zero-pinned exclusion parity (6 addresses) ---
    address private constant PIN_0 = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address private constant PIN_1 = 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1;
    address private constant PIN_2 = 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3;
    address private constant PIN_3 = 0x9a59fD7274084429fA11EA5575C509a7682062B3;
    address private constant PIN_4 = 0xFBF30eB4998048d17321Fb916366469bc6308aCC;
    address private constant PIN_5 = 0x881D8EF5174CC57393120a9B798462F96d107975;

    // --- Progressive Key Sacrifice state (2 -> 1 -> 0, irreversible) ---
    address public guardianA;
    address public guardianB;
    uint8 public activeKeyCount;

    // --- Envelope anchoring ---
    mapping(bytes32 => bool) public anchoredEnvelopes;

    // --- RCCL cumulative stamping ---
    mapping(address => uint256) public cumulativeRcclStampedMicros;

    // --- Covenant seal roots ---
    mapping(uint64 => bytes32) public sealedBatchRoots;

    // --- Errors ---
    error ErrZeroAddress();
    error ErrDuplicateGuardian();
    error ErrNotGuardian();
    error ErrNoKeysRemaining();
    error ErrZeroCommitment();
    error ErrEnvelopeAlreadyAnchored();
    error ErrZeroPinnedAddress();
    error ErrRcclCapExceeded();
    error ErrRailAFeeForbidden();
    error ErrUsdcToTorch0Forbidden();
    error ErrCovenantSealBroken();

    // --- Events ---
    event GuardianKeySacrificed(address indexed guardian, uint8 remainingKeys);
    event EnvelopeAnchored(bytes32 indexed envelopeCommitment, bytes32 challengeHash, uint64 epochId, address indexed sender);
    event ContributionRcclStamped(address indexed contributor, uint256 cBasisHistoricalUsdMicros, uint256 deltaMicros, uint256 cumulativeAfter, uint256 cap, bytes32 evidenceCommitment);
    event BatchCovenantSealVerified(uint64 indexed epochId, bytes32 batchRoot, uint8 activeKeyCount, uint256 grossWldWei, uint256 torch0WldWei);

    constructor(address _guardianA, address _guardianB) {
        if (_guardianA == address(0)) revert ErrZeroAddress();
        if (_guardianB == address(0)) revert ErrZeroAddress();
        if (_guardianA == _guardianB) revert ErrDuplicateGuardian();
        guardianA = _guardianA;
        guardianB = _guardianB;
        activeKeyCount = 2;
    }

    /// @notice Returns true for the six zero-pinned exclusion parity addresses.
    function isZeroPinned(address addr) public pure returns (bool) {
        return addr == PIN_0 || addr == PIN_1 || addr == PIN_2 || addr == PIN_3 || addr == PIN_4 || addr == PIN_5;
    }

    /// @notice Sacrifice one guardian key. Irreversible: 2 -> 1 -> 0.
    function sacrificeGuardianKey() external {
        if (msg.sender == guardianA && guardianA != address(0)) {
            guardianA = address(0);
            activeKeyCount -= 1;
            emit GuardianKeySacrificed(msg.sender, activeKeyCount);
        } else if (msg.sender == guardianB && guardianB != address(0)) {
            guardianB = address(0);
            activeKeyCount -= 1;
            emit GuardianKeySacrificed(msg.sender, activeKeyCount);
        } else {
            revert ErrNotGuardian();
        }
    }

    /// @notice Owner is the active guardian; returns address(0) when all keys sacrificed.
    function owner() external view returns (address) {
        if (activeKeyCount == 0) return address(0);
        return guardianA != address(0) ? guardianA : guardianB;
    }

    /// @notice Anchor a zero-PII opaque bytes32 envelope commitment. Replay-rejected.
    function anchorEnvelopeCommitment(bytes32 envelopeCommitment, bytes32 challengeHash, uint64 epochId) external {
        if (envelopeCommitment == bytes32(0)) revert ErrZeroCommitment();
        if (challengeHash == bytes32(0)) revert ErrZeroCommitment();
        if (anchoredEnvelopes[envelopeCommitment]) revert ErrEnvelopeAlreadyAnchored();
        anchoredEnvelopes[envelopeCommitment] = true;
        emit EnvelopeAnchored(envelopeCommitment, challengeHash, epochId, msg.sender);
    }

    /// @notice Stamp RCCL contribution at 0.80 * C_basis cap. Monotonic cumulative enforcement.
    function stampContributionRccl(address contributor, uint256 cBasisHistoricalUsdMicros, uint256 deltaMicros, bytes32 evidenceCommitment) external {
        if (contributor == address(0)) revert ErrZeroAddress();
        if (evidenceCommitment == bytes32(0)) revert ErrZeroCommitment();
        if (isZeroPinned(contributor)) revert ErrZeroPinnedAddress();

        uint256 cap = (cBasisHistoricalUsdMicros * RCCL_NUMERATOR_BPS) / BPS_DENOMINATOR;
        uint256 newCumulative = cumulativeRcclStampedMicros[contributor] + deltaMicros;
        if (newCumulative > cap) revert ErrRcclCapExceeded();

        cumulativeRcclStampedMicros[contributor] = newCumulative;
        emit ContributionRcclStamped(contributor, cBasisHistoricalUsdMicros, deltaMicros, newCumulative, cap, evidenceCommitment);
    }

    /// @notice Verify batch covenant seal. Works permissionlessly across 2, 1, and 0 keys remaining.
    function verifyBatchCovenantSeal(uint64 epochId, uint16 railAFeeBps, uint256 grossWldWei, uint256 torch0WldWei, uint256 usdcToTorch0, bool epochCovenantHonored, bytes32 batchRoot) external returns (bool) {
        if (batchRoot == bytes32(0)) revert ErrZeroCommitment();
        if (railAFeeBps != 0) revert ErrRailAFeeForbidden();
        if (usdcToTorch0 != 0) revert ErrUsdcToTorch0Forbidden();
        if (!epochCovenantHonored || (torch0WldWei * BPS_DENOMINATOR < grossWldWei * TORCH0_WLD_BPS)) revert ErrCovenantSealBroken();

        sealedBatchRoots[epochId] = batchRoot;
        emit BatchCovenantSealVerified(epochId, batchRoot, activeKeyCount, grossWldWei, torch0WldWei);
        return true;
    }

    /// @notice Pure helper: Tanda allocation is always zero (zero TANDA minted).
    function tandaAllocationOf(address) public pure returns (uint256) {
        return 0;
    }

    /// @notice Rail A fee is always zero.
    function railAFeeBps() public pure returns (uint16) {
        return 0;
    }
}
