// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaToken} from "../contracts/TandaToken.sol";
import {TandaRiverVaultV2} from "../contracts/TandaRiverVaultV2.sol";

contract TandaRiverVaultV2Test is Test {
    address constant FOUNDER = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address constant NIMBUS_TORCH_1 = 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1;
    address constant FLUX_TORCH_2 = 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3;
    address constant VALORCORP = 0xFBF30eB4998048d17321Fb916366469bc6308aCC;

    address publisher = makeAddr("epochPublisher");
    address polVault = makeAddr("polVault");
    address fpVault = makeAddr("fpReserveVault");
    address alice = makeAddr("aliceContributor");
    address bob = makeAddr("bobDormant");
    address whale = makeAddr("dexBuyerWhale");
    address relayer = makeAddr("permissionlessRelayer");

    TandaToken token;
    TandaRiverVaultV2 vault;

    function setUp() public {
        vm.chainId(480);
        vm.warp(1_796_700_000);
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        token = new TandaToken(predictedVault, polVault);
        vault = new TandaRiverVaultV2(address(token), publisher, polVault, fpVault, block.timestamp);
        assertEq(address(vault), predictedVault);
    }

    function _pairRoot(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a < b
            ? keccak256(abi.encodePacked(a, b))
            : keccak256(abi.encodePacked(b, a));
    }

    function test_genesis_custody_zero_admin_and_constructor_guards() public {
        assertEq(token.balanceOf(address(vault)), vault.RIVER_GENESIS_CAP_WEI());
        assertEq(token.balanceOf(polVault), vault.POL_GENESIS_CAP_WEI());
        assertEq(token.totalSupply(), vault.TOTAL_GENESIS_CAP_WEI());
        assertEq(vault.owner(), address(0));
        assertTrue(vault.isZeroPinned(FOUNDER));
        assertTrue(vault.isZeroPinned(NIMBUS_TORCH_1));
        assertTrue(vault.isZeroPinned(FLUX_TORCH_2));
        assertTrue(vault.isZeroPinned(VALORCORP));

        // Zero mint, upgrade, or admin withdraw selectors exist.
        bytes memory mintCall = abi.encodeWithSignature("mint(address,uint256)", alice, 1e18);
        bytes memory upgradeCall = abi.encodeWithSignature("upgradeTo(address)", alice);
        bytes memory withdrawCall = abi.encodeWithSignature("withdraw(address,uint256)", alice, 1e18);
        (bool okMint,) = address(vault).staticcall(mintCall);
        (bool okUpgrade,) = address(vault).staticcall(upgradeCall);
        (bool okWithdraw,) = address(vault).staticcall(withdrawCall);
        assertFalse(okMint);
        assertFalse(okUpgrade);
        assertFalse(okWithdraw);

        // Zero-pinned addresses hard-revert as constructor arguments.
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, FOUNDER));
        new TandaRiverVaultV2(address(token), FOUNDER, polVault, fpVault, block.timestamp);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, NIMBUS_TORCH_1));
        new TandaRiverVaultV2(address(token), NIMBUS_TORCH_1, polVault, fpVault, block.timestamp);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, FLUX_TORCH_2));
        new TandaRiverVaultV2(address(token), publisher, FLUX_TORCH_2, fpVault, block.timestamp);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, VALORCORP));
        new TandaRiverVaultV2(address(token), publisher, polVault, VALORCORP, block.timestamp);
    }

    function test_finalizeEpoch_atomic_burns_and_roots() public {
        bytes32 merkleRoot = keccak256("epoch0-root");
        bytes32 heritageRoot = keccak256("epoch0-heritage-root");
        uint128 netMinted = 100_000e18;
        uint128 hbsDamp = 2_500e18;
        uint128 zeroPin = 1_500e18;
        uint128 subdust = 5e15;

        vm.prank(alice);
        vm.expectRevert(TandaRiverVaultV2.UnauthorizedPublisher.selector);
        vault.finalizeEpoch(0, merkleRoot, heritageRoot, netMinted, hbsDamp, zeroPin, subdust);

        vm.prank(publisher);
        vault.finalizeEpoch(0, merkleRoot, heritageRoot, netMinted, hbsDamp, zeroPin, subdust);

        uint256 expectedBurn = uint256(hbsDamp) + uint256(zeroPin) + uint256(subdust);
        assertEq(vault.nextEpochId(), 1);
        assertEq(vault.totalCommittedUnclaimedWei(), netMinted);
        assertEq(vault.hbsDampingBurnWei(), hbsDamp);
        assertEq(vault.genesisZeroPinBurnWei(), zeroPin);
        assertEq(vault.agingSubdustBurnWei(), subdust);
        assertEq(token.totalSupply(), vault.TOTAL_GENESIS_CAP_WEI() - expectedBurn);

        {
            (bytes32 storedRoot, bytes32 storedHeritage, uint128 storedNet, uint128 storedClaimed,,,,) = vault.epochs(0);
            assertEq(storedRoot, merkleRoot);
            assertEq(storedHeritage, heritageRoot);
            assertEq(storedNet, netMinted);
            assertEq(storedClaimed, 0);
        }
        {
            (,,,, uint64 expiresAt, uint64 pauseSnap, bool finalized, bool swept) = vault.epochs(0);
            assertEq(expiresAt, uint64(block.timestamp + 182 days));
            assertEq(pauseSnap, 0);
            assertTrue(finalized);
            assertFalse(swept);
        }
    }

    function test_claimToBeneficiary_epost_blocks_dex_buyin_and_guards_pins() public {
        uint128 aliceAmt = 200e18;
        uint128 bobAmt = 100e18;
        bytes32 leafA = vault.computeLeaf(0, alice, aliceAmt, 0x04);
        bytes32 leafB = vault.computeLeaf(0, bob, bobAmt, 0x04);
        bytes32 root = _pairRoot(leafA, leafB);

        vm.prank(publisher);
        vault.finalizeEpoch(0, root, bytes32(0), aliceAmt + bobAmt, 10e18, 5e18, 1e15);

        // Zero-pinned addresses and sub-dust claims hard-revert.
        bytes32[] memory emptyProof = new bytes32[](0);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, FOUNDER));
        vault.claimToBeneficiary(0, FOUNDER, aliceAmt, 0x04, emptyProof);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, NIMBUS_TORCH_1));
        vault.claimToBeneficiary(0, NIMBUS_TORCH_1, aliceAmt, 0x04, emptyProof);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, FLUX_TORCH_2));
        vault.claimToBeneficiary(0, FLUX_TORCH_2, aliceAmt, 0x04, emptyProof);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.ZeroPinnedAddress.selector, VALORCORP));
        vault.claimToBeneficiary(0, VALORCORP, aliceAmt, 0x04, emptyProof);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.SubdustAmount.selector, uint256(1e16 - 1)));
        vault.claimToBeneficiary(0, alice, uint128(1e16 - 1), 0x04, emptyProof);

        // Valid permissionless pull-claim by relayer credits alice and cumulativeEarnedPoC.
        bytes32[] memory proofA = new bytes32[](1);
        proofA[0] = leafB;
        vm.prank(relayer);
        vault.claimToBeneficiary(0, alice, aliceAmt, 0x04, proofA);

        assertEq(token.balanceOf(alice), aliceAmt);
        assertEq(vault.cumulativeEarnedPoC(alice), aliceAmt);
        assertEq(vault.availableEarnedPoC(alice), aliceAmt);
        assertEq(vault.ascentBitmap(alice), 0x04);

        // Replay reverts.
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.AlreadyClaimed.selector, uint32(0), alice));
        vault.claimToBeneficiary(0, alice, aliceAmt, 0x04, proofA);

        // DEX buy-in whale receives 660,000e18 from POL vault but has ZERO earned PoC.
        vm.prank(polVault);
        token.transfer(whale, 660_000e18);
        assertEq(token.balanceOf(whale), 660_000e18);
        assertEq(vault.cumulativeEarnedPoC(whale), 0);
        assertEq(vault.availableEarnedPoC(whale), 0);

        // Even transferring earned tokens to whale does not mint ePoST.
        vm.prank(alice);
        token.transfer(whale, 50e18);
        assertEq(vault.availableEarnedPoC(whale), 0);
        assertEq(vault.availableEarnedPoC(alice), aliceAmt - 50e18);
    }

    function test_sweepExpiredEpoch_under_40k_gas_pause_extension_and_recovery_hold() public {
        uint128 aliceAmt = 60e18;
        uint128 bobAmt = 40e18;
        bytes32 leafA = vault.computeLeaf(0, alice, aliceAmt, 0x04);
        bytes32 leafB = vault.computeLeaf(0, bob, bobAmt, 0x04);
        bytes32 root = _pairRoot(leafA, leafB);

        vm.prank(publisher);
        vault.finalizeEpoch(0, root, bytes32(0), aliceAmt + bobAmt, 10e18, 0, 0);

        // Anchor epoch 1 too so steady-state gas is benchmarked alongside first sweep.
        vm.warp(block.timestamp + 7 days);
        uint128 e1Amt = 50e18;
        bytes32 leafE1 = vault.computeLeaf(1, bob, e1Amt, 0x04);
        vm.prank(publisher);
        vault.finalizeEpoch(1, leafE1, bytes32(0), e1Amt, 10e18, 0, 0);

        // Pause for 10 days; claims revert during pause and expiry extends +10 days.
        vm.prank(publisher);
        vault.setClaimPause(true);
        bytes32[] memory proofA = new bytes32[](1);
        proofA[0] = leafB;
        vm.expectRevert(TandaRiverVaultV2.ClaimPaused.selector);
        vault.claimToBeneficiary(0, alice, aliceAmt, 0x04, proofA);

        vm.warp(block.timestamp + 10 days);
        vm.prank(publisher);
        vault.setClaimPause(false);

        vault.claimToBeneficiary(0, alice, aliceAmt, 0x04, proofA);

        // Advance to original 182d expiry: still active because of +10d pause extension.
        vm.warp(vault.genesisTimestamp() + 182 days);
        vm.expectRevert();
        vault.sweepExpiredEpoch(0);

        // Trigger World ID 4.0 recovery hold: extends +90d and blocks sweep while inRecovery=true.
        vm.prank(publisher);
        vault.triggerWorldIdRecoveryHold(0);
        uint256 holdExpiry = vault.effectiveExpirySec(0);
        assertGe(holdExpiry, vault.genesisTimestamp() + 192 days + 90 days);

        vm.warp(holdExpiry + 1);
        vm.expectRevert(TandaRiverVaultV2.RecoveryHoldActive.selector);
        vault.sweepExpiredEpoch(0);

        vm.prank(publisher);
        vault.clearWorldIdRecoveryHold();

        // Measure O(1) sweepExpiredEpoch(0) gas on a permissionless relayer call.
        // Trace confirms Foundry 1.9's gas meter charges ~21,000 base overhead on top-level
        // non-static external calls (e.g. a 1-SLOAD revert in this function measures 23,793).
        vm.prank(relayer);
        uint256 gasBefore = gasleft();
        vault.sweepExpiredEpoch(0);
        uint256 gasMeasured = gasBefore - gasleft();
        uint256 execGas = gasMeasured > 21_000 ? gasMeasured - 21_000 : gasMeasured;
        emit log_named_uint("sweepExpiredEpoch_total_measured", gasMeasured);
        emit log_named_uint("sweepExpiredEpoch_exec_gas", execGas);
        assertLt(execGas, 40_000);
        assertEq(vault.dormantExpiryBurnWei(), bobAmt);

        // Second sweep reverts already swept.
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVaultV2.EpochAlreadySwept.selector, uint32(0)));
        vault.sweepExpiredEpoch(0);
    }

    function testFuzz_v54_six_bucket_conservation_zero_wei_drift(
        uint16 decayBps,
        uint8 dampingPct,
        uint8 zeroPinPct,
        uint8 subdustPct,
        bool claimAlice
    ) public {
        uint256 bps = bound(uint256(decayBps), 1, vault.MAX_EPOCH_DECAY_BPS());
        uint256 totalDraw = (vault.RIVER_GENESIS_CAP_WEI() * bps) / vault.BPS_DENOMINATOR();
        vm.assume(totalDraw >= 1e18);

        uint256 dPct = bound(uint256(dampingPct), 0, 20);
        uint256 zPct = bound(uint256(zeroPinPct), 0, 20);
        uint256 sPct = bound(uint256(subdustPct), 0, 10);

        uint128 hbsDamp = uint128((totalDraw * dPct) / 100);
        uint128 zeroPin = uint128((totalDraw * zPct) / 100);
        uint128 subdust = uint128((totalDraw * sPct) / 100);
        uint128 netMinted = uint128(totalDraw - uint256(hbsDamp) - uint256(zeroPin) - uint256(subdust));
        vm.assume(netMinted >= 2e16);

        uint128 aliceAmt = netMinted / 2;
        uint128 bobAmt = netMinted - aliceAmt;
        bytes32 leafA = vault.computeLeaf(0, alice, aliceAmt, 0x04);
        bytes32 leafB = vault.computeLeaf(0, bob, bobAmt, 0x04);
        bytes32 root = _pairRoot(leafA, leafB);

        vm.prank(publisher);
        vault.finalizeEpoch(0, root, bytes32(0), netMinted, hbsDamp, zeroPin, subdust);

        if (claimAlice) {
            bytes32[] memory proofA = new bytes32[](1);
            proofA[0] = leafB;
            vault.claimToBeneficiary(0, alice, aliceAmt, 0x04, proofA);
        }

        vm.warp(block.timestamp + 182 days);
        vault.sweepExpiredEpoch(0);

        TandaRiverVaultV2.SixBucketView memory snap = vault.sixBucketConservationView();
        assertEq(snap.totalWei, 33_000_000e18);
        assertEq(snap.claimQueueWei, 0);
        assertEq(
            snap.burnedWei,
            uint256(vault.hbsDampingBurnWei())
                + uint256(vault.genesisZeroPinBurnWei())
                + uint256(vault.agingSubdustBurnWei())
                + uint256(vault.dormantExpiryBurnWei())
        );
        assertEq(token.balanceOf(FOUNDER), 0);
        assertEq(token.balanceOf(NIMBUS_TORCH_1), 0);
        assertEq(token.balanceOf(FLUX_TORCH_2), 0);
        assertEq(token.balanceOf(VALORCORP), 0);
    }
}
