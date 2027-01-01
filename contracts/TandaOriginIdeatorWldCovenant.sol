// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface IWorldIDVerifier {
    function verifyProof(
        uint256 root,
        uint256 groupId,
        uint256 signalHash,
        uint256 nullifierHash,
        uint256 externalNullifierHash,
        uint256[8] calldata proof
    ) external view;
}

interface IWorldIDVerifierV4 {
    function verify(
        uint256 nullifier,
        uint256 action,
        uint64 rpId,
        uint256 nonce,
        uint256 signalHash,
        uint64 expiresAtMin,
        uint64 issuerSchemaId,
        uint256 credentialGenesisIssuedAtMin,
        uint256[5] calldata zeroKnowledgeProof
    ) external view;

    function verifySession(
        uint64 rpId,
        uint256 nonce,
        uint256 signalHash,
        uint64 expiresAtMin,
        uint64 issuerSchemaId,
        uint256 credentialGenesisIssuedAtMin,
        uint256 sessionId,
        uint256[2] calldata sessionNullifier,
        uint256[5] calldata zeroKnowledgeProof
    ) external view;
}

/// @title TandaOriginIdeatorWldCovenant
/// @notice Pure zero-import immutable Chain-480 Rail B WLD pull-splitter and
///         immortal Soulbound ERC-5192 TANDA-TORCH #0 Origin Seal.
///         Preserves 9500 bps (95.0%) to active Attester/Paradiso nodes and
///         500 bps (5.0%) to accruedOgIdeatorWld forever, with zero owner,
///         zero proxy, zero quorum override, 7-day timelocked rotation, and
///         World ID PoH ZK recovery.
/// @dev Staging specification strictly gated behind .40 [HUMAN_GATE].
///      WLD recovery binds signalHash = uint256(keccak256(abi.encodePacked(newBeneficiary,
///      worldIdRecoveryNonce))) to a monotonic nonce; stale-nonce or replayed recovery
///      signals revert (CSO pre-deploy replay guard, card t_9d122204).
contract TandaOriginIdeatorWldCovenant {
    address public constant FOUNDER_POH_OG = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address public constant NIMBUS_ACTIVE = 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1;
    address public constant FLUX_STANDBY = 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3;
    address public constant MASTER_WALLET = 0x881D8EF5174CC57393120a9B798462F96d107975;
    address public constant WORLD_CHAIN_WLD = 0x2cFc85d8E48F8EAB294be644d9E25C3030863003;
    address public constant WORLD_CHAIN_USDC = 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1;
    address public constant EPOCH1_HOT_ATTESTER = 0x9a59fD7274084429fA11EA5575C509a7682062B3;
    address public constant VALORCORP_ZERO_PIN = 0xFBF30eB4998048d17321Fb916366469bc6308aCC;
    address public constant TOMBSTONE_SINK = 0x000000000000000000000000000000000000dEaD;
    uint256 public constant MIN_DYNAMIC_GROSS_WEI = 20;

    uint256 public constant ORIGIN_IDEATOR_TORCH_ID = 0;
    uint256 public constant IDEATOR_OG_WLD_BPS = 500;
    uint256 public constant NODE_QUORUM_WLD_BPS = 9500;
    uint256 public constant BPS_DENOMINATOR = 10000;
    uint256 public constant TIMELOCK_DELAY_SECONDS = 7 days;

    uint64 public constant WORLD_RP_ID_U64 = 0x4fbd445435612f67;
    uint64 public constant ORB_ISSUER_SCHEMA_ID = 1;

    address public constant WORLD_CHAIN_WORLD_ID_V4_VERIFIER = 0x00000000009E00F9FE82CfeeBB4556686da094d7;
    uint256 public constant BN254_SCALAR_FIELD = 21888242871839275222246405745257275088548364400416034343698204186575808495617;

    uint8 public constant TIER_SUB_LEASE = 1;
    uint8 public constant TIER_TRIAD = 2;
    uint8 public constant TIER_PACK_1K = 3;
    uint8 public constant TIER_PACK_10K = 4;

    uint256 public constant PRICE_SUB_LEASE_WEI = 2e15;
    uint256 public constant PRICE_TRIAD_WEI = 10e15;
    uint256 public constant PRICE_PACK_1K_WEI = 18e17;
    uint256 public constant PRICE_PACK_10K_WEI = 16e18;

    address public immutable wldToken;
    address public immutable worldId;
    uint256 public immutable originPohNullifierHash;
    uint256 public immutable externalNullifierHash;

    address public ogWldBeneficiary;
    address public pendingOgBeneficiary;
    uint256 public pendingActivationTime;
    uint256 public accruedOgIdeatorWld;
    uint256 public nextSplitNonce;
    uint256 public worldIdRecoveryNonce;

    address public worldIdV4Verifier;
    uint256 public originV4SessionId;
    uint256 public originV4Nullifier;
    mapping(uint256 => bool) public usedV4Nullifiers;
    address public ogBackupGuardian;

    mapping(address => bool) public isHistoricalOrCurrentOgWallet;
    mapping(bytes32 => bool) public usedRecoverySignals;
    mapping(bytes32 => bool) public consumedX402TaskNonces;
    mapping(address => uint256) public accruedNodeWld;
    mapping(uint32 => mapping(address => uint256)) public epochOgWldZapped;

    event Locked(uint256 tokenId);
    event RailBWldFeeSplit(
        uint256 indexed splitNonce,
        address indexed payer,
        address indexed nodeRecipient,
        uint8 tier,
        uint256 grossWei,
        uint256 nodeWei,
        uint256 ogWei,
        bytes32 x402TaskNonce
    );
    event OgIdeatorWldSwept(address indexed beneficiary, uint256 amountWei);
    event OgBeneficiaryProposed(address indexed current, address indexed proposed, uint256 activatesAt);
    event OgBeneficiaryRotated(address indexed previous, address indexed nextBeneficiary, bool viaZkPoH);
    event NodeWldSwept(address indexed nodeRecipient, uint256 amountWei);
    event OgBeneficiaryProposalCancelled(address indexed current, address indexed cancelledPending);
    event EpochOgZapSettled(uint32 indexed epochId, address indexed nodeOperator, uint256 commercialUsdcMicros, uint256 ogWldWei, bytes32 receiptsRoot);

    event WorldIdV4Configured(address indexed verifierV4, uint256 indexed sessionId, uint256 indexed uniquenessNullifier);
    event OgBackupGuardianUpdated(address indexed currentOg, address indexed guardian);
    event OgBeneficiaryProposedByGuardian(address indexed guardian, address indexed currentOg, address indexed proposed, uint256 activatesAt);

    error ErrUnknownTier();
    error ErrInvalidGrossAmount();
    error ErrZeroAddress();
    error ErrZeroNonce();
    error ErrTaskNonceReplayed();
    error ErrForbiddenPrincipalBeneficiary();
    error ErrSoulboundTorchLocked();
    error ErrNotOgBeneficiary();
    error ErrNotPendingBeneficiary();
    error ErrTimelockPending();
    error ErrNothingToSweep();
    error ErrWorldIdUnset();
    error ErrRecoveryNonceStale();
    error ErrRecoverySignalReplay();
    error ErrTokenTransferFailed();
    error ErrForbiddenNonWldToken();
    error ErrInvalidWorldIdConfig();
    error ErrForbiddenNodeRecipient();
    error ErrNoPendingProposal();

    error ErrV4Unconfigured();
    error ErrV4VerifierLocked();
    error ErrV4NullifierUsed();
    error ErrV4ProofExpired();
    error ErrNotBackupGuardian();

    constructor(address wldToken_, address worldId_, uint256 originPohNullifierHash_, uint256 externalNullifierHash_) {
        address resolvedWld = wldToken_ == address(0) ? WORLD_CHAIN_WLD : wldToken_;
        if (resolvedWld == WORLD_CHAIN_USDC) revert ErrForbiddenNonWldToken();
        if (block.chainid == 480 && resolvedWld != WORLD_CHAIN_WLD) revert ErrForbiddenNonWldToken();
        if (worldId_ == address(0)) revert ErrWorldIdUnset();
        if (originPohNullifierHash_ == 0 || externalNullifierHash_ == 0) revert ErrInvalidWorldIdConfig();
        if (block.chainid == 480 && worldId_.code.length == 0) revert ErrInvalidWorldIdConfig();
        wldToken = resolvedWld;
        worldId = worldId_;
        originPohNullifierHash = originPohNullifierHash_;
        externalNullifierHash = externalNullifierHash_;
        ogWldBeneficiary = FOUNDER_POH_OG;
        isHistoricalOrCurrentOgWallet[FOUNDER_POH_OG] = true;
        emit Locked(ORIGIN_IDEATOR_TORCH_ID);
    }

    function isAcceptedToken(address token) external view returns (bool) {
        return token == wldToken && token != WORLD_CHAIN_USDC;
    }

    function owner() external pure returns (address) {
        return address(0);
    }

    function locked(uint256 tokenId) external pure returns (bool) {
        return tokenId == ORIGIN_IDEATOR_TORCH_ID;
    }

    function torchOwner(uint256 tokenId) external view returns (address) {
        if (tokenId != ORIGIN_IDEATOR_TORCH_ID) revert ErrUnknownTier();
        return ogWldBeneficiary;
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

    function tierPriceWei(uint8 tier) public pure returns (uint256) {
        if (tier == TIER_SUB_LEASE) return PRICE_SUB_LEASE_WEI;
        if (tier == TIER_TRIAD) return PRICE_TRIAD_WEI;
        if (tier == TIER_PACK_1K) return PRICE_PACK_1K_WEI;
        if (tier == TIER_PACK_10K) return PRICE_PACK_10K_WEI;
        revert ErrUnknownTier();
    }

    function tandaAllocationOf(address) external pure returns (uint256) {
        return 0;
    }

    function isForbiddenAttestationSigner(address wallet) external view returns (bool) {
        return isHistoricalOrCurrentOgWallet[wallet];
    }

    function isForbiddenOgCandidate(address candidate) public view returns (bool) {
        return candidate == NIMBUS_ACTIVE || candidate == FLUX_STANDBY || candidate == MASTER_WALLET ||
               candidate == EPOCH1_HOT_ATTESTER || candidate == VALORCORP_ZERO_PIN || candidate == TOMBSTONE_SINK ||
               candidate == address(this);
    }

    function isForbiddenNodeRecipient(address nodeRecipient) public view returns (bool) {
        return nodeRecipient == address(this) || isHistoricalOrCurrentOgWallet[nodeRecipient] ||
               nodeRecipient == MASTER_WALLET || nodeRecipient == VALORCORP_ZERO_PIN ||
               nodeRecipient == TOMBSTONE_SINK;
    }

    /// @notice Semaphore/World ID ByteHasher.hashToField (>> 8) keeps signal strictly < SNARK_SCALAR_FIELD.
    function computeModeTaskNonce(uint8 mode, bytes32 rawTaskNonce) public view returns (bytes32) {
        if (mode < 1 || mode > 3) revert ErrUnknownTier();
        if (rawTaskNonce == bytes32(0)) revert ErrZeroNonce();
        return keccak256(abi.encode(mode, block.chainid, address(this), rawTaskNonce));
    }

    function computeRecoverySignalHash(address newBeneficiary, uint256 recoveryNonce) public view returns (uint256) {
        return uint256(keccak256(abi.encodePacked(uint256(block.chainid), address(this), newBeneficiary, recoveryNonce))) >> 8;
    }

    function settleRailBWldPull(
        uint8 tier,
        uint256 expectedGrossWei,
        address nodeRecipient,
        bytes32 x402TaskNonce
    ) external returns (uint256 splitNonce) {
        uint256 grossWei = tierPriceWei(tier);
        if (grossWei != expectedGrossWei) revert ErrInvalidGrossAmount();
        if (nodeRecipient == address(0)) revert ErrZeroAddress();
        if (isForbiddenNodeRecipient(nodeRecipient)) revert ErrForbiddenNodeRecipient();
        if (x402TaskNonce == bytes32(0)) revert ErrZeroNonce();
        if (consumedX402TaskNonces[x402TaskNonce]) revert ErrTaskNonceReplayed();
        consumedX402TaskNonces[x402TaskNonce] = true;

        uint256 ogWei = (grossWei * IDEATOR_OG_WLD_BPS) / BPS_DENOMINATOR;
        uint256 nodeWei = grossWei - ogWei;

        unchecked {
            splitNonce = ++nextSplitNonce;
        }
        accruedOgIdeatorWld += ogWei;
        accruedNodeWld[nodeRecipient] += nodeWei;

        _safeTransferFrom(wldToken, msg.sender, address(this), grossWei);

        emit RailBWldFeeSplit(splitNonce, msg.sender, nodeRecipient, tier, grossWei, nodeWei, ogWei, x402TaskNonce);
    }

    function settleDynamicRailBWldPull(
        uint8 tier,
        uint256 grossWei,
        address nodeRecipient,
        bytes32 x402TaskNonce
    ) external returns (uint256 splitNonce) {
        tierPriceWei(tier);
        if (grossWei < MIN_DYNAMIC_GROSS_WEI) revert ErrInvalidGrossAmount();
        if (nodeRecipient == address(0)) revert ErrZeroAddress();
        if (isForbiddenNodeRecipient(nodeRecipient)) revert ErrForbiddenNodeRecipient();
        if (x402TaskNonce == bytes32(0)) revert ErrZeroNonce();
        if (consumedX402TaskNonces[x402TaskNonce]) revert ErrTaskNonceReplayed();
        consumedX402TaskNonces[x402TaskNonce] = true;

        uint256 ogWei = (grossWei * IDEATOR_OG_WLD_BPS + BPS_DENOMINATOR - 1) / BPS_DENOMINATOR;
        uint256 nodeWei = grossWei - ogWei;

        unchecked {
            splitNonce = ++nextSplitNonce;
        }
        accruedOgIdeatorWld += ogWei;
        accruedNodeWld[nodeRecipient] += nodeWei;

        _safeTransferFrom(wldToken, msg.sender, address(this), grossWei);

        emit RailBWldFeeSplit(splitNonce, msg.sender, nodeRecipient, tier, grossWei, nodeWei, ogWei, x402TaskNonce);
    }

    function sweepOgIdeatorWld() external returns (uint256 amountWei) {
        amountWei = accruedOgIdeatorWld;
        if (amountWei == 0) revert ErrNothingToSweep();
        accruedOgIdeatorWld = 0;
        address recipient = ogWldBeneficiary;
        _safeTransfer(wldToken, recipient, amountWei);
        emit OgIdeatorWldSwept(recipient, amountWei);
    }

    function sweepNodeWld(address nodeRecipient) external returns (uint256 amountWei) {
        amountWei = accruedNodeWld[nodeRecipient];
        if (amountWei == 0) revert ErrNothingToSweep();
        accruedNodeWld[nodeRecipient] = 0;
        _safeTransfer(wldToken, nodeRecipient, amountWei);
        emit NodeWldSwept(nodeRecipient, amountWei);
    }

    function settleEpochOgWldZap(
        uint32 epochId,
        uint256 commercialUsdcMicros,
        uint256 ogWldWei,
        bytes32 receiptsRoot
    ) external {
        if (ogWldWei == 0) revert ErrInvalidGrossAmount();
        if (receiptsRoot == bytes32(0)) revert ErrZeroNonce();
        
        accruedOgIdeatorWld += ogWldWei;
        epochOgWldZapped[epochId][msg.sender] += ogWldWei;
        
        _safeTransferFrom(wldToken, msg.sender, address(this), ogWldWei);
        
        emit EpochOgZapSettled(epochId, msg.sender, commercialUsdcMicros, ogWldWei, receiptsRoot);
    }

    function cancelOgBeneficiaryProposal() external {
        if (msg.sender != ogWldBeneficiary) revert ErrNotOgBeneficiary();
        if (pendingOgBeneficiary == address(0)) revert ErrNoPendingProposal();
        
        address cancelled = pendingOgBeneficiary;
        pendingOgBeneficiary = address(0);
        pendingActivationTime = 0;
        
        emit OgBeneficiaryProposalCancelled(ogWldBeneficiary, cancelled);
    }

    function proposeOgBeneficiary(address nextBeneficiary) external {
        if (msg.sender != ogWldBeneficiary) revert ErrNotOgBeneficiary();
        if (nextBeneficiary == address(0)) revert ErrZeroAddress();
        if (isForbiddenOgCandidate(nextBeneficiary)) revert ErrForbiddenPrincipalBeneficiary();
        pendingOgBeneficiary = nextBeneficiary;
        pendingActivationTime = block.timestamp + TIMELOCK_DELAY_SECONDS;
        emit OgBeneficiaryProposed(ogWldBeneficiary, nextBeneficiary, pendingActivationTime);
    }

    function acceptOgBeneficiary() external {
        if (msg.sender != pendingOgBeneficiary) revert ErrNotPendingBeneficiary();
        if (block.timestamp < pendingActivationTime) revert ErrTimelockPending();
        address prev = ogWldBeneficiary;
        address next = pendingOgBeneficiary;
        ogWldBeneficiary = next;
        pendingOgBeneficiary = address(0);
        pendingActivationTime = 0;
        isHistoricalOrCurrentOgWallet[next] = true;
        emit OgBeneficiaryRotated(prev, next, false);
    }

    /// @notice World ID PoH recovery of the OG beneficiary slot, replay-guarded and BN254-field-bounded.
    function recoverOgBeneficiaryWithWorldId(
        address newBeneficiary,
        uint256 expectedRecoveryNonce,
        uint256 root,
        uint256[8] calldata proof
    ) external {
        if (worldId == address(0)) revert ErrWorldIdUnset();
        if (newBeneficiary == address(0)) revert ErrZeroAddress();
        if (isForbiddenOgCandidate(newBeneficiary)) revert ErrForbiddenPrincipalBeneficiary();
        if (expectedRecoveryNonce != worldIdRecoveryNonce) revert ErrRecoveryNonceStale();

        uint256 signalHash = computeRecoverySignalHash(newBeneficiary, expectedRecoveryNonce);
        bytes32 recoverySignal = keccak256(abi.encodePacked(uint256(block.chainid), address(this), newBeneficiary, expectedRecoveryNonce));
        if (usedRecoverySignals[recoverySignal]) revert ErrRecoverySignalReplay();

        IWorldIDVerifier(worldId).verifyProof(
            root,
            1,
            uint256(recoverySignal) >> 8,
            originPohNullifierHash,
            externalNullifierHash,
            proof
        );

        usedRecoverySignals[recoverySignal] = true;
        unchecked {
            worldIdRecoveryNonce = expectedRecoveryNonce + 1;
        }

        address prev = ogWldBeneficiary;
        ogWldBeneficiary = newBeneficiary;
        pendingOgBeneficiary = address(0);
        pendingActivationTime = 0;
        isHistoricalOrCurrentOgWallet[newBeneficiary] = true;
        emit OgBeneficiaryRotated(prev, newBeneficiary, true);
    }

    /// @notice Configure the World ID v4 verifier and session for V4 recovery.
    function configureWorldIdV4Recovery(address verifierV4, uint256 sessionId, uint256 uniquenessNullifier) external {
        if (msg.sender != ogWldBeneficiary) revert ErrNotOgBeneficiary();
        
        address resolvedVerifier = verifierV4 == address(0) ? WORLD_CHAIN_WORLD_ID_V4_VERIFIER : verifierV4;
        
        if (block.chainid == 480 && !(resolvedVerifier == WORLD_CHAIN_WORLD_ID_V4_VERIFIER && resolvedVerifier.code.length > 0)) {
            revert ErrInvalidWorldIdConfig();
        }
        
        if (worldIdV4Verifier != address(0) && resolvedVerifier != worldIdV4Verifier) {
            revert ErrV4VerifierLocked();
        }
        
        if (!((sessionId != 0 || uniquenessNullifier != 0) && sessionId < BN254_SCALAR_FIELD && uniquenessNullifier < BN254_SCALAR_FIELD)) {
            revert ErrInvalidWorldIdConfig();
        }
        
        if (uniquenessNullifier != 0 && usedV4Nullifiers[uniquenessNullifier]) {
            revert ErrV4NullifierUsed();
        }
        
        worldIdV4Verifier = resolvedVerifier;
        originV4SessionId = sessionId;
        originV4Nullifier = uniquenessNullifier;
        emit WorldIdV4Configured(resolvedVerifier, sessionId, uniquenessNullifier);
    }

    /// @notice World ID v4 session-based recovery of the OG beneficiary slot (ZERO calldata preimage!).
    function recoverOgBeneficiaryWithWorldIdV4Session(
        address newBeneficiary,
        uint256 expectedRecoveryNonce,
        uint256 rpNonce,
        uint64 expiresAtMin,
        uint256 credentialGenesisIssuedAtMin,
        uint256[2] calldata sessionNullifier,
        uint256[5] calldata zeroKnowledgeProof
    ) external {
        if (worldIdV4Verifier == address(0) || originV4SessionId == 0) revert ErrV4Unconfigured();
        if (newBeneficiary == address(0)) revert ErrZeroAddress();
        if (isForbiddenOgCandidate(newBeneficiary)) revert ErrForbiddenPrincipalBeneficiary();
        if (expectedRecoveryNonce != worldIdRecoveryNonce) revert ErrRecoveryNonceStale();
        
        if (!(sessionNullifier[0] != 0 && sessionNullifier[0] < BN254_SCALAR_FIELD && sessionNullifier[1] < BN254_SCALAR_FIELD)) {
            revert ErrInvalidWorldIdConfig();
        }
        
        if (usedV4Nullifiers[sessionNullifier[0]]) revert ErrV4NullifierUsed();
        if (uint256(expiresAtMin) < block.timestamp) revert ErrV4ProofExpired();
        
        uint256 signalHash = computeRecoverySignalHash(newBeneficiary, expectedRecoveryNonce);
        
        IWorldIDVerifierV4(worldIdV4Verifier).verifySession(
            WORLD_RP_ID_U64,
            rpNonce,
            signalHash,
            expiresAtMin,
            ORB_ISSUER_SCHEMA_ID,
            credentialGenesisIssuedAtMin,
            originV4SessionId,
            sessionNullifier,
            zeroKnowledgeProof
        );
        
        usedV4Nullifiers[sessionNullifier[0]] = true;
        unchecked {
            worldIdRecoveryNonce = expectedRecoveryNonce + 1;
        }
        
        address prev = ogWldBeneficiary;
        ogWldBeneficiary = newBeneficiary;
        pendingOgBeneficiary = address(0);
        pendingActivationTime = 0;
        isHistoricalOrCurrentOgWallet[newBeneficiary] = true;
        emit OgBeneficiaryRotated(prev, newBeneficiary, true);
    }

    /// @notice World ID v4 recovery of the OG beneficiary slot with nullifier replay guard.
    function recoverOgBeneficiaryWithWorldIdV4(
        address newBeneficiary,
        uint256 expectedRecoveryNonce,
        uint256 rpNonce,
        uint64 expiresAtMin,
        uint256 credentialGenesisIssuedAtMin,
        uint256[5] calldata zeroKnowledgeProof
    ) external {
        if (worldIdV4Verifier == address(0) || originV4Nullifier == 0) revert ErrV4Unconfigured();
        if (newBeneficiary == address(0)) revert ErrZeroAddress();
        if (isForbiddenOgCandidate(newBeneficiary)) revert ErrForbiddenPrincipalBeneficiary();
        if (expectedRecoveryNonce != worldIdRecoveryNonce) revert ErrRecoveryNonceStale();
        if (usedV4Nullifiers[originV4Nullifier]) revert ErrV4NullifierUsed();
        if (uint256(expiresAtMin) < block.timestamp) revert ErrV4ProofExpired();

        uint256 signalHash = computeRecoverySignalHash(newBeneficiary, expectedRecoveryNonce);

        IWorldIDVerifierV4(worldIdV4Verifier).verify(
            originV4Nullifier,
            externalNullifierHash,
            WORLD_RP_ID_U64,
            rpNonce,
            signalHash,
            expiresAtMin,
            ORB_ISSUER_SCHEMA_ID,
            credentialGenesisIssuedAtMin,
            zeroKnowledgeProof
        );

        usedV4Nullifiers[originV4Nullifier] = true;
        originV4Nullifier = 0;
        unchecked {
            worldIdRecoveryNonce = expectedRecoveryNonce + 1;
        }

        address prev = ogWldBeneficiary;
        ogWldBeneficiary = newBeneficiary;
        pendingOgBeneficiary = address(0);
        pendingActivationTime = 0;
        isHistoricalOrCurrentOgWallet[newBeneficiary] = true;
        emit OgBeneficiaryRotated(prev, newBeneficiary, true);
    }

    /// @notice Set or clear the OG backup guardian. Restricted to current ogWldBeneficiary.
    function setOgBackupGuardian(address guardian) external {
        if (msg.sender != ogWldBeneficiary) revert ErrNotOgBeneficiary();
        if (guardian == address(0)) {
            // Clearing the guardian is allowed unconditionally.
        } else {
            if (guardian == ogWldBeneficiary || isForbiddenOgCandidate(guardian)) revert ErrForbiddenPrincipalBeneficiary();
            isHistoricalOrCurrentOgWallet[guardian] = true;
        }
        ogBackupGuardian = guardian;
        emit OgBackupGuardianUpdated(ogWldBeneficiary, guardian);
    }

    /// @notice Guardian proposes a next OG beneficiary via the 7-day timelock.
    function proposeOgBeneficiaryByGuardian(address nextBeneficiary) external {
        if (msg.sender != ogBackupGuardian || ogBackupGuardian == address(0)) revert ErrNotBackupGuardian();
        if (nextBeneficiary == address(0)) revert ErrZeroAddress();
        if (isForbiddenOgCandidate(nextBeneficiary)) revert ErrForbiddenPrincipalBeneficiary();
        pendingOgBeneficiary = nextBeneficiary;
        pendingActivationTime = block.timestamp + TIMELOCK_DELAY_SECONDS;
        emit OgBeneficiaryProposedByGuardian(ogBackupGuardian, ogWldBeneficiary, nextBeneficiary, pendingActivationTime);
    }

    function _safeTransfer(address token, address to, uint256 value) private {
        (bool ok, bytes memory ret) = token.call(abi.encodeWithSelector(0xa9059cbb, to, value));
        if (!ok || (ret.length != 0 && !abi.decode(ret, (bool)))) {
            revert ErrTokenTransferFailed();
        }
    }

    function _safeTransferFrom(address token, address from, address to, uint256 value) private {
        (bool ok, bytes memory ret) = token.call(abi.encodeWithSelector(0x23b872dd, from, to, value));
        if (!ok || (ret.length != 0 && !abi.decode(ret, (bool)))) {
            revert ErrTokenTransferFailed();
        }
    }
}
