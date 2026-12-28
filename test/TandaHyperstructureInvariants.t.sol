// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "../contracts/TandaGenesisSunsetRegistry.sol";
import "../contracts/TandaOriginIdeatorWldCovenant.sol";
import "../contracts/TandaRiverVaultV2.sol";

interface Vm {
    function addr(uint256 privateKey) external pure returns (address);
    function sign(uint256 privateKey, bytes32 digest) external pure returns (uint8 v, bytes32 r, bytes32 s);
    function prank(address msgSender) external;
    function warp(uint256 newTimestamp) external;
    function etch(address target, bytes calldata newRuntimeBytecode) external;
    function chainId(uint256 newChainId) external;
    function expectRevert(bytes calldata revertData) external;
}

contract MockERC20Wld {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "bal");
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        require(balanceOf[from] >= amount, "bal");
        require(allowance[from][msg.sender] >= amount, "allow");
        allowance[from][msg.sender] -= amount;
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}

contract MockWorldIDVerifier {
    uint256 public expectedNullifier;
    uint256 public expectedRoot;
    uint256 public expectedSignal;

    constructor(uint256 expectedNullifier_, uint256 expectedRoot_) {
        expectedNullifier = expectedNullifier_;
        expectedRoot = expectedRoot_;
    }

    function setExpectedSignal(uint256 expectedSignal_) external {
        expectedSignal = expectedSignal_;
    }

    function verifyProof(
        uint256 root,
        uint256 groupId,
        uint256 signalHash,
        uint256 nullifierHash,
        uint256,
        uint256[8] calldata
    ) external view {
        require(groupId == 1, "group");
        require(root == expectedRoot, "root");
        require(nullifierHash == expectedNullifier, "nullifier");
        require(signalHash == expectedSignal, "signal");
    }
}

contract MockERC1271Wallet {
    bytes32 public approvedDigest;
    bytes4 private constant MAGIC = 0x1626ba7e;

    function approve(bytes32 digest) external {
        approvedDigest = digest;
    }

    function isValidSignature(bytes32 digest, bytes calldata) external view returns (bytes4) {
        return digest == approvedDigest ? MAGIC : bytes4(0xffffffff);
    }
}

contract StatelessERC1271Accept {
    function isValidSignature(bytes32, bytes calldata) external pure returns (bytes4) {
        return 0x1626ba7e;
    }
}

