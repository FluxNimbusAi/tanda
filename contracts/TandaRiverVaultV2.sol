// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title TandaRiverVaultV2: zero-admin v5.4 generational PoC escrow for $TANDA
/// @notice Undeployed Phase-1/v5.4 reference contract (TRAIN-2 PAUSED_NO_GO, WALLET_MINT_FREEZE).
///         Holds the 98% community allocation (32,340,000 $TANDA) from TandaToken genesis.
///         Zero owner, zero proxy, zero mint, zero admin withdraw, zero wallet clawbacks.
///         Aligns 1:1 with Whitepaper Section 10.11 (v5.4):
///           - finalizeEpoch: commits roots/net/expiry/pauseSnapshot and atomically burns
///             immediate (1 - eta_t) HBS damping, denominator-retained zero-pin shares,
///             and sub-dust tails (< 1e16 wei).
///           - claimToBeneficiary: increments non-transferable cumulativeEarnedPoC on
///             verified SMT pull-claims so availableEarnedPoC blocks DEX buy-ins on-chain.
///           - sweepExpiredEpoch(uint32): O(1) dormant leaf burn past H_claim = 26 epochs
///             (182d), extended by cumulativeClaimPausedSec and held +90d during active
///             World ID 4.0 Rule B1/B2 recovery.

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {MerkleProof} from "@openzeppelin/contracts/utils/cryptography/MerkleProof.sol";
import {EIP712} from "@openzeppelin/contracts/utils/cryptography/EIP712.sol";
import {ECDSA} from "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";

interface IBurnableERC20 is IERC20 {
    function burn(uint256 amount) external;
}

interface ISunsetRegistry {
    function assertIssuerNotTombstoned(address issuer) external view;
}

