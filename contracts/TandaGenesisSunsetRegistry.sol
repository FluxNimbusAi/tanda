// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title TandaGenesisSunsetRegistry
/// @notice Pure zero-import staging registry enforcing Theorem T5 Two-Act
///         Cryptographic Genesis Key Tombstones, Soulbound ERC-5192 Torches
///         #1 (Juliet / Nimbus) and #2 (Romeo / Flux), 91-day inter-act soak,
///         Founder PoH Act II self-renunciation, and (2*N+2)/3 BFT quorum
///         rotation with STATICCALL ERC-1271 support.
/// @dev Staging specification strictly gated behind .40 [HUMAN_GATE].
interface ISunsetTarget {
    function onAct2RomeoFinalSunset(bytes32 act2Digest) external;
}

contract TandaGenesisSunsetRegistry {
    address public constant FOUNDER_POH_OG = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address public constant NIMBUS_ACTIVE = 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1;
    address public constant FLUX_STANDBY = 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3;
    address public constant TOMBSTONE_SINK = 0x000000000000000000000000000000000000dEaD;

    uint256 public constant TORCH_JULIET_ID = 1;
    uint256 public constant TORCH_ROMEO_ID = 2;

    uint256 public constant MIN_ACT1_CLUSTERS = 3;
    uint256 public constant MIN_ACT1_EPOCHS = 13;
    uint256 public constant MIN_ACT2_CLUSTERS = 7;
    uint256 public constant MIN_ACT2_EPOCHS = 26;
    uint256 public constant MIN_INTER_ACT_SOAK_SECONDS = 91 days;

    uint256 private constant HALF_CURVE_ORDER =
        0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0;
    bytes4 private constant ERC1271_MAGIC = 0x1626ba7e;

    uint8 public currentCheckpoint;
    uint8 public activeGenesisSeats;
    bool public founderHumanGateRenounced;
    bytes32 public act1Digest;
    bytes32 public act2Digest;
    uint256 public act1Timestamp;
    bytes32 public paradisoQuorumRoot;
    uint256 public paradisoClusterCount;

    mapping(address => bool) public isTombstoned;
    mapping(uint256 => address) public torchHolder;

    address public sunsetTarget;
    bool public sunsetTargetBound;

    event Locked(uint256 tokenId);
    event GenesisKeyTombstoned(uint8 indexed checkpoint, address indexed issuer, uint256 indexed torchId, bytes32 digest);
    event FounderHumanGateRenounced(address indexed founder, bytes32 act2Digest);
    event ParadisoQuorumRootRotated(bytes32 indexed previousRoot, bytes32 indexed newRoot, uint256 clusterCount);
    event SunsetTargetNotified(address indexed target, bytes32 act2Digest);

    error ErrInvalidCheckpoint();
    error ErrInsufficientClusters();
    error ErrInsufficientEpochs();
    error ErrSoakPeriodIncomplete();
    error ErrDigestMismatch();
    error ErrInvalidRoot();
    error ErrInvalidSignature();
    error ErrGenesisKeyTombstoned();
    error ErrSoulboundTorchLocked();
    error ErrFounderGateAlreadyRenounced();
    error ErrInvalidClusterCount();
    error ErrQuorumNotMet();
    error ErrDuplicateOrUnsortedSigner();
    error ErrSunsetTargetAlreadyBound();
    error ErrInvalidSunsetTargetCheckpoint();
    error ErrZeroAddress();

    constructor() {
        currentCheckpoint = 1;
        activeGenesisSeats = 2;
        torchHolder[TORCH_JULIET_ID] = NIMBUS_ACTIVE;
        torchHolder[TORCH_ROMEO_ID] = FLUX_STANDBY;
        emit Locked(TORCH_JULIET_ID);
        emit Locked(TORCH_ROMEO_ID);
    }

    function owner() external pure returns (address) {
        return address(0);
    }

    function locked(uint256 tokenId) external pure returns (bool) {
        if (tokenId == TORCH_JULIET_ID || tokenId == TORCH_ROMEO_ID) {
            return true;
        }
        return false;
    }

    function transferFrom(address, address, uint256) external pure {
        revert ErrSoulboundTorchLocked();
    }

    function safeTransferFrom(address, address, uint256) external pure {
        revert ErrSoulboundTorchLocked();
    }

    function safeTransferFrom(address, address, uint256, bytes calldata) external pure {
        revert ErrSoulboundTorchLocked();
    }

    function quorumThreshold(uint256 clusterCount) public pure returns (uint256) {
        if (clusterCount == 0) revert ErrInvalidClusterCount();
        return (2 * clusterCount + 2) / 3;
    }

    function assertIssuerNotTombstoned(address issuer) external view {
        if (isTombstoned[issuer]) revert ErrGenesisKeyTombstoned();
    }

    /// @notice One-time bind of sunset target before Act II. Callable by FOUNDER_POH_OG or FLUX_STANDBY only.
    function bindSunsetTarget(address target) external {
        if (msg.sender != FOUNDER_POH_OG && msg.sender != FLUX_STANDBY) revert ErrInvalidSignature();
        if (currentCheckpoint >= 3) revert ErrInvalidSunsetTargetCheckpoint();
        if (sunsetTargetBound) revert ErrSunsetTargetAlreadyBound();
        if (target == address(0)) revert ErrZeroAddress();
        
        sunsetTarget = target;
        sunsetTargetBound = true;
    }

    function executeAct1JulietSunset(
        bytes32 policyHash_,
        uint256 externalClusters,
        uint256 cleanEpochs,
        bytes32 initialQuorumRoot,
        bytes calldata nimbusSig,
        bytes calldata fluxSig
    ) external returns (bytes32 digest) {
        if (currentCheckpoint != 1) revert ErrInvalidCheckpoint();
        if (externalClusters < MIN_ACT1_CLUSTERS) revert ErrInsufficientClusters();
        if (cleanEpochs < MIN_ACT1_EPOCHS) revert ErrInsufficientEpochs();
        if (initialQuorumRoot == bytes32(0)) revert ErrInvalidRoot();

        digest = keccak256(
            abi.encode(
                "ACT1_JULIET",
                NIMBUS_ACTIVE,
                TOMBSTONE_SINK,
                policyHash_,
                externalClusters,
                cleanEpochs,
                initialQuorumRoot,
                block.chainid,
                address(this)
            )
        );
        if (!_isValidSig(NIMBUS_ACTIVE, digest, nimbusSig)) revert ErrInvalidSignature();
        if (!_isValidSig(FLUX_STANDBY, digest, fluxSig)) revert ErrInvalidSignature();

        isTombstoned[NIMBUS_ACTIVE] = true;
        torchHolder[TORCH_JULIET_ID] = TOMBSTONE_SINK;
        act1Digest = digest;
        act1Timestamp = block.timestamp;
        paradisoQuorumRoot = initialQuorumRoot;
        paradisoClusterCount = externalClusters;
        activeGenesisSeats = 1;
        currentCheckpoint = 2;

        emit GenesisKeyTombstoned(2, NIMBUS_ACTIVE, TORCH_JULIET_ID, digest);
    }

    function executeAct2RomeoFinalSunset(
        bytes32 expectedAct1Digest,
        uint256 externalClusters,
        uint256 cleanEpochs,
        bytes calldata fluxSig,
        bytes calldata founderSig
    ) external returns (bytes32 digest) {
        if (currentCheckpoint != 2) revert ErrInvalidCheckpoint();
        if (founderHumanGateRenounced) revert ErrFounderGateAlreadyRenounced();
        if (expectedAct1Digest != act1Digest) revert ErrDigestMismatch();
        if (externalClusters < MIN_ACT2_CLUSTERS) revert ErrInsufficientClusters();
        if (cleanEpochs < MIN_ACT2_EPOCHS) revert ErrInsufficientEpochs();
        if (block.timestamp < act1Timestamp + MIN_INTER_ACT_SOAK_SECONDS) {
            revert ErrSoakPeriodIncomplete();
        }

        digest = keccak256(
            abi.encode(
                "ACT2_ROMEO",
                act1Digest,
                FLUX_STANDBY,
                TOMBSTONE_SINK,
                externalClusters,
                cleanEpochs,
                block.chainid,
                address(this)
            )
        );
        if (!_isValidSig(FLUX_STANDBY, digest, fluxSig)) revert ErrInvalidSignature();
        if (!_isValidSig(FOUNDER_POH_OG, digest, founderSig)) revert ErrInvalidSignature();

        isTombstoned[FLUX_STANDBY] = true;
        torchHolder[TORCH_ROMEO_ID] = TOMBSTONE_SINK;
        founderHumanGateRenounced = true;
        act2Digest = digest;
        paradisoClusterCount = externalClusters;
        activeGenesisSeats = 0;
        currentCheckpoint = 3;

        emit GenesisKeyTombstoned(3, FLUX_STANDBY, TORCH_ROMEO_ID, digest);
        emit FounderHumanGateRenounced(FOUNDER_POH_OG, digest);

        // Notify bound sunset target if one was registered before Act II
        if (sunsetTargetBound) {
            ISunsetTarget(sunsetTarget).onAct2RomeoFinalSunset(digest);
            emit SunsetTargetNotified(sunsetTarget, digest);
        }
    }

    struct QuorumProof {
        address[] signers;
        bytes[] sigs;
        bytes32[][] merkleProofs;
    }

    uint256 public quorumRotationNonce;

    error ErrInvalidQuorumMerkleProof();

    function rotateParadisoQuorumRoot(
        bytes32 newRoot,
        uint256 newClusterCount,
        QuorumProof calldata oldQuorum,
        QuorumProof calldata newQuorum
    ) external {
        if (currentCheckpoint < 2) revert ErrInvalidCheckpoint();
        if (newRoot == bytes32(0)) revert ErrInvalidRoot();
        if (newClusterCount < MIN_ACT1_CLUSTERS) revert ErrInsufficientClusters();

        bytes32 prev = paradisoQuorumRoot;
        uint256 currentNonce = quorumRotationNonce;
        bytes32 digest = keccak256(
            abi.encode(
                "ROTATE_PARADISO_QUORUM",
                prev,
                newRoot,
                newClusterCount,
                currentNonce,
                block.chainid,
                address(this)
            )
        );
        _verifyUniqueQuorum(digest, oldQuorum, prev, quorumThreshold(paradisoClusterCount));
        _verifyUniqueQuorum(digest, newQuorum, newRoot, quorumThreshold(newClusterCount));

        unchecked {
            quorumRotationNonce = currentNonce + 1;
        }
        paradisoQuorumRoot = newRoot;
        paradisoClusterCount = newClusterCount;
        emit ParadisoQuorumRootRotated(prev, newRoot, newClusterCount);
    }

    function _verifyMerkleProof(
        bytes32[] calldata proof,
        bytes32 root,
        bytes32 leaf
    ) internal pure returns (bool) {
        bytes32 computed = leaf;
        for (uint256 i = 0; i < proof.length; ) {
            bytes32 elem = proof[i];
            if (computed <= elem) {
                computed = keccak256(abi.encodePacked(computed, elem));
            } else {
                computed = keccak256(abi.encodePacked(elem, computed));
            }
            unchecked {
                ++i;
            }
        }
        return computed == root;
    }

    function _verifyUniqueQuorum(
        bytes32 digest,
        QuorumProof calldata q,
        bytes32 expectedRoot,
        uint256 required
    ) internal view {
        uint256 n = q.signers.length;
        if (n < required || n != q.sigs.length || n != q.merkleProofs.length) revert ErrQuorumNotMet();
        address prev = address(0);
        for (uint256 i = 0; i < n; ) {
            address s = q.signers[i];
            if (s <= prev) revert ErrDuplicateOrUnsortedSigner();
            if (isTombstoned[s]) revert ErrGenesisKeyTombstoned();
            if (!_verifyMerkleProof(q.merkleProofs[i], expectedRoot, keccak256(abi.encodePacked(s)))) {
                revert ErrInvalidQuorumMerkleProof();
            }
            if (!_isValidSig(s, digest, q.sigs[i])) revert ErrInvalidSignature();
            prev = s;
            unchecked {
                ++i;
            }
        }
    }

    function _isValidSig(address signer, bytes32 digest, bytes calldata sig) internal view returns (bool) {
        if (signer == address(0)) return false;
        if (signer.code.length > 0) {
            (bool ok, bytes memory ret) = signer.staticcall(
                abi.encodeWithSelector(ERC1271_MAGIC, digest, sig)
            );
            return ok && ret.length >= 32 && abi.decode(ret, (bytes4)) == ERC1271_MAGIC;
        }
        if (sig.length != 65) return false;
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v != 27 && v != 28) return false;
        if (uint256(s) == 0 || uint256(s) > HALF_CURVE_ORDER) return false;
        address recovered = ecrecover(digest, v, r, s);
        return recovered == signer;
    }
}