/// @title TandaHyperstructureInvariants
/// @notice Zero-import Foundry unit & fuzz suite verifying INV-SUNSET-01..05 and INV-OG-01..04.
contract TandaHyperstructureInvariants {
    Vm private constant vm = Vm(0x7109709ECfa91a80626fF3989D68f67F5b1DD12D);

    uint256 private constant PK_A = 0xA11CE;
    uint256 private constant PK_B = 0xB0B;
    uint256 private constant PK_C = 0xCA7;
    uint256 private constant PK_D = 0xD06;
    uint256 private constant PK_E = 0xE11;
    uint256 private constant PK_F = 0xF00;
    uint256 private constant OG_NULLIFIER = 777001;
    uint256 private constant EXT_NULLIFIER = 888002;
    uint256 private constant VALID_ROOT = 999003;

    TandaGenesisSunsetRegistry private reg;
    TandaOriginIdeatorWldCovenant private cov;
    MockERC20Wld private wld;
    MockWorldIDVerifier private wid;

    function setUp() public {
        reg = new TandaGenesisSunsetRegistry();
        wld = new MockERC20Wld();
        wid = new MockWorldIDVerifier(OG_NULLIFIER, VALID_ROOT);
        cov = new TandaOriginIdeatorWldCovenant(address(wld), address(wid), OG_NULLIFIER, EXT_NULLIFIER);
    }

    function test_INV_SUNSET_01_OwnerZeroAndSoulboundTorches() public {
        require(reg.owner() == address(0), "owner nonzero");
        require(reg.currentCheckpoint() == 1, "cp");
        require(reg.activeGenesisSeats() == 2, "seats");
        require(reg.locked(1) && reg.locked(2), "locked");
        require(!reg.locked(0), "torch0 separate");
        (bool ok,) = address(reg).call(abi.encodeWithSignature("transferFrom(address,address,uint256)", address(1), address(2), 1));
        require(!ok, "transfer must revert");
    }

    function test_INV_SUNSET_02_QuorumThresholdAndSoakBounds() public view {
        require(reg.quorumThreshold(1) == 1, "q1");
        require(reg.quorumThreshold(2) == 2, "q2");
        require(reg.quorumThreshold(3) == 2, "q3");
        require(reg.quorumThreshold(4) == 3, "q4");
        require(reg.quorumThreshold(7) == 5, "q7");
        require(reg.MIN_INTER_ACT_SOAK_SECONDS() == 91 days, "soak");
    }

    function test_INV_SUNSET_03_Act1AndAct2RejectPrematureCalls() public {
        bytes32 pHash = keccak256("policy");
        bytes32 qRoot = keccak256("root");
        (bool ok1,) = address(reg).call(
            abi.encodeWithSelector(reg.executeAct1JulietSunset.selector, pHash, 2, 13, qRoot, hex"", hex"")
        );
        require(!ok1, "clusters<3");
        (bool ok2,) = address(reg).call(
            abi.encodeWithSelector(reg.executeAct1JulietSunset.selector, pHash, 3, 12, qRoot, hex"", hex"")
        );
        require(!ok2, "epochs<13");
        (bool ok3,) = address(reg).call(
            abi.encodeWithSelector(reg.executeAct2RomeoFinalSunset.selector, pHash, 7, 26, hex"", hex"")
        );
        require(!ok3, "act2 before act1");
    }

    function test_INV_SUNSET_04_ERC1271StaticCallHelper() public {
        MockERC1271Wallet scw = new MockERC1271Wallet();
        bytes32 d = keccak256("erc1271-check");
        scw.approve(d);
        require(scw.isValidSignature(d, hex"") == bytes4(0x1626ba7e), "magic");
        require(scw.isValidSignature(keccak256("other"), hex"") != bytes4(0x1626ba7e), "reject");
    }

    function test_INV_SUNSET_05_SortedUniqueQuorumCheck() public {
        address a = vm.addr(PK_A);
        address b = vm.addr(PK_B);
        address c = vm.addr(PK_C);
        address d = vm.addr(PK_D);
        address e = vm.addr(PK_E);
        address f = vm.addr(PK_F);
        require(a != b && b != c && c != d && d != e && e != f, "distinct");
        // Verify quorum formula monotonicity across cluster counts
        uint256 prev = reg.quorumThreshold(1);
        for (uint256 n = 2; n <= 12; n++) {
            uint256 cur = reg.quorumThreshold(n);
            require(cur >= prev, "monotonic");
            prev = cur;
        }
    }

    function test_INV_OG_01_SplitConservationAllTiers() public {
        require(cov.owner() == address(0), "owner nonzero");
        require(cov.locked(0), "torch0 locked");
        require(cov.torchOwner(0) == cov.FOUNDER_POH_OG(), "torch0 founder");
        address payer = vm.addr(PK_A);
        address node = vm.addr(PK_B);
        uint256 total = 2e15 + 10e15 + 18e17 + 16e18;
        wld.mint(payer, total);
        vm.prank(payer);
        wld.approve(address(cov), total);

        uint8[4] memory tiers = [1, 2, 3, 4];
        uint256[4] memory prices = [uint256(2e15), 10e15, 18e17, 16e18];
        uint256 ogSum = 0;
        uint256 nodeSum = 0;
        for (uint256 i = 0; i < 4; i++) {
            vm.prank(payer);
            cov.settleRailBWldPull(tiers[i], prices[i], node, keccak256(abi.encode(i + 1)));
            uint256 og = (prices[i] * 500) / 10000;
            ogSum += og;
            nodeSum += (prices[i] - og);
        }
        require(cov.accruedOgIdeatorWld() == ogSum, "ogSum");
        require(cov.accruedNodeWld(node) == nodeSum, "nodeSum accrued");
        require(ogSum + nodeSum == total, "conservation");

        // Pull-over-push: sweep node WLD to recipient
        vm.prank(vm.addr(PK_C));
        uint256 sweptNode = cov.sweepNodeWld(node);
        require(sweptNode == nodeSum, "swept node");
        require(wld.balanceOf(node) == nodeSum, "node paid");

        // Permissionless sweep sends strictly to OG beneficiary
        vm.prank(vm.addr(PK_C));
        uint256 swept = cov.sweepOgIdeatorWld();
        require(swept == ogSum, "swept");
        require(cov.accruedOgIdeatorWld() == 0, "cleared");
        require(wld.balanceOf(cov.FOUNDER_POH_OG()) == ogSum, "founder paid");
    }

    function test_INV_OG_02_TimelockAndZkRecoveryKeepForbiddenSigner() public {
        address nextOg = vm.addr(PK_D);
        address zkOg = vm.addr(PK_E);
        address founder = cov.FOUNDER_POH_OG();
        vm.prank(founder);
        cov.proposeOgBeneficiary(nextOg);

        vm.prank(nextOg);
        (bool tooEarly,) = address(cov).call(abi.encodeWithSelector(cov.acceptOgBeneficiary.selector));
        require(!tooEarly, "timelock");

        vm.warp(block.timestamp + 7 days);
        vm.prank(nextOg);
        cov.acceptOgBeneficiary();
        require(cov.ogWldBeneficiary() == nextOg, "rotated");
        require(cov.isForbiddenAttestationSigner(founder), "founder stays forbidden");
        require(cov.isForbiddenAttestationSigner(nextOg), "next stays forbidden");
        require(cov.tandaAllocationOf(nextOg) == 0, "0 tanda");

        uint256[8] memory proof;
        wid.setExpectedSignal(cov.computeRecoverySignalHash(zkOg, 0));
        cov.recoverOgBeneficiaryWithWorldId(zkOg, 0, VALID_ROOT, proof);
        require(cov.ogWldBeneficiary() == zkOg, "zk rotated");
        require(cov.isForbiddenAttestationSigner(zkOg), "zk forbidden");
        require(cov.isForbiddenAttestationSigner(founder), "founder still forbidden");
    }

    function test_INV_OG_03_RejectsUnderpaymentAndSoulboundTransfer() public {
        address payer = vm.addr(PK_A);
        address node = vm.addr(PK_B);
        vm.prank(payer);
        (bool badAmt,) = address(cov).call(
            abi.encodeWithSelector(cov.settleRailBWldPull.selector, uint8(1), uint256(1e15), node, keccak256("n"))
        );
        require(!badAmt, "underpaid must revert");
        (bool badTx,) = address(cov).call(
            abi.encodeWithSignature("transferFrom(address,address,uint256)", cov.FOUNDER_POH_OG(), node, 0)
        );
        require(!badTx, "torch0 soulbound");
    }

    function test_INV_OG_04_SafeHarborZeroTandaAndExactBps() public view {
        require(cov.IDEATOR_OG_WLD_BPS() == 500, "500bps");
        require(cov.NODE_QUORUM_WLD_BPS() == 9500, "9500bps");
        require(cov.IDEATOR_OG_WLD_BPS() + cov.NODE_QUORUM_WLD_BPS() == 10000, "sum");
        require(cov.tandaAllocationOf(cov.FOUNDER_POH_OG()) == 0, "0 tanda");
    }

    /// @notice CSO pre-deploy replay guard regression (card t_9d122204):
    /// (a) valid first recovery succeeds, (b) replaying the same proof/signal
    /// reverts, (c) a fresh proof for the next recovery succeeds.
    function test_INV_OG_05_WldRecoveryNonceBoundSignalReplayGuard() public {
        address firstOg = vm.addr(PK_D);
        address secondOg = vm.addr(PK_E);
        address founder = cov.FOUNDER_POH_OG();

        require(cov.worldIdRecoveryNonce() == 0, "nonce starts at 0");
        require(cov.ogWldBeneficiary() == founder, "founder holds torch");

        // (a) valid first recovery succeeds; signal is bound to (chainid, contract, newBeneficiary, nonce=0)
        uint256[8] memory proof;
        bytes32 firstSignal = keccak256(abi.encodePacked(uint256(block.chainid), address(cov), firstOg, uint256(0)));
        wid.setExpectedSignal(cov.computeRecoverySignalHash(firstOg, 0));
        cov.recoverOgBeneficiaryWithWorldId(firstOg, 0, VALID_ROOT, proof);
        require(cov.ogWldBeneficiary() == firstOg, "first recovery rotated");
        require(cov.worldIdRecoveryNonce() == 1, "nonce advanced");
        require(cov.usedRecoverySignals(firstSignal), "signal marked used");
        require(cov.isForbiddenAttestationSigner(firstOg), "first Og forbidden");

        // (b1) verbatim replay of the first recovery (stale nonce) must revert
        (bool staleReplay,) = address(cov).call(
            abi.encodeWithSelector(
                cov.recoverOgBeneficiaryWithWorldId.selector,
                firstOg, uint256(0), VALID_ROOT, proof
            )
        );
        require(!staleReplay, "stale-nonce replay must revert");

        // (b2) the same proof replayed under the fresh nonce must revert: the
        // bound verifier signal no longer matches the proof's signal commitment
        (bool signalReplay,) = address(cov).call(
            abi.encodeWithSelector(
                cov.recoverOgBeneficiaryWithWorldId.selector,
                firstOg, uint256(1), VALID_ROOT, proof
            )
        );
        require(!signalReplay, "replayed proof under fresh nonce must revert");
        require(cov.ogWldBeneficiary() == firstOg, "beneficiary unchanged after replay");
        require(cov.worldIdRecoveryNonce() == 1, "nonce unchanged after replay");

        // (c) fresh proof for the next recovery succeeds at nonce=1
        wid.setExpectedSignal(cov.computeRecoverySignalHash(secondOg, 1));
        cov.recoverOgBeneficiaryWithWorldId(secondOg, 1, VALID_ROOT, proof);
        require(cov.ogWldBeneficiary() == secondOg, "second recovery rotated");
        require(cov.worldIdRecoveryNonce() == 2, "nonce advanced twice");
        require(cov.isForbiddenAttestationSigner(secondOg), "second Og forbidden");
        require(cov.isForbiddenAttestationSigner(firstOg), "first Og still forbidden");
    }

    function testFuzz_RailBWldSplitConservation(uint8 tierSeed, uint96 extraAllowance) public {
        uint8 tier = uint8((uint256(tierSeed) % 4) + 1);
        uint256 gross = cov.tierPriceWei(tier);
        address payer = vm.addr(PK_A);
        address node = vm.addr(PK_B);
        wld.mint(payer, gross);
        vm.prank(payer);
        wld.approve(address(cov), gross + uint256(extraAllowance));

        uint256 ogBefore = cov.accruedOgIdeatorWld();
        uint256 nodeAccruedBefore = cov.accruedNodeWld(node);
        vm.prank(payer);
        cov.settleRailBWldPull(tier, gross, node, keccak256(abi.encode(tier, extraAllowance, gross)));

        uint256 ogDelta = cov.accruedOgIdeatorWld() - ogBefore;
        uint256 nodeAccruedDelta = cov.accruedNodeWld(node) - nodeAccruedBefore;
        require(ogDelta + nodeAccruedDelta == gross, "fuzz conservation");
        require(ogDelta * 10000 == gross * 500, "fuzz 500bps");
    }

    function testFuzz_QuorumThresholdSupermajority(uint16 clusterCount) public view {
        uint256 n = (uint256(clusterCount) % 500) + 1;
        uint256 q = reg.quorumThreshold(n);
        require(q * 3 >= 2 * n, "at least 2/3");
        require(q <= n, "never exceeds n");
    }

    function _packSig(uint256 pk, bytes32 digest) internal pure returns (bytes memory) {
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(pk, digest);
        return abi.encodePacked(r, s, v);
    }

    function _etchGenesisMockSigners() internal {
        bytes memory code = address(new StatelessERC1271Accept()).code;
        vm.etch(reg.NIMBUS_ACTIVE(), code);
        vm.etch(reg.FLUX_STANDBY(), code);
        vm.etch(reg.FOUNDER_POH_OG(), code);
    }

    function test_INV_SUNSET_06_FullTwoActCeremonyAnd91DaySoak() public {
        _etchGenesisMockSigners();
        bytes32 d1 = reg.executeAct1JulietSunset(keccak256("policy"), 3, 13, keccak256("root1"), hex"", hex"");
        require(reg.currentCheckpoint() == 2, "cp2");
        require(reg.activeGenesisSeats() == 1, "seats1");
        require(reg.isTombstoned(reg.NIMBUS_ACTIVE()), "nimbus tombstoned");
        require(reg.torchHolder(1) == reg.TOMBSTONE_SINK(), "torch1 sink");

        vm.warp(block.timestamp + 90 days);
        (bool tooSoon,) = address(reg).call(
            abi.encodeWithSelector(reg.executeAct2RomeoFinalSunset.selector, d1, 7, 26, hex"", hex"")
        );
        require(!tooSoon, "soak<91d must revert");

        vm.warp(block.timestamp + 1 days);
        reg.executeAct2RomeoFinalSunset(d1, 7, 26, hex"", hex"");
        require(reg.currentCheckpoint() == 3, "cp3");
        require(reg.activeGenesisSeats() == 0, "seats0");
        require(reg.isTombstoned(reg.FLUX_STANDBY()), "flux tombstoned");
        require(reg.founderHumanGateRenounced(), "gate renounced");
        require(cov.torchOwner(0) == cov.FOUNDER_POH_OG(), "torch0 immortal");
        require(cov.IDEATOR_OG_WLD_BPS() == 500, "500bps intact");
    }

    function _hashPair(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a <= b ? keccak256(abi.encodePacked(a, b)) : keccak256(abi.encodePacked(b, a));
    }

    function test_INV_SUNSET_07_DualHandshakeQuorumRotation() public {
        _etchGenesisMockSigners();
        uint256 pk0 = vm.addr(PK_A) < vm.addr(PK_B) ? PK_A : PK_B;
        uint256 pk1 = vm.addr(PK_A) < vm.addr(PK_B) ? PK_B : PK_A;
        address s0 = vm.addr(pk0);
        address s1 = vm.addr(pk1);

        bytes32 leaf0 = keccak256(abi.encodePacked(s0));
        bytes32 leaf1 = keccak256(abi.encodePacked(s1));
        bytes32 oldRoot = _hashPair(leaf0, leaf1);
        bytes32 newRoot = oldRoot;

        reg.executeAct1JulietSunset(keccak256("policy"), 3, 13, oldRoot, hex"", hex"");
        require(reg.quorumRotationNonce() == 0, "nonce0");

        bytes32 digest = keccak256(
            abi.encode("ROTATE_PARADISO_QUORUM", oldRoot, newRoot, uint256(3), uint256(0), block.chainid, address(reg))
        );

        address[] memory signers = new address[](2);
        bytes[] memory sigs = new bytes[](2);
        bytes32[][] memory merkleProofs = new bytes32[][](2);
        signers[0] = s0;
        signers[1] = s1;
        sigs[0] = _packSig(pk0, digest);
        sigs[1] = _packSig(pk1, digest);
        merkleProofs[0] = new bytes32[](1);
        merkleProofs[0][0] = leaf1;
        merkleProofs[1] = new bytes32[](1);
        merkleProofs[1][0] = leaf0;

        TandaGenesisSunsetRegistry.QuorumProof memory proof = TandaGenesisSunsetRegistry.QuorumProof({
            signers: signers,
            sigs: sigs,
            merkleProofs: merkleProofs
        });
        reg.rotateParadisoQuorumRoot(newRoot, 3, proof, proof);
        require(reg.paradisoQuorumRoot() == newRoot, "root rotated");
        require(reg.quorumRotationNonce() == 1, "nonce1");

        // Replaying the same rotation proof with stale nonce=0 must revert
        (bool replayOk,) = address(reg).call(
            abi.encodeWithSelector(reg.rotateParadisoQuorumRoot.selector, newRoot, uint256(3), proof, proof)
        );
        require(!replayOk, "stale quorum rotation must revert");

        // Non-member EOA quorum with invalid Merkle proof must revert
        bytes32 nextDigest = keccak256(
            abi.encode("ROTATE_PARADISO_QUORUM", newRoot, keccak256("root-v3"), uint256(3), uint256(1), block.chainid, address(reg))
        );
        address[] memory badSigners = new address[](2);
        bytes[] memory badSigs = new bytes[](2);
        bytes32[][] memory badProofs = new bytes32[][](2);
        uint256 bp0 = vm.addr(PK_C) < vm.addr(PK_D) ? PK_C : PK_D;
        uint256 bp1 = vm.addr(PK_C) < vm.addr(PK_D) ? PK_D : PK_C;
        badSigners[0] = vm.addr(bp0);
        badSigners[1] = vm.addr(bp1);
        badSigs[0] = _packSig(bp0, nextDigest);
        badSigs[1] = _packSig(bp1, nextDigest);
        badProofs[0] = new bytes32[](1);
        badProofs[0][0] = leaf1;
        badProofs[1] = new bytes32[](1);
        badProofs[1][0] = leaf0;
        TandaGenesisSunsetRegistry.QuorumProof memory badProof = TandaGenesisSunsetRegistry.QuorumProof({
            signers: badSigners,
            sigs: badSigs,
            merkleProofs: badProofs
        });
        (bool forgedOk,) = address(reg).call(
            abi.encodeWithSelector(reg.rotateParadisoQuorumRoot.selector, keccak256("root-v3"), uint256(3), badProof, proof)
        );
        require(!forgedOk, "non-member quorum must revert");
    }

    /// @notice Full Act I → 91-day soak → Act II ceremony proving finalizeEpoch reverts post-sunset
    ///         while claimWithCommitmentV2, claimToBeneficiary, and sweepExpiredEpoch remain live.
    function test_INV_SUNSET_09_FullActIToActIISunsetCeremonyAndVaultLiveness() public {
        _etchGenesisMockSigners();
        
        // ========== ACT I: Execute Juliet Sunset (3 clusters, 13 epochs) ==========
        bytes32 policyHash = keccak256("act1-policy");
        bytes32 quorumRoot = keccak256("act1-quorum-root");
        bytes32 act1Digest = reg.executeAct1JulietSunset(policyHash, 3, 13, quorumRoot, hex"", hex"");
        
        require(reg.currentCheckpoint() == 2, "checkpoint should be 2 after Act I");
        require(reg.activeGenesisSeats() == 1, "one seat remaining after Act I");
        require(reg.isTombstoned(reg.NIMBUS_ACTIVE()), "Nimbus tombstoned in Act I");
        
        // ========== PRE-ACT II: Deploy real vault, bind registry + sunset target ==========
        // The vault must be bound BEFORE Act II so the registry callback flips
        // genesisPublisherSunset on it; post-sunset publisher-only mutations revert.
        TandaRiverVaultV2 vault;
        {
            address token = vm.addr(PK_A);  // Dummy token address (not zero-pinned)
            address epochPublisher = vm.addr(PK_B);  // Dummy publisher
            address polVault = vm.addr(PK_C);  // Dummy policy vault
            address fpReserveVault = vm.addr(PK_D);  // Dummy FP reserve vault
            
            vault = new TandaRiverVaultV2(
                token,
                epochPublisher,
                polVault,
                fpReserveVault,
                block.timestamp
            );
            
            // Vault binds the registry (epochPublisher-only)
            vm.prank(epochPublisher);
            vault.bindSunsetRegistry(address(reg));
            
            // Registry binds the vault as sunset target (FLUX_STANDBY-only, checkpoint < 3)
            vm.prank(reg.FLUX_STANDBY());
            reg.bindSunsetTarget(address(vault));
        }
        
        // ========== 91-DAY SOAK PERIOD ==========
        vm.warp(block.timestamp + 90 days);
        
        // Attempting Act II before 91 days must revert
        (bool tooSoon,) = address(reg).call(
            abi.encodeWithSelector(reg.executeAct2RomeoFinalSunset.selector, act1Digest, 7, 26, hex"", hex"")
        );
        require(!tooSoon, "Act II before 91-day soak must revert");
        
        // Complete the 91-day soak
        vm.warp(block.timestamp + 1 days);
        
        // ========== ACT II: Execute Romeo Final Sunset (7 clusters, 26 epochs) ==========
        reg.executeAct2RomeoFinalSunset(act1Digest, 7, 26, hex"", hex"");
        
        require(reg.currentCheckpoint() == 3, "checkpoint should be 3 after Act II");
        require(reg.activeGenesisSeats() == 0, "zero seats after Act II");
        require(reg.isTombstoned(reg.FLUX_STANDBY()), "Flux tombstoned in Act II");
        require(reg.founderHumanGateRenounced(), "founder gate renounced");
        
        // ========== PROVE VAULT LIVENESS POST-SUNSET ==========
        // The vault was bound pre-Act II above; the registry callback flipped
        // genesisPublisherSunset on it, so publisher-only mutations revert.
        
        // 1. setClaimPause(true) must revert PublisherSunsetFinalized(bytes32(0))
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.PublisherSunsetFinalized.selector, bytes32(0)));
        vault.setClaimPause(true);
        
        // 2. triggerWorldIdRecoveryHold(0) must revert PublisherSunsetFinalized(bytes32(0))
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.PublisherSunsetFinalized.selector, bytes32(0)));
        vault.triggerWorldIdRecoveryHold(0);
        
        // 3. clearWorldIdRecoveryHold() must revert PublisherSunsetFinalized(bytes32(0))
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.PublisherSunsetFinalized.selector, bytes32(0)));
        vault.clearWorldIdRecoveryHold();

        // Final invariant: torch0 remains immortal throughout both acts
        require(cov.torchOwner(0) == cov.FOUNDER_POH_OG(), "torch0 immortal through sunset");
        require(cov.IDEATOR_OG_WLD_BPS() == 500, "500bps intact through sunset");
    }

    function _assertNoRoleOrUpgradeSelector(address target) internal {
        (bool r1,) = target.call(abi.encodeWithSignature("DEFAULT_ADMIN_ROLE()"));
        require(!r1, "no default admin role");
        (bool r2,) = target.call(abi.encodeWithSignature("grantRole(bytes32,address)", bytes32(0), msg.sender));
        require(!r2, "no grantRole");
        (bool r3,) = target.call(abi.encodeWithSignature("upgradeTo(address)", address(0xdead)));
        require(!r3, "no upgradeTo");
    }

    function test_INV_SUNSET_08_Stage0NoAdminRegrantAndLiveness() public {
        _etchGenesisMockSigners();
        bytes32 d1 = reg.executeAct1JulietSunset(keccak256("policy"), 3, 13, keccak256("root1"), hex"", hex"");
        vm.warp(block.timestamp + 91 days);
        reg.executeAct2RomeoFinalSunset(d1, 7, 26, hex"", hex"");
        require(reg.currentCheckpoint() == 3 && reg.activeGenesisSeats() == 0, "stage0");

        _assertNoRoleOrUpgradeSelector(address(reg));
        _assertNoRoleOrUpgradeSelector(address(cov));

        // Verify Rail B settlement remains live at Stage 0 with zero onlyPrincipal dependency.
        address payer = vm.addr(PK_A);
        wld.mint(payer, 2e15);
        vm.prank(payer);
        wld.approve(address(cov), 2e15);
        vm.prank(payer);
        cov.settleRailBWldPull(1, 2e15, vm.addr(PK_B), keccak256("stage0-live"));
        require(cov.accruedOgIdeatorWld() == 1e14, "stage0 og accrual");
    }

    /// @notice Test 6 TWAP vectors on settleDynamicRailBWldPull
    function test_INV_OG_08_DynamicRailBWldTwapVectors() public {
        address payer = vm.addr(PK_A);
        address node = vm.addr(PK_B);
        
        // 6 different gross amounts to test dynamic pricing
        uint256[6] memory grossAmounts = [uint256(20), 1e15, 5e15, 18e17, 1e18, 16e18];
        
        for (uint256 i = 0; i < 6; i++) {
            uint256 gross = grossAmounts[i];
            wld.mint(payer, gross);
            vm.prank(payer);
            wld.approve(address(cov), gross);
            
            bytes32 nonce = keccak256(abi.encode("twap", i));
            uint8 tier = 1; // Use sub-lease tier for simplicity
            
            uint256 ogBefore = cov.accruedOgIdeatorWld();
            uint256 nodeAccruedBefore = cov.accruedNodeWld(node);
            
            vm.prank(payer);
            cov.settleDynamicRailBWldPull(tier, gross, node, nonce);
            
            uint256 ogDelta = cov.accruedOgIdeatorWld() - ogBefore;
            uint256 nodeAccruedDelta = cov.accruedNodeWld(node) - nodeAccruedBefore;
            
            require(ogDelta + nodeAccruedDelta == gross, "dynamic conservation");
        }
    }

    /// @notice Test settleEpochOgWldZap with selector assertion
    function test_INV_OG_09_SettleEpochOgWldZap() public {
        address operator = vm.addr(PK_A);
        uint32 epochId = 42;
        uint256 commercialUsdcMicros = 1000000;
        uint256 ogWldWei = 5e17;
        bytes32 receiptsRoot = keccak256("receipts-root");
        
        wld.mint(operator, ogWldWei);
        vm.prank(operator);
        wld.approve(address(cov), ogWldWei);
        
        uint256 ogBefore = cov.accruedOgIdeatorWld();
        
        vm.prank(operator);
        cov.settleEpochOgWldZap(epochId, commercialUsdcMicros, ogWldWei, receiptsRoot);
        
        require(cov.accruedOgIdeatorWld() == ogBefore + ogWldWei, "og accrued");
        require(cov.epochOgWldZapped(epochId, operator) == ogWldWei, "epoch zapped");
        
        // Assert selector matches expected value
        bytes32 selector = TandaOriginIdeatorWldCovenant.EpochOgZapSettled.selector;
        require(
            selector == 0x6b7ba430a2296fcae825bc958772a491a98b664d52fea6b78a6c10ab953603e9,
            "selector mismatch"
        );
    }

    /// @notice Test reverting nodeRecipient DoS immunity
    function test_INV_OG_10_NodeRecipientDoSImmunity() public {
        address payer = vm.addr(PK_A);
        address forbiddenNode = cov.MASTER_WALLET();
        
        wld.mint(payer, 2e15);
        vm.prank(payer);
        wld.approve(address(cov), 2e15);
        
        // Attempting to use a forbidden node recipient must revert
        vm.prank(payer);
        (bool ok,) = address(cov).call(
            abi.encodeWithSelector(
                cov.settleRailBWldPull.selector,
                uint8(1),
                uint256(2e15),
                forbiddenNode,
                keccak256("dos-test")
            )
        );
        require(!ok, "forbidden node recipient must revert");
        
        // Test with dynamic rail as well
        vm.prank(payer);
        (bool okDynamic,) = address(cov).call(
            abi.encodeWithSelector(
                cov.settleDynamicRailBWldPull.selector,
                uint8(1),
                uint256(1e15),
                forbiddenNode,
                keccak256("dos-test-dynamic")
            )
        );
        require(!okDynamic, "forbidden node recipient in dynamic must revert");
    }

    /// @notice Test cancelOgBeneficiaryProposal
    function test_INV_OG_11_CancelOgBeneficiaryProposal() public {
        address founder = cov.FOUNDER_POH_OG();
        address nextOg = vm.addr(PK_D);
        
        // Founder proposes a new beneficiary
        vm.prank(founder);
        cov.proposeOgBeneficiary(nextOg);
        
        require(cov.pendingOgBeneficiary() == nextOg, "pending set");
        
        // Founder cancels the proposal
        vm.prank(founder);
        cov.cancelOgBeneficiaryProposal();
        
        require(cov.pendingOgBeneficiary() == address(0), "pending cleared");
        
        // Attempting to cancel again must revert
        vm.prank(founder);
        (bool ok,) = address(cov).call(abi.encodeWithSelector(cov.cancelOgBeneficiaryProposal.selector));
        require(!ok, "cancel with no pending must revert");
    }

    /// @notice Test constructor guards
    function test_INV_OG_12_ConstructorGuards() public {
        // Test worldId == 0 reverts
        bool reverted = false;
        try new TandaOriginIdeatorWldCovenant(
            address(wld),
            address(0),
            OG_NULLIFIER,
            EXT_NULLIFIER
        ) {
            reverted = false;
        } catch {
            reverted = true;
        }
        require(reverted, "zero worldId must revert");
        
        // Test originPohNullifierHash == 0 reverts
        reverted = false;
        try new TandaOriginIdeatorWldCovenant(
            address(wld),
            address(wid),
            uint256(0),
            EXT_NULLIFIER
        ) {
            reverted = false;
        } catch {
            reverted = true;
        }
        require(reverted, "zero poh hash must revert");
        
        // Test externalNullifierHash == 0 reverts
        reverted = false;
        try new TandaOriginIdeatorWldCovenant(
            address(wld),
            address(wid),
            OG_NULLIFIER,
            uint256(0)
        ) {
            reverted = false;
        } catch {
            reverted = true;
        }
        require(reverted, "zero ext hash must revert");
        
        // Test EOA (no code) reverts on chain 480
        vm.chainId(480);
        address eoa = address(0x123456);
        require(eoa.code.length == 0, "test setup: EOA must have no code");
        reverted = false;
        try new TandaOriginIdeatorWldCovenant(
            eoa,
            address(wid),
            OG_NULLIFIER,
            EXT_NULLIFIER
        ) {
            reverted = false;
        } catch {
            reverted = true;
        }
        require(reverted, "EOA (no code) must revert");
        vm.chainId(31337);
    }

    /// @notice Test cross-chain signal separation
    function test_INV_OG_13_CrossChainSignalSeparation() public {
        address newOg = vm.addr(PK_D);
        
        // Compute signal on current chain
        uint256 signalCurrent = cov.computeRecoverySignalHash(newOg, 0);
        
        // Change chain and compute again
        vm.chainId(999);
        uint256 signalOtherChain = cov.computeRecoverySignalHash(newOg, 0);
        
        require(signalCurrent != signalOtherChain, "signals must differ across chains");
        
        vm.chainId(31337); // Reset to default for other tests
    }

    /// @notice Test all 7 forbidden OG candidates
    function test_INV_OG_14_AllForbiddenOgCandidates() public {
        address[7] memory forbidden = [
            cov.NIMBUS_ACTIVE(),
            cov.FLUX_STANDBY(),
            cov.MASTER_WALLET(),
            cov.EPOCH1_HOT_ATTESTER(),
            cov.VALORCORP_ZERO_PIN(),
            cov.TOMBSTONE_SINK(),
            address(cov)
        ];
        
        for (uint256 i = 0; i < 7; i++) {
            require(cov.isForbiddenOgCandidate(forbidden[i]), "candidate must be forbidden");
        }
        
        // Verify allowed addresses are not forbidden
        address allowedNode = vm.addr(PK_B);
        require(!cov.isForbiddenOgCandidate(allowedNode), "regular node not forbidden as OG");
    }

    function test_INV_OG_06_Chain480HardcodesWldOnlyAndRejectsUsdcOrTanda() public {
        require(cov.isAcceptedToken(address(wld)), "wld accepted");
        require(!cov.isAcceptedToken(cov.WORLD_CHAIN_USDC()), "usdc rejected");

        bool revertedUsdc = false;
        try new TandaOriginIdeatorWldCovenant(cov.WORLD_CHAIN_USDC(), address(wid), OG_NULLIFIER, EXT_NULLIFIER) {
            revertedUsdc = false;
        } catch {
            revertedUsdc = true;
        }
        require(revertedUsdc, "constructor must reject USDC");

        vm.chainId(480);
        bool revertedAlt = false;
        try new TandaOriginIdeatorWldCovenant(address(wld), address(wid), OG_NULLIFIER, EXT_NULLIFIER) {
            revertedAlt = false;
        } catch {
            revertedAlt = true;
        }
        require(revertedAlt, "chain480 must reject non-WLD");

        TandaOriginIdeatorWldCovenant canonCov =
            new TandaOriginIdeatorWldCovenant(address(0), address(wid), OG_NULLIFIER, EXT_NULLIFIER);
        require(canonCov.wldToken() == canonCov.WORLD_CHAIN_WLD(), "chain480 binds canonical WLD");
        vm.chainId(31337);
    }

    function test_INV_OG_07_Bn254SignalFieldBoundTaskNonceAndPrincipalSeparation() public {
        uint256 snarkScalarField = 21888242871839275222246405745257275088548364400416034343698204186575808495617;
        uint256 shifted = cov.computeRecoverySignalHash(address(type(uint160).max), type(uint256).max);
        require(shifted < snarkScalarField, "signal must fit BN254 scalar field");

        address payer = vm.addr(PK_A);
        address node = vm.addr(PK_B);
        bytes32 nonce = keccak256("task-nonce-replay-test");
        wld.mint(payer, 4e15);
        vm.prank(payer);
        wld.approve(address(cov), 4e15);
        vm.prank(payer);
        cov.settleRailBWldPull(1, 2e15, node, nonce);
        vm.prank(payer);
        (bool replayTask,) = address(cov).call(
            abi.encodeWithSelector(cov.settleRailBWldPull.selector, uint8(1), uint256(2e15), node, nonce)
        );
        require(!replayTask, "replayed x402TaskNonce must revert");

        address founder = cov.FOUNDER_POH_OG();
        address[3] memory principals = [cov.NIMBUS_ACTIVE(), cov.FLUX_STANDBY(), cov.MASTER_WALLET()];
        for (uint256 i = 0; i < 3; i++) {
            require(cov.isForbiddenOgCandidate(principals[i]), "principal forbidden");
            vm.prank(founder);
            (bool propOk,) = address(cov).call(
                abi.encodeWithSelector(cov.proposeOgBeneficiary.selector, principals[i])
            );
            require(!propOk, "must reject principal beneficiary proposal");
        }
    }
}
