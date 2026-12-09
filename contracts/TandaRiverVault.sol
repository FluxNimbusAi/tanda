// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title TandaRiverVault — zero-admin Merkle River escrow for $TANDA (River v2.1)
/// @notice Custody vault holding the 98% community allocation (32,340,000 $TANDA) minted at
///         TandaToken genesis. Zero owner, zero pause, zero sweep, zero upgradeability.
///         All payouts are bound by immutable 175 bps unallocated decay per 7-day epoch,
///         hard founder exclusion, monotonic B2..B5 ascent bitmap, and OpenZeppelin Merkle proofs.

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {MerkleProof} from "@openzeppelin/contracts/utils/cryptography/MerkleProof.sol";

contract TandaRiverVault {
    using SafeERC20 for IERC20;

    /// @notice Founder address permanently barred from publisher role or claims.
    address public constant FOUNDER_EXCLUDED = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;

    /// @notice Maximum epoch release ratio (1.75% = 175 bps) over unallocated reserve.
    uint256 public constant MAX_EPOCH_DECAY_BPS = 175;
    uint256 public constant BPS_DENOMINATOR = 10_000;

    /// @notice Minimum wall-clock cadence between sequential epoch anchors.
    uint256 public constant EPOCH_DURATION = 7 days;

    /// @notice Unclaimed epoch expiry window (52 weeks) before permissionless Jubilee return-to-river.
    uint256 public constant CLAIM_EXPIRY = 365 days;

    /// @notice Valid one-time ascent milestone bits: B2 (0x04), B3 (0x08), B4 (0x10), B5 (0x20).
    uint256 public constant VALID_ASCENT_MASK = 0x3C;

    IERC20 public immutable token;
    address public immutable epochPublisher;
    uint256 public immutable genesisTimestamp;

    struct EpochRecord {
        bytes32 merkleRoot;
        uint128 maxClaimable;
        uint128 claimed;
        uint64 anchoredAt;
    }

    uint256 public nextEpochId;
    uint256 public totalCommittedUnclaimed;
    uint64 public lastAnchoredAt;
    mapping(uint256 => EpochRecord) public epochs;
    mapping(uint256 => mapping(address => bool)) public epochClaimed;
    mapping(address => uint256) public ascentBitmap;
    /// @notice Tracks `maxClaimedEpochId + 1` per claimant (0 when no epoch has been claimed yet).
    mapping(address => uint256) public highestClaimedEpoch;

    event EpochAnchored(
        uint256 indexed epochId,
        bytes32 indexed merkleRoot,
        uint128 maxClaimable,
        uint64 anchoredAt
    );

    event EpochClaimed(
        uint256 indexed epochId,
        address indexed claimant,
        uint256 creditUnits,
        uint256 ascentBitmapAfter
    );

    event EpochUnclaimedRecycled(uint256 indexed epochId, uint128 recycledUnits);

    error ZeroAddress();
    error FounderExcluded();
    error InvalidGenesisTimestamp();
    error UnauthorizedPublisher();
    error EpochSequenceMismatch(uint256 expectedEpochId, uint256 providedEpochId);
    error EpochCadenceNotReached(uint256 earliestTimestamp, uint256 currentTimestamp);
    error EmptyMerkleRoot();
    error InvalidEpochBudget(uint256 providedBudget, uint256 maxAllowedBudget);
    error ZeroClaimAmount();
    error EpochNotAnchored(uint256 epochId);
    error AlreadyClaimed(uint256 epochId, address claimant);
    error EpochCapExceeded(uint256 nextClaimed, uint256 maxClaimable);
    error InvalidAscentBits(uint256 providedBitmap);
    error AscentBitmapRegression(uint256 previousBitmap, uint256 providedBitmap);
    error InvalidMerkleProof();
    error ClaimWindowStillActive();
    error NothingToRecycle();

    constructor(address token_, address epochPublisher_, uint256 genesisTimestamp_) {
        if (token_ == address(0) || epochPublisher_ == address(0)) revert ZeroAddress();
        if (token_ == FOUNDER_EXCLUDED || epochPublisher_ == FOUNDER_EXCLUDED) {
            revert FounderExcluded();
        }
        if (genesisTimestamp_ != 0 && genesisTimestamp_ < block.timestamp) {
            revert InvalidGenesisTimestamp();
        }
        token = IERC20(token_);
        epochPublisher = epochPublisher_;
        genesisTimestamp = genesisTimestamp_ == 0 ? block.timestamp : genesisTimestamp_;
    }

    /// @notice Maximum budget anchorable for the next sequential epoch under the 175 bps invariant.
    function maxAnchorableBudget() public view returns (uint256) {
        uint256 bal = token.balanceOf(address(this));
        if (bal <= totalCommittedUnclaimed) return 0;
        return ((bal - totalCommittedUnclaimed) * MAX_EPOCH_DECAY_BPS) / BPS_DENOMINATOR;
    }

    /// @notice Canonical domain-separated double-hashed leaf digest aligned with scripts/river_epoch_ledger.py.
    function computeLeaf(
        uint256 epochId,
        address claimant,
        uint256 creditUnits,
        uint256 ascentBitmapAfter
    ) public view returns (bytes32) {
        return keccak256(
            bytes.concat(
                keccak256(
                    abi.encode(
                        block.chainid,
                        address(this),
                        epochId,
                        claimant,
                        creditUnits,
                        ascentBitmapAfter
                    )
                )
            )
        );
    }

    /// @notice Anchor a weekly Merkle epoch root with strict sequence, cadence, and 175 bps conservation caps.
    function anchorEpoch(uint256 epochId, bytes32 merkleRoot, uint128 epochBudget) external {
        if (msg.sender != epochPublisher) revert UnauthorizedPublisher();

        uint256 expectedEpoch = nextEpochId;
        if (epochId != expectedEpoch) revert EpochSequenceMismatch(expectedEpoch, epochId);

        uint256 scheduleEarliest = genesisTimestamp + epochId * EPOCH_DURATION;
        uint256 cadenceEarliest = epochId == 0 ? scheduleEarliest : uint256(lastAnchoredAt) + EPOCH_DURATION;
        uint256 earliest = scheduleEarliest > cadenceEarliest ? scheduleEarliest : cadenceEarliest;
        if (block.timestamp < earliest) revert EpochCadenceNotReached(earliest, block.timestamp);
        if (merkleRoot == bytes32(0)) revert EmptyMerkleRoot();

        uint256 bal = token.balanceOf(address(this));
        uint256 unallocated = bal > totalCommittedUnclaimed ? bal - totalCommittedUnclaimed : 0;
        uint256 maxAllowed = (unallocated * MAX_EPOCH_DECAY_BPS) / BPS_DENOMINATOR;
        if (epochBudget == 0 || uint256(epochBudget) > maxAllowed) {
            revert InvalidEpochBudget(epochBudget, maxAllowed);
        }

        nextEpochId = expectedEpoch + 1;
        totalCommittedUnclaimed += uint256(epochBudget);
        uint64 anchoredAt = uint64(block.timestamp);
        lastAnchoredAt = anchoredAt;
        epochs[epochId] = EpochRecord({
            merkleRoot: merkleRoot,
            maxClaimable: epochBudget,
            claimed: 0,
            anchoredAt: anchoredAt
        });

        emit EpochAnchored(epochId, merkleRoot, epochBudget, anchoredAt);
    }

    /// @notice Claim verified epoch credit units using an OpenZeppelin Merkle inclusion proof.
    function claimEpoch(
        uint256 epochId,
        uint256 creditUnits,
        uint256 ascentBitmapAfter,
        bytes32[] calldata proof
    ) external {
        if (msg.sender == FOUNDER_EXCLUDED) revert FounderExcluded();
        if (creditUnits == 0 || creditUnits > type(uint128).max) revert ZeroClaimAmount();

        EpochRecord storage ep = epochs[epochId];
        bytes32 root = ep.merkleRoot;
        if (root == bytes32(0)) revert EpochNotAnchored(epochId);
        if (epochClaimed[epochId][msg.sender]) revert AlreadyClaimed(epochId, msg.sender);

        uint256 nextClaimed = uint256(ep.claimed) + creditUnits;
        if (nextClaimed > uint256(ep.maxClaimable)) {
            revert EpochCapExceeded(nextClaimed, ep.maxClaimable);
        }

        if ((ascentBitmapAfter & ~VALID_ASCENT_MASK) != 0) {
            revert InvalidAscentBits(ascentBitmapAfter);
        }
        uint256 prev = ascentBitmap[msg.sender];
        if (epochId + 1 > highestClaimedEpoch[msg.sender]) {
            if ((ascentBitmapAfter & prev) != prev) {
                revert AscentBitmapRegression(prev, ascentBitmapAfter);
            }
            highestClaimedEpoch[msg.sender] = epochId + 1;
        }

        bytes32 leaf = computeLeaf(epochId, msg.sender, creditUnits, ascentBitmapAfter);
        if (!MerkleProof.verifyCalldata(proof, root, leaf)) {
            revert InvalidMerkleProof();
        }

        uint256 mergedBitmap = prev | ascentBitmapAfter;
        epochClaimed[epochId][msg.sender] = true;
        ep.claimed = uint128(nextClaimed);
        totalCommittedUnclaimed -= creditUnits;
        ascentBitmap[msg.sender] = mergedBitmap;

        token.safeTransfer(msg.sender, creditUnits);
        emit EpochClaimed(epochId, msg.sender, creditUnits, mergedBitmap);
    }

    /// @notice Permissionless 365-day Jubilee sweep returning unclaimed expired epoch budget back to the unallocated River.
    function recycleExpiredEpoch(uint256 epochId) external {
        EpochRecord storage ep = epochs[epochId];
        if (ep.merkleRoot == bytes32(0)) revert EpochNotAnchored(epochId);
        if (block.timestamp < uint256(ep.anchoredAt) + CLAIM_EXPIRY) revert ClaimWindowStillActive();
        uint128 remaining = ep.maxClaimable - ep.claimed;
        if (remaining == 0) revert NothingToRecycle();
        ep.maxClaimable = ep.claimed;
        totalCommittedUnclaimed -= uint256(remaining);
        emit EpochUnclaimedRecycled(epochId, remaining);
    }
}