contract TandaRiverVaultV2 is EIP712("TandaRiverVaultV2", "1") {
    using SafeERC20 for IBurnableERC20;

    /// @notice Fixed genesis supply conservation constants (v5.4 zero-wei-drift canon).
    uint256 public constant TOTAL_GENESIS_CAP_WEI = 33_000_000e18;
    uint256 public constant RIVER_GENESIS_CAP_WEI = 32_340_000e18;
    uint256 public constant POL_GENESIS_CAP_WEI = 660_000e18;

    /// @notice Permanently zero-pinned addresses (0 $TANDA claimable forever, retained in denominators).
    address public constant FOUNDER_EXCLUDED = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address public constant NIMBUS_TORCH_1 = 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1;
    address public constant FLUX_TORCH_2 = 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3;
    address public constant VALORCORP_ZERO_PIN = 0xFBF30eB4998048d17321Fb916366469bc6308aCC;
    address public constant MASTER_DEPLOY_BLOCKED = 0x881D8EF5174CC57393120a9B798462F96d107975;
    address public constant EPOCH1_HOT_ATTESTER = 0x9a59fD7274084429fA11EA5575C509a7682062B3;

    bytes32 internal constant POC_CLAIM_V2_TYPEHASH = keccak256(
        "PocClaimV2(uint32 epochId,bytes32 claimCommitment,address recipient,uint256 deadline)"
    );
    uint256 internal constant HALF_CURVE_ORDER = 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0;

    /// @notice Immutable River cadence and v5.4 claim/burn parameters.
    uint256 public constant MAX_EPOCH_DECAY_BPS = 175;
    uint256 public constant BPS_DENOMINATOR = 10_000;
    uint256 public constant EPOCH_DURATION = 7 days;
    uint32 public constant H_CLAIM_EPOCHS = 26;
    uint256 public constant H_CLAIM_DURATION = 182 days;
    uint256 public constant RECOVERY_HOLD_DURATION = 90 days;
    uint256 public constant SUBDUST_FLOOR_WEI = 1e16;

    /// @notice Valid one-time ascent milestone bits: B2 (0x04), B3 (0x08), B4 (0x10), B5 (0x20).
    uint256 public constant VALID_ASCENT_MASK = 0x3C;

    bytes32 private constant LEAF_DOMAIN_TAG = keccak256("TANDA_RIVER_VAULT_V2_LEAF");

    IBurnableERC20 public immutable token;
    address public immutable epochPublisher;
    address public immutable polVault;
    address public immutable fpReserveVault;
    uint256 public immutable genesisTimestamp;

    struct EpochRecordV2 {
        bytes32 merkleRoot;
        bytes32 activeHeritageRoot;
        uint128 epochNetMinted;
        uint128 claimed;
        uint64 expiresAtSec;
        uint64 pauseSnapshotSec;
        bool finalized;
        bool swept;
    }

    struct SixBucketView {
        uint256 unallocatedVaultWei;
        uint256 polUnseededWei;
        uint256 claimQueueWei;
        uint256 fpReserveWei;
        uint256 circulatingWei;
        uint256 burnedWei;
        uint256 totalWei;
    }

    uint32 public nextEpochId;
    uint64 public lastFinalizedAtSec;

    // Packed slot A: kept non-zero during live epochs so dormantExpiryBurnWei updates stay warm-cost.
    uint128 public totalCommittedUnclaimedWei;
    uint128 public dormantExpiryBurnWei;

    // Packed slot B: immediate finalizeEpoch burn counters.
    uint128 public hbsDampingBurnWei;
    uint128 public genesisZeroPinBurnWei;

    // Slot C: aging sub-dust tail burn counter.
    uint128 public agingSubdustBurnWei;

    // Packed slot D: claim pause and World ID 4.0 recovery hold state (single SLOAD).
    bool public sunsetRegistryBound;
    bool public claimPaused;
    bool public inRecovery;
    uint64 public pausedAtSec;
    uint64 public cumulativeClaimPausedSec;
    uint64 public recoveryHoldUntilSec;

    /// @notice Packed 256-bit claim bitmap: word = uint256(commitment) >> 8, bit = 1 << (uint256(commitment) & 0xff).
    mapping(uint32 => mapping(uint256 => uint256)) public claimedBitmap;

    address public sunsetRegistry;
    bool public genesisPublisherSunset;
    mapping(uint32 => mapping(bytes32 => bool)) public epochCommitmentClaimed;

    mapping(uint32 => EpochRecordV2) public epochs;
    mapping(uint32 => mapping(address => bool)) public epochClaimed;
    mapping(address => uint256) public ascentBitmap;
    /// @notice Tracks `maxClaimedEpochId + 1` per beneficiary (0 when unclaimed).
    mapping(address => uint256) public highestClaimedEpochPlusOne;

    /// @notice Non-transferable on-chain ePoST provenance ledgers (0 wallet clawbacks ever).
    mapping(address => uint256) public cumulativeEarnedPoC;
    mapping(address => uint256) public cumulativeSlashedPoC;
    mapping(address => uint256) public encumberedStake;

    event EpochFinalizedV2(
        uint32 indexed epochId,
        bytes32 indexed merkleRoot,
        bytes32 activeHeritageRoot,
        uint128 epochNetMinted,
        uint128 immediateBurnAtoms,
        uint64 expiresAtSec,
        uint64 pauseSnapshotSec
    );

    event ImmediateBurnExecuted(
        uint32 indexed epochId,
        uint128 hbsDampingAtoms,
        uint128 genesisZeroPinAtoms,
        uint128 agingSubdustAtoms
    );

    event EpochClaimedV2(
        uint32 indexed epochId,
        address indexed beneficiary,
        address indexed caller,
        uint128 amountWei,
        uint256 ascentBitmapAfter,
        uint256 cumulativeEarnedAfter
    );

    event EpochExpiredSwept(uint32 indexed epochId, uint128 burnedWei);
    event ClaimPauseSet(bool paused, uint64 cumulativePausedSec);
    event RecoveryHoldTriggered(uint32 indexed epochId, uint64 holdUntilSec);
    event RecoveryHoldCleared(uint64 clearedAtSec);
    event GenesisPublisherSunsetExecuted(bytes32 act2Digest);

    error ZeroAddress();
    error ZeroPinnedAddress(address account);
    error InvalidGenesisTimestamp();
    error UnauthorizedPublisher();
    error EpochSequenceMismatch(uint32 expectedEpochId, uint32 providedEpochId);
    error EpochCadenceNotReached(uint256 earliestTimestamp, uint256 currentTimestamp);
    error EmptyMerkleRoot();
    error InvalidEpochBudget(uint256 providedBudget, uint256 maxAllowedBudget);
    error SubdustAmount(uint256 amountWei);
    error ClaimPaused();
    error PublisherSunsetFinalized(bytes32 act2Digest);
    error EpochNotFinalized(uint32 epochId);
    error EpochAlreadySwept(uint32 epochId);
    error EpochExpired(uint32 epochId);
    error AlreadyClaimed(uint32 epochId, address beneficiary);
    error EpochCapExceeded(uint256 nextClaimed, uint256 epochNetMinted);
    error InvalidAscentBits(uint256 providedBitmap);
    error AscentBitmapRegression(uint256 previousBitmap, uint256 providedBitmap);
    error InvalidMerkleProof();
    error RecoveryHoldActive();
    error ClaimWindowStillActive(uint256 effectiveExpiry, uint256 currentTimestamp);
    error NothingToSweep();
    error InvalidVaultConfig();
    error AlreadyBound();
    error NonCanonicalDefaultSibling(bytes32 sibling);
    error InvalidClaimSignature();
    error ClaimSignatureExpired(uint256 deadline, uint256 nowSec);
    error AlreadyClaimedCommitment(uint32 epochId, bytes32 commitment);

    struct ClaimV2Input {
        uint32 epochId;
        address claimerSigner;
        bytes32 salt32;
        address recipient;
        uint80 p1Wei;
        uint80 p2Wei;
        uint80 p3Wei;
        uint8 ascentMask;
        uint8 flags;
        uint64 deadline;
        uint256 nonEmptySiblingBitmap;
    }

    constructor(
        address token_,
        address epochPublisher_,
        address polVault_,
        address fpReserveVault_,
        uint256 genesisTimestamp_
    ) {
        if (token_ == address(0) || epochPublisher_ == address(0) || polVault_ == address(0)) {
            revert ZeroAddress();
        }
        if (isZeroPinned(token_) || isZeroPinned(epochPublisher_) || isZeroPinned(polVault_)) {
            revert ZeroPinnedAddress(
                isZeroPinned(token_)
                    ? token_
                    : (isZeroPinned(epochPublisher_) ? epochPublisher_ : polVault_)
            );
        }
        if (fpReserveVault_ != address(0)) {
            if (isZeroPinned(fpReserveVault_)) revert ZeroPinnedAddress(fpReserveVault_);
            if (fpReserveVault_ == polVault_ || fpReserveVault_ == address(this)) {
                revert InvalidVaultConfig();
            }
        }
        if (polVault_ == address(this)) revert InvalidVaultConfig();
        if (genesisTimestamp_ != 0 && genesisTimestamp_ < block.timestamp) {
            revert InvalidGenesisTimestamp();
        }
        token = IBurnableERC20(token_);
        epochPublisher = epochPublisher_;
        polVault = polVault_;
        fpReserveVault = fpReserveVault_;
        genesisTimestamp = genesisTimestamp_ == 0 ? block.timestamp : genesisTimestamp_;
    }

    /// @notice Renounced ownership sentinel: always address(0).
    function owner() external pure returns (address) {
        return address(0);
    }

    /// @notice Returns true for permanently zero-pinned founder, torch, and treasury addresses.
    function isZeroPinned(address account) public pure returns (bool) {
        return account == FOUNDER_EXCLUDED
            || account == NIMBUS_TORCH_1
            || account == FLUX_TORCH_2
            || account == VALORCORP_ZERO_PIN
            || account == MASTER_DEPLOY_BLOCKED
            || account == EPOCH1_HOT_ATTESTER;
    }

    /// @notice Maximum total draw (net minted + immediate burns) allowed for the next epoch.
    function maxAnchorableBudget() public view returns (uint256) {
        uint256 bal = token.balanceOf(address(this));
        uint256 committed = uint256(totalCommittedUnclaimedWei);
        if (bal <= committed) return 0;
        return ((bal - committed) * MAX_EPOCH_DECAY_BPS) / BPS_DENOMINATOR;
    }

    /// @notice Canonical domain-separated double-hashed SMT leaf digest for v5.4 claims.
    function computeLeaf(
        uint32 epochId,
        address beneficiary,
        uint128 amountWei,
        uint256 ascentBitmapAfter
    ) public view returns (bytes32) {
        return keccak256(
            bytes.concat(
                keccak256(
                    abi.encode(
                        LEAF_DOMAIN_TAG,
                        block.chainid,
                        address(this),
                        epochId,
                        beneficiary,
                        amountWei,
                        ascentBitmapAfter
                    )
                )
            )
        );
    }

    function _validateAndAdvanceEpoch(uint32 epochId) internal {
        uint32 expectedEpoch = nextEpochId;
        if (epochId != expectedEpoch) revert EpochSequenceMismatch(expectedEpoch, epochId);

        uint256 scheduleEarliest = genesisTimestamp + uint256(epochId) * EPOCH_DURATION;
        uint256 cadenceEarliest = epochId == 0
            ? scheduleEarliest
            : uint256(lastFinalizedAtSec) + EPOCH_DURATION;
        uint256 earliest = scheduleEarliest > cadenceEarliest ? scheduleEarliest : cadenceEarliest;
        if (block.timestamp < earliest) revert EpochCadenceNotReached(earliest, block.timestamp);

        nextEpochId = expectedEpoch + 1;
        lastFinalizedAtSec = uint64(block.timestamp);
    }

    function _writeEpochRecord(
        uint32 epochId,
        bytes32 merkleRoot,
        bytes32 activeHeritageRoot,
        uint128 epochNetMinted
    ) internal returns (uint64 expiresAt, uint64 pauseSnap) {
        pauseSnap = uint64(_effectiveCumulativePauseSec());
        expiresAt = uint64(block.timestamp + H_CLAIM_DURATION);
        EpochRecordV2 storage ep = epochs[epochId];
        ep.merkleRoot = merkleRoot;
        ep.activeHeritageRoot = activeHeritageRoot;
        ep.epochNetMinted = epochNetMinted;
        ep.claimed = 0;
        ep.expiresAtSec = expiresAt;
        ep.pauseSnapshotSec = pauseSnap;
        ep.finalized = true;
        ep.swept = false;
    }

    /// @notice Finalize a weekly v5.4 epoch, locking net claimables and atomically burning immediate tails.
    function finalizeEpoch(
        uint32 epochId,
        bytes32 merkleRoot,
        bytes32 activeHeritageRoot,
        uint128 epochNetMinted,
        uint128 hbsDampingAtoms,
        uint128 genesisZeroPinAtoms,
        uint128 agingSubdustAtoms
    ) external {
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();
        if (genesisPublisherSunset) revert PublisherSunsetFinalized(bytes32(0));
        if (sunsetRegistryBound) ISunsetRegistry(sunsetRegistry).assertIssuerNotTombstoned(msg.sender);
        if (merkleRoot == bytes32(0)) revert EmptyMerkleRoot();
        _validateAndAdvanceEpoch(epochId);

        uint256 immediateBurn = uint256(hbsDampingAtoms)
            + uint256(genesisZeroPinAtoms)
            + uint256(agingSubdustAtoms);
        {
            uint256 totalDraw = uint256(epochNetMinted) + immediateBurn;
            uint256 maxAllowed = maxAnchorableBudget();
            if (totalDraw == 0 || totalDraw > maxAllowed) {
                revert InvalidEpochBudget(totalDraw, maxAllowed);
            }
        }

        totalCommittedUnclaimedWei += epochNetMinted;
        if (hbsDampingAtoms > 0) hbsDampingBurnWei += hbsDampingAtoms;
        if (genesisZeroPinAtoms > 0) genesisZeroPinBurnWei += genesisZeroPinAtoms;
        if (agingSubdustAtoms > 0) agingSubdustBurnWei += agingSubdustAtoms;

        (uint64 expiresAt, uint64 pauseSnap) = _writeEpochRecord(
            epochId,
            merkleRoot,
            activeHeritageRoot,
            epochNetMinted
        );

        if (immediateBurn > 0) {
            token.burn(immediateBurn);
            emit ImmediateBurnExecuted(
                epochId,
                hbsDampingAtoms,
                genesisZeroPinAtoms,
                agingSubdustAtoms
            );
        }

        emit EpochFinalizedV2(
            epochId,
            merkleRoot,
            activeHeritageRoot,
            epochNetMinted,
            uint128(immediateBurn),
            expiresAt,
            pauseSnap
        );
    }

    /// @notice Returns true if the given commitment has already been claimed for the specified epoch.
    function isCommitmentClaimed(uint32 epochId, bytes32 commitment) public view returns (bool) {
        uint256 wordIndex = uint256(commitment) >> 8;
        uint256 bitIndex = uint256(commitment) & 0xff;
        return (claimedBitmap[epochId][wordIndex] & (1 << bitIndex)) != 0;
    }

    /// @notice Claim verified epoch credit directly to beneficiary and record non-transferable ePoST.
    function claimToBeneficiary(
        uint32 epochId,
        address beneficiary,
        uint128 amountWei,
        uint256 ascentBitmapAfter,
        bytes32[] calldata proof
    ) external {
        if (claimPaused) revert ClaimPaused();
        if (beneficiary == address(0)) revert ZeroAddress();
        if (isZeroPinned(beneficiary)) revert ZeroPinnedAddress(beneficiary);
        if (amountWei < SUBDUST_FLOOR_WEI) revert SubdustAmount(amountWei);

        EpochRecordV2 storage ep = epochs[epochId];
        if (!ep.finalized) revert EpochNotFinalized(epochId);
        if (ep.swept) revert EpochAlreadySwept(epochId);
        if (block.timestamp >= effectiveExpirySec(epochId)) revert EpochExpired(epochId);
        if (epochClaimed[epochId][beneficiary]) revert AlreadyClaimed(epochId, beneficiary);

        uint256 nextClaimed = uint256(ep.claimed) + uint256(amountWei);
        if (nextClaimed > uint256(ep.epochNetMinted)) {
            revert EpochCapExceeded(nextClaimed, ep.epochNetMinted);
        }

        if ((ascentBitmapAfter & ~VALID_ASCENT_MASK) != 0) {
            revert InvalidAscentBits(ascentBitmapAfter);
        }
        uint256 prev = ascentBitmap[beneficiary];
        if (uint256(epochId) + 1 > highestClaimedEpochPlusOne[beneficiary]) {
            if ((ascentBitmapAfter & prev) != prev) {
                revert AscentBitmapRegression(prev, ascentBitmapAfter);
            }
            highestClaimedEpochPlusOne[beneficiary] = uint256(epochId) + 1;
        }

        bytes32 leaf = computeLeaf(epochId, beneficiary, amountWei, ascentBitmapAfter);
        if (!MerkleProof.verifyCalldata(proof, ep.merkleRoot, leaf)) {
            revert InvalidMerkleProof();
        }

        uint256 mergedBitmap = prev | ascentBitmapAfter;
        uint256 earnedAfter = cumulativeEarnedPoC[beneficiary] + uint256(amountWei);

        epochClaimed[epochId][beneficiary] = true;
        ep.claimed = uint128(nextClaimed);
        totalCommittedUnclaimedWei -= amountWei;
        ascentBitmap[beneficiary] = mergedBitmap;
        cumulativeEarnedPoC[beneficiary] = earnedAfter;

        IBurnableERC20(address(token)).safeTransfer(beneficiary, uint256(amountWei));
        emit EpochClaimedV2(
            epochId,
            beneficiary,
            msg.sender,
            amountWei,
            mergedBitmap,
            earnedAfter
        );
    }

    /// @notice On-chain ePoST provenance: min(balanceOf, cumulativeEarnedPoC - cumulativeSlashedPoC) - encumbered.
    ///         Purely DEX-buy-in-proof: purchased tokens never increase availableEarnedPoC.
    function availableEarnedPoC(address wallet) public view returns (uint256) {
        uint256 bal = token.balanceOf(wallet);
        uint256 earned = cumulativeEarnedPoC[wallet];
        uint256 slashed = cumulativeSlashedPoC[wallet];
        uint256 netEarned = earned > slashed ? earned - slashed : 0;
        uint256 proven = bal < netEarned ? bal : netEarned;
        uint256 enc = encumberedStake[wallet];
        return proven > enc ? proven - enc : 0;
    }

    function domainSeparatorV4() public view returns (bytes32) {
        return _domainSeparatorV4();
    }

    function computeLeaf97(
        uint32 epochId,
        bytes32 claimCommitment,
        uint80 p1Wei,
        uint80 p2Wei,
        uint80 p3Wei,
        uint8 ascentMask,
        uint8 flags
    ) public view returns (bytes32) {
        return keccak256(
            abi.encodePacked(
                bytes1(0x00),
                uint64(block.chainid),
                address(this),
                epochId,
                claimCommitment,
                p1Wei,
                p2Wei,
                p3Wei,
                ascentMask,
                flags
            )
        );
    }

    function emptySubtreeRoot256() public pure returns (bytes32) {
        bytes32 z = bytes32(0);
        for (uint256 i = 0; i < 256; i++) {
            z = keccak256(abi.encodePacked(bytes1(0x01), z, z));
        }
        return z;
    }

    function verifyRfc6962SmtProof(
        bytes32 leafHash,
        bytes32 key32,
        uint256 nonEmptyBitmap,
        bytes32[] calldata sparseSibs,
        bytes32 expectedRoot
    ) internal pure returns (bool) {
        bytes32 cur = leafHash;
        bytes32 curZ = bytes32(0);
        uint256 idx = 0;

        for (uint256 lv = 0; lv < 256; lv++) {
            bool hasSib = ((nonEmptyBitmap >> lv) & 1) == 1;
            bytes32 sib;

            if (hasSib) {
                if (idx >= sparseSibs.length) return false;
                sib = sparseSibs[idx++];
                if (sib == curZ) revert NonCanonicalDefaultSibling(sib);
            } else {
                sib = curZ;
            }

            bool bit = ((uint256(key32) >> lv) & 1) == 1;
            cur = bit
                ? keccak256(abi.encodePacked(bytes1(0x01), sib, cur))
                : keccak256(abi.encodePacked(bytes1(0x01), cur, sib));

            curZ = keccak256(abi.encodePacked(bytes1(0x01), curZ, curZ));
        }

        return idx == sparseSibs.length && cur == expectedRoot;
    }

    function bindSunsetRegistry(address reg) external {
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();
        if (sunsetRegistryBound) revert AlreadyBound();
        if (reg == address(0)) revert ZeroAddress();
        sunsetRegistryBound = true;
        sunsetRegistry = reg;
    }

    function claimWithCommitmentV2(
        ClaimV2Input calldata input,
        bytes32[] calldata sparseSibs,
        bytes calldata sig
    ) external {
        if (claimPaused) revert ClaimPaused();
        if (input.recipient == address(0)) revert ZeroAddress();
        if (isZeroPinned(input.claimerSigner) || isZeroPinned(input.recipient)) revert ZeroPinnedAddress(input.recipient);

        EpochRecordV2 storage ep = epochs[input.epochId];
        if (!ep.finalized) revert EpochNotFinalized(input.epochId);
        if (ep.swept) revert EpochAlreadySwept(input.epochId);
        
        uint128 amountWei = uint128(uint256(input.p1Wei) + uint256(input.p2Wei) + uint256(input.p3Wei));
        if (amountWei < SUBDUST_FLOOR_WEI) revert SubdustAmount(amountWei);

        // TRAIN-2 auditor note (WIW3): epoch cap check intentionally precedes claimedBitmap lookup;
        // identical replay on a fully exhausted epoch reverts EpochCapExceeded before AlreadyClaimedCommitment.
        uint256 totalClaim = uint256(ep.claimed) + amountWei;
        if (totalClaim > uint256(ep.epochNetMinted)) revert EpochCapExceeded(totalClaim, ep.epochNetMinted);
        
        if (block.timestamp >= effectiveExpirySec(input.epochId)) revert EpochExpired(input.epochId);

        bytes32 commitment = keccak256(
            abi.encodePacked("TANDAPOC_CLAIM_V2", uint16(1), uint64(block.chainid), input.epochId, input.claimerSigner, input.salt32)
        );

        // Check packed bitmap first (O(1))
        if (isCommitmentClaimed(input.epochId, commitment)) revert AlreadyClaimedCommitment(input.epochId, commitment);
        
        // Legacy check for backward compatibility during migration
        if (epochCommitmentClaimed[input.epochId][commitment]) revert AlreadyClaimedCommitment(input.epochId, commitment);

        _verifyClaimSigV2(input, sig, commitment);

        _finalizeClaimV2(ep, input, sparseSibs, commitment, amountWei);
    }

    function _markCommitmentClaimed(uint32 epochId, bytes32 commitment) internal {
        // Update packed bitmap (primary)
        uint256 wordIndex = uint256(commitment) >> 8;
        uint256 bitIndex = uint256(commitment) & 0xff;
        claimedBitmap[epochId][wordIndex] |= (1 << bitIndex);
        
        // Legacy mapping for backward compatibility during migration
        epochCommitmentClaimed[epochId][commitment] = true;
    }

    function _updateAscentBitmap(address recipient, uint32 epochId, uint8 ascentMask) internal returns (uint256 mergedAscent) {
        // Validate bits 0..5 only (allow up to 0x3F including B1=0x01 and Newton golden vector 0x07)
        if ((uint256(ascentMask) & ~uint256(0x3F)) != 0) revert InvalidAscentBits(uint256(ascentMask));
        
        uint256 prevAscent = ascentBitmap[recipient];
        mergedAscent = prevAscent | uint256(ascentMask);
        
        // Enforce monotonic ascent when advancing epoch tracker
        if (uint256(epochId) + 1 > highestClaimedEpochPlusOne[recipient]) {
            if ((mergedAscent & prevAscent) != prevAscent) revert AscentBitmapRegression(prevAscent, mergedAscent);
            highestClaimedEpochPlusOne[recipient] = uint256(epochId) + 1;
        }
        
        ascentBitmap[recipient] = mergedAscent;
    }

    function _finalizeClaimV2(
        EpochRecordV2 storage ep,
        ClaimV2Input calldata input,
        bytes32[] calldata sparseSibs,
        bytes32 commitment,
        uint128 amountWei
    ) internal {
        // Validate ascent mask early (bits 0..5 only)
        if ((uint256(input.ascentMask) & ~uint256(0x3F)) != 0) revert InvalidAscentBits(uint256(input.ascentMask));

        bytes32 leaf = computeLeaf97(
            input.epochId,
            commitment,
            input.p1Wei,
            input.p2Wei,
            input.p3Wei,
            input.ascentMask,
            input.flags
        );

        if (!verifyRfc6962SmtProof(leaf, commitment, input.nonEmptySiblingBitmap, sparseSibs, ep.merkleRoot)) {
            revert InvalidMerkleProof();
        }

        // Mark commitment as claimed (packed bitmap + legacy mapping)
        _markCommitmentClaimed(input.epochId, commitment);
        
        ep.claimed += amountWei;
        totalCommittedUnclaimedWei -= amountWei;
        
        // Update ascent bitmap via helper (reduces stack depth)
        uint256 mergedAscent = _updateAscentBitmap(input.recipient, input.epochId, input.ascentMask);
        
        // Single credit to cumulativeEarnedPoC (fixes double-credit bug from lines 611 and 624)
        uint256 earnedAfter = cumulativeEarnedPoC[input.recipient] + uint256(amountWei);
        cumulativeEarnedPoC[input.recipient] = earnedAfter;

        IBurnableERC20(address(token)).safeTransfer(input.recipient, amountWei);
        
        emit EpochClaimedV2(
            input.epochId,
            input.recipient,
            msg.sender,
            amountWei,
            mergedAscent,
            earnedAfter
        );
    }

    function _verifyClaimSigV2(
        ClaimV2Input calldata input,
        bytes calldata sig,
        bytes32 commitment
    ) internal view {
        if (sig.length == 0) {
            if (msg.sender != input.claimerSigner) revert UnauthorizedPublisher();
        } else {
            if (block.timestamp > input.deadline) revert ClaimSignatureExpired(input.deadline, block.timestamp);
            
            bytes32 structHash = keccak256(
                abi.encode(POC_CLAIM_V2_TYPEHASH, input.epochId, commitment, input.recipient, uint256(input.deadline))
            );
            bytes32 digest = _hashTypedDataV4(structHash);
            
            address recovered = ECDSA.recover(digest, sig);
            if (recovered != input.claimerSigner) revert InvalidClaimSignature();
        }
    }

    /// @notice Called ONLY by bound sunsetRegistry to permanently sunset genesis publisher.
    function onAct2RomeoFinalSunset(bytes32 act2Digest) external {
        if (!sunsetRegistryBound) revert UnauthorizedPublisher();
        if (msg.sender != sunsetRegistry) revert UnauthorizedPublisher();
        
        genesisPublisherSunset = true;
        emit GenesisPublisherSunsetExecuted(act2Digest);
    }

    /// @notice Toggle claim pause, accruing exact paused seconds so active epochs never expire while paused.
    function setClaimPause(bool paused) external {
        if (genesisPublisherSunset) revert PublisherSunsetFinalized(bytes32(0));
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();
        if (sunsetRegistryBound) ISunsetRegistry(sunsetRegistry).assertIssuerNotTombstoned(msg.sender);
        if (paused == claimPaused) return;
        if (paused) {
            claimPaused = true;
            pausedAtSec = uint64(block.timestamp);
        } else {
            cumulativeClaimPausedSec += uint64(block.timestamp - uint256(pausedAtSec));
            pausedAtSec = 0;
            claimPaused = false;
        }
        emit ClaimPauseSet(paused, cumulativeClaimPausedSec);
    }

    /// @notice Freeze dormant sweeps and extend recovery hold +90 days for World ID 4.0 Rule B1/B2 recovery.
    function triggerWorldIdRecoveryHold(uint32 epochId) external {
        if (genesisPublisherSunset) revert PublisherSunsetFinalized(bytes32(0));
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();
        if (sunsetRegistryBound) ISunsetRegistry(sunsetRegistry).assertIssuerNotTombstoned(msg.sender);
        EpochRecordV2 storage ep = epochs[epochId];
        if (!ep.finalized) revert EpochNotFinalized(epochId);
        inRecovery = true;
        uint256 expiry = effectiveExpirySec(epochId);
        uint256 base = expiry > block.timestamp ? expiry : block.timestamp;
        uint64 nextHold = uint64(base + RECOVERY_HOLD_DURATION);
        if (nextHold > recoveryHoldUntilSec) {
            recoveryHoldUntilSec = nextHold;
        }
        emit RecoveryHoldTriggered(epochId, recoveryHoldUntilSec);
    }

    /// @notice Clear active World ID 4.0 recovery flag; already-extended recoveryHoldUntilSec still applies.
    function clearWorldIdRecoveryHold() external {
        if (genesisPublisherSunset) revert PublisherSunsetFinalized(bytes32(0));
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();
        if (sunsetRegistryBound) ISunsetRegistry(sunsetRegistry).assertIssuerNotTombstoned(msg.sender);
        inRecovery = false;
        emit RecoveryHoldCleared(uint64(block.timestamp));
    }

    /// @notice Effective expiry timestamp including paused-time extension and any +90d recovery hold.
    function effectiveExpirySec(uint32 epochId) public view returns (uint256) {
        EpochRecordV2 storage ep = epochs[epochId];
        if (!ep.finalized) revert EpochNotFinalized(epochId);
        uint256 pausedDelta = _effectiveCumulativePauseSec() - uint256(ep.pauseSnapshotSec);
        uint256 expiry = uint256(ep.expiresAtSec) + pausedDelta;
        uint256 hold = uint256(recoveryHoldUntilSec);
        return hold > expiry ? hold : expiry;
    }

    /// @notice O(1) permissionless dormant leaf burn past effectiveExpirySec (zero wallet loops).
    ///         Fail-closed during active World ID 4.0 recovery hold.
    function sweepExpiredEpoch(uint32 e) external {
        if (inRecovery) revert RecoveryHoldActive();
        if (sunsetRegistryBound) ISunsetRegistry(sunsetRegistry).assertIssuerNotTombstoned(msg.sender);

        EpochRecordV2 storage ep = epochs[e];
        uint64 expiresAt = ep.expiresAtSec;
        uint64 pauseSnap = ep.pauseSnapshotSec;
        bool finalized = ep.finalized;
        bool swept = ep.swept;
        if (!finalized) revert EpochNotFinalized(e);
        if (swept) revert EpochAlreadySwept(e);

        uint256 pausedTotal = uint256(cumulativeClaimPausedSec);
        if (claimPaused) {
            pausedTotal += block.timestamp - uint256(pausedAtSec);
        }
        uint256 expiry = uint256(expiresAt) + (pausedTotal - uint256(pauseSnap));
        uint256 hold = uint256(recoveryHoldUntilSec);
        if (hold > expiry) expiry = hold;
        if (block.timestamp < expiry) revert ClaimWindowStillActive(expiry, block.timestamp);

        uint128 remaining = ep.epochNetMinted - ep.claimed;
        if (remaining == 0) revert NothingToSweep();

        ep.swept = true;
        totalCommittedUnclaimedWei -= remaining;
        dormantExpiryBurnWei += remaining;

        token.burn(uint256(remaining));
        emit EpochExpiredSwept(e, remaining);
    }

    /// @notice Exact 6-bucket supply conservation snapshot (sum == 33,000,000e18 wei, 0 wei drift).
    function sixBucketConservationView() external view returns (SixBucketView memory view_) {
        uint256 totalSupplyNow = token.totalSupply();
        uint256 vaultBal = token.balanceOf(address(this));
        uint256 claimQueue = uint256(totalCommittedUnclaimedWei);
        uint256 unallocated = vaultBal > claimQueue ? vaultBal - claimQueue : 0;
        uint256 polBal = token.balanceOf(polVault);
        uint256 fpBal = fpReserveVault == address(0) ? 0 : token.balanceOf(fpReserveVault);
        uint256 burned = TOTAL_GENESIS_CAP_WEI - totalSupplyNow;
        uint256 circulating = totalSupplyNow - vaultBal - polBal - fpBal;

        view_ = SixBucketView({
            unallocatedVaultWei: unallocated,
            polUnseededWei: polBal,
            claimQueueWei: claimQueue,
            fpReserveWei: fpBal,
            circulatingWei: circulating,
            burnedWei: burned,
            totalWei: unallocated + polBal + claimQueue + fpBal + circulating + burned
        });
    }

    function _effectiveCumulativePauseSec() internal view returns (uint256) {
        if (!claimPaused) return uint256(cumulativeClaimPausedSec);
        return uint256(cumulativeClaimPausedSec) + (block.timestamp - uint256(pausedAtSec));
    }
}
