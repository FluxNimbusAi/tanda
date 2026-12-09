// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaToken} from "../contracts/TandaToken.sol";
import {TandaRiverVault} from "../contracts/TandaRiverVault.sol";

contract TandaRiverVaultPhase0Test is Test {
    address constant FOUNDER = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;

    address publisher = makeAddr("epochPublisher");
    address polVault = makeAddr("polVault");
    address alice = makeAddr("alice");

    TandaToken token;
    TandaRiverVault vault;

    function setUp() public {
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        token = new TandaToken(predictedVault, polVault);
        vault = new TandaRiverVault(address(token), publisher, block.timestamp);
        assertEq(address(vault), predictedVault, "predicted vault address mismatch");
    }

    function test_genesis_98_2_custody_and_zero_admin_selectors() public {
        assertEq(token.balanceOf(address(vault)), 32_340_000e18);
        assertEq(token.balanceOf(polVault), 660_000e18);
        assertEq(vault.maxAnchorableBudget(), 565_950e18);

        (bool okOwner,) = address(vault).staticcall(abi.encodeWithSignature("owner()"));
        (bool okPause,) = address(vault).call(abi.encodeWithSignature("pause()"));
        (bool okUnpause,) = address(vault).call(abi.encodeWithSignature("unpause()"));
        (bool okSweep,) = address(vault).call(abi.encodeWithSignature("sweepSurplus()"));
        (bool okMint,) = address(vault).call(abi.encodeWithSignature("mint(address,uint256)", alice, 1e18));

        assertFalse(okOwner, "owner() must not exist");
        assertFalse(okPause, "pause() must not exist");
        assertFalse(okUnpause, "unpause() must not exist");
        assertFalse(okSweep, "sweepSurplus() must not exist");
        assertFalse(okMint, "mint() must not exist");
    }

    function test_constructor_guards_founder_and_zero_address() public {
        vm.expectRevert(TandaRiverVault.ZeroAddress.selector);
        new TandaRiverVault(address(0), publisher, block.timestamp);

        vm.expectRevert(TandaRiverVault.ZeroAddress.selector);
        new TandaRiverVault(address(token), address(0), block.timestamp);

        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        new TandaRiverVault(FOUNDER, publisher, block.timestamp);

        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        new TandaRiverVault(address(token), FOUNDER, block.timestamp);
    }

    function _verifyAndClaimEpoch0(
        address wallet,
        uint256 creditUnits,
        bytes32 expectedLeaf,
        bytes32[] memory proof
    ) internal {
        assertEq(vault.computeLeaf(0, wallet, creditUnits, 0), expectedLeaf);
        vm.prank(wallet);
        vault.claimEpoch(0, creditUnits, 0, proof);
        assertEq(token.balanceOf(wallet), creditUnits);
    }

    function test_python_epoch0_mainnet_seed_merkle_proofs_verify_exact() public {
        uint256 c0 = 382565502147000000;
        uint256 c1 = 102069751920000000;
        uint256 c2 = 405028718372000000;
        uint128 epochBudget = uint128(c0 + c1 + c2);

        vm.prank(publisher);
        vault.anchorEpoch(
            0,
            0x298a235e2d020287a57f87ed3c62fb8e5888a608ec4fd73398ca0e7477277479,
            epochBudget
        );

        assertEq(vault.nextEpochId(), 1);
        assertEq(vault.totalCommittedUnclaimed(), epochBudget);

        bytes32[] memory proof0 = new bytes32[](2);
        proof0[0] = 0x1d2b15b7bf926a4a56d7afa7ea1905cf722c079b9f966acecd4cc1e15386624f;
        proof0[1] = 0x20d980ff3afd7d90055aa43b66bc1d719c5c8c57299dcbec915bb60f2f483d76;
        _verifyAndClaimEpoch0(
            0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b,
            c0,
            0x1bd021c089f8705df3d914099d50b1a64e809e4f44c41b3b22ab3b8cf8d59efd,
            proof0
        );

        bytes32[] memory proof1 = new bytes32[](2);
        proof1[0] = 0x1bd021c089f8705df3d914099d50b1a64e809e4f44c41b3b22ab3b8cf8d59efd;
        proof1[1] = 0x20d980ff3afd7d90055aa43b66bc1d719c5c8c57299dcbec915bb60f2f483d76;
        _verifyAndClaimEpoch0(
            0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F,
            c1,
            0x1d2b15b7bf926a4a56d7afa7ea1905cf722c079b9f966acecd4cc1e15386624f,
            proof1
        );

        bytes32[] memory proof2 = new bytes32[](1);
        proof2[0] = 0xc81c52081f89d4708c49f669382d5ab4b8d4fedda887744a85c465262b36878b;
        _verifyAndClaimEpoch0(
            0xF76b2c6eA85C30ef3562b471A1E33C8d57786D5F,
            c2,
            0x20d980ff3afd7d90055aa43b66bc1d719c5c8c57299dcbec915bb60f2f483d76,
            proof2
        );

        assertEq(vault.totalCommittedUnclaimed(), 0);
        assertEq(token.balanceOf(address(vault)), 32_340_000e18 - uint256(epochBudget));

        vm.prank(0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b);
        vm.expectRevert(
            abi.encodeWithSelector(
                TandaRiverVault.AlreadyClaimed.selector,
                0,
                0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b
            )
        );
        vault.claimEpoch(0, c0, 0, proof0);
    }

    function test_tampered_proof_founder_exclusion_and_ascent_monotonicity() public {
        bytes32[] memory emptyProof = new bytes32[](0);

        // Unauthorized publisher & invalid budget guards
        vm.prank(alice);
        vm.expectRevert(TandaRiverVault.UnauthorizedPublisher.selector);
        vault.anchorEpoch(0, bytes32(uint256(1)), 1e18);

        vm.prank(publisher);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVault.EpochSequenceMismatch.selector, 0, 1));
        vault.anchorEpoch(1, bytes32(uint256(1)), 1e18);

        uint256 maxAllowed0 = vault.maxAnchorableBudget();
        vm.prank(publisher);
        vm.expectRevert(
            abi.encodeWithSelector(TandaRiverVault.InvalidEpochBudget.selector, maxAllowed0 + 1, maxAllowed0)
        );
        vault.anchorEpoch(0, bytes32(uint256(1)), uint128(maxAllowed0 + 1));

        // Epoch 0: alice unlocks B2 (bit 2 = 0x04)
        bytes32 leaf0 = vault.computeLeaf(0, alice, 100e18, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(0, leaf0, 100e18);

        // Founder hard-excluded
        vm.prank(FOUNDER);
        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        vault.claimEpoch(0, 100e18, 0x04, emptyProof);

        // Tampered creditUnits fails Merkle verification
        vm.prank(alice);
        vm.expectRevert(TandaRiverVault.InvalidMerkleProof.selector);
        vault.claimEpoch(0, 99e18, 0x04, emptyProof);

        // Valid B2 claim succeeds
        vm.prank(alice);
        vault.claimEpoch(0, 100e18, 0x04, emptyProof);
        assertEq(vault.ascentBitmap(alice), 0x04);
        assertEq(token.balanceOf(alice), 100e18);

        // Epoch 1 cannot be anchored before 7 days
        uint256 earliestEpoch1 = vault.genesisTimestamp() + 7 days;
        uint256 nowTs = block.timestamp;
        vm.expectRevert(
            abi.encodeWithSelector(
                TandaRiverVault.EpochCadenceNotReached.selector,
                earliestEpoch1,
                nowTs
            )
        );
        vm.prank(publisher);
        vault.anchorEpoch(1, bytes32(uint256(2)), 50e18);

        vm.warp(block.timestamp + 7 days);

        // Regressing bitmap (dropping B2 = 0x04 to 0x08 without B2 bit) reverts
        bytes32 leafRegress = vault.computeLeaf(1, alice, 50e18, 0x08);
        vm.prank(publisher);
        vault.anchorEpoch(1, leafRegress, 50e18);

        vm.prank(alice);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVault.AscentBitmapRegression.selector, 0x04, 0x08));
        vault.claimEpoch(1, 50e18, 0x08, emptyProof);

        // Epoch 2: invalid bit 0x01 reverts with InvalidAscentBits
        vm.warp(block.timestamp + 7 days);
        bytes32 leafBadBit = vault.computeLeaf(2, alice, 50e18, 0x05);
        vm.prank(publisher);
        vault.anchorEpoch(2, leafBadBit, 50e18);

        vm.prank(alice);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVault.InvalidAscentBits.selector, 0x05));
        vault.claimEpoch(2, 50e18, 0x05, emptyProof);

        // Epoch 3: valid progression B2 -> B3 (0x04 -> 0x0C) succeeds
        vm.warp(block.timestamp + 7 days);
        bytes32 leafValid = vault.computeLeaf(3, alice, 75e18, 0x0C);
        vm.prank(publisher);
        vault.anchorEpoch(3, leafValid, 75e18);

        vm.prank(alice);
        vault.claimEpoch(3, 75e18, 0x0C, emptyProof);
        assertEq(vault.ascentBitmap(alice), 0x0C);
        assertEq(token.balanceOf(alice), 175e18);
    }

    function testFuzz_multi_epoch_175bps_decay_and_unclaimed_solvency(
        uint16 bps0,
        uint16 bps1,
        uint16 bps2
    ) public {
        uint256 r0 = bound(uint256(bps0), 1, vault.MAX_EPOCH_DECAY_BPS());
        uint256 r1 = bound(uint256(bps1), 1, vault.MAX_EPOCH_DECAY_BPS());
        uint256 r2 = bound(uint256(bps2), 1, vault.MAX_EPOCH_DECAY_BPS());
        bytes32[] memory emptyProof = new bytes32[](0);

        uint128 b0 = uint128((token.balanceOf(address(vault)) * r0) / vault.BPS_DENOMINATOR());
        bytes32 leaf0 = vault.computeLeaf(0, alice, b0, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(0, leaf0, b0);

        // Leave Epoch 0 unclaimed and advance 7 days; Epoch 1 cap uses unallocated = bal - b0
        vm.warp(block.timestamp + 7 days);
        uint256 unalloc1 = token.balanceOf(address(vault)) - vault.totalCommittedUnclaimed();
        assertEq(vault.maxAnchorableBudget(), (unalloc1 * vault.MAX_EPOCH_DECAY_BPS()) / vault.BPS_DENOMINATOR());
        uint128 b1 = uint128((unalloc1 * r1) / vault.BPS_DENOMINATOR());
        bytes32 leaf1 = vault.computeLeaf(1, alice, b1, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(1, leaf1, b1);

        // Claim Epoch 1 while Epoch 0 stays queued
        vm.prank(alice);
        vault.claimEpoch(1, b1, 0x04, emptyProof);
        assertEq(vault.totalCommittedUnclaimed(), b0);

        // Advance another 7 days and anchor Epoch 2
        vm.warp(block.timestamp + 7 days);
        uint256 unalloc2 = token.balanceOf(address(vault)) - vault.totalCommittedUnclaimed();
        uint128 b2 = uint128((unalloc2 * r2) / vault.BPS_DENOMINATOR());
        bytes32 leaf2 = vault.computeLeaf(2, alice, b2, 0x0C);
        vm.prank(publisher);
        vault.anchorEpoch(2, leaf2, b2);

        // Claim Epoch 2, then finally claim Epoch 0 (bitmap unchanged at 0x0C? Wait: Epoch 0 proof uses 0x04 which passes because (0x04 & 0x0C) would fail! So check claimEpoch 0 before 0x0C OR verify monotonicity guard holds)
        // Wait: to keep valid monotone ordering if claiming Epoch 0 after Epoch 2, alice claims Epoch 0 before claiming Epoch 2's 0x0C upgrade!
        vm.prank(alice);
        vault.claimEpoch(0, b0, 0x04, emptyProof);

        vm.prank(alice);
        vault.claimEpoch(2, b2, 0x0C, emptyProof);

        assertEq(vault.totalCommittedUnclaimed(), 0);
        assertEq(token.balanceOf(alice), uint256(b0) + uint256(b1) + uint256(b2));
        assertEq(token.balanceOf(address(vault)) + token.balanceOf(alice), 32_340_000e18);
    }
}
