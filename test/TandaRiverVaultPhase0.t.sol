// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaToken} from "../contracts/TandaToken.sol";
import {TandaRiverVault} from "../contracts/TandaRiverVault.sol";
import {DeployTandaRiver480, TandaRiverGenesisDeployer} from "../script/DeployTandaRiver480.s.sol";

contract TandaRiverVaultPhase0Test is Test {
    address constant FOUNDER = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;

    address publisher = makeAddr("epochPublisher");
    address polVault = makeAddr("polVault");
    address alice = makeAddr("alice");
    address bob = makeAddr("bob");

    TandaToken token;
    TandaRiverVault vault;

    function setUp() public {
        vm.chainId(480);
        vm.warp(1_796_700_000);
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

    function test_constructor_guards_founder_zero_address_and_backdated_genesis() public {
        vm.expectRevert(TandaRiverVault.ZeroAddress.selector);
        new TandaRiverVault(address(0), publisher, block.timestamp);

        vm.expectRevert(TandaRiverVault.ZeroAddress.selector);
        new TandaRiverVault(address(token), address(0), block.timestamp);

        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        new TandaRiverVault(FOUNDER, publisher, block.timestamp);

        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        new TandaRiverVault(address(token), FOUNDER, block.timestamp);

        // CT-04: Non-zero genesisTimestamp_ in the past MUST revert
        vm.expectRevert(TandaRiverVault.InvalidGenesisTimestamp.selector);
        new TandaRiverVault(address(token), publisher, 1);

        vm.expectRevert(TandaRiverVault.InvalidGenesisTimestamp.selector);
        new TandaRiverVault(address(token), publisher, block.timestamp - 1);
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
        assertEq(block.chainid, 480);
        assertEq(address(vault), 0x2e234DAe75C793f67A35089C9d99245E1C58470b);

        uint256 c0 = 382565502147000000;
        uint256 c1 = 102069751920000000;
        uint256 c2 = 405028718372000000;
        uint128 epochBudget = uint128(c0 + c1 + c2);

        vm.prank(publisher);
        vault.anchorEpoch(
            0,
            0x1d6d2f4c31f07a050c2f3007346ecdd94875deda56b521fe327e5cd15c6a6ab2,
            epochBudget
        );

        assertEq(vault.nextEpochId(), 1);
        assertEq(vault.totalCommittedUnclaimed(), epochBudget);

        bytes32[] memory proof0 = new bytes32[](2);
        proof0[0] = 0x2af6371c1eb117f9cc9b17be4489069e02205770d801e3ea9b07a0bb02248243;
        proof0[1] = 0x1f8d28baccdfca64d1b2cc459603873f59c43f10bdcc778a971a69f33efb7107;
        _verifyAndClaimEpoch0(
            0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b,
            c0,
            0x4f45f90dd4039fd3e42ed45ce616d52af3c2d9bb1cd82122d79d539662a19f5f,
            proof0
        );

        bytes32[] memory proof1 = new bytes32[](2);
        proof1[0] = 0x4f45f90dd4039fd3e42ed45ce616d52af3c2d9bb1cd82122d79d539662a19f5f;
        proof1[1] = 0x1f8d28baccdfca64d1b2cc459603873f59c43f10bdcc778a971a69f33efb7107;
        _verifyAndClaimEpoch0(
            0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F,
            c1,
            0x2af6371c1eb117f9cc9b17be4489069e02205770d801e3ea9b07a0bb02248243,
            proof1
        );

        bytes32[] memory proof2 = new bytes32[](1);
        proof2[0] = 0xb3d788f591ab97f336506269472949daeb8df25d2d1cf83a445ed2b633ae3acb;
        _verifyAndClaimEpoch0(
            0xF76b2c6eA85C30ef3562b471A1E33C8d57786D5F,
            c2,
            0x1f8d28baccdfca64d1b2cc459603873f59c43f10bdcc778a971a69f33efb7107,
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
        assertEq(vault.highestClaimedEpoch(alice), 1);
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

        // Regressing bitmap on a NEWER epoch (dropping B2 = 0x04 to 0x08 without B2 bit) reverts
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
        assertEq(vault.highestClaimedEpoch(alice), 4);
        assertEq(token.balanceOf(alice), 175e18);
    }

    function test_ct03_out_of_order_epoch2_then_epoch0_claim_succeeds() public {
        bytes32[] memory emptyProof = new bytes32[](0);

        // Epoch 0: alice unlocks B2 (0x04)
        bytes32 leaf0 = vault.computeLeaf(0, alice, 100e18, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(0, leaf0, 100e18);

        vm.warp(block.timestamp + 7 days);
        // Epoch 1: alice at B2 (0x04)
        bytes32 leaf1 = vault.computeLeaf(1, alice, 50e18, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(1, leaf1, 50e18);

        vm.warp(block.timestamp + 7 days);
        // Epoch 2: alice unlocks B3 (0x0C)
        bytes32 leaf2 = vault.computeLeaf(2, alice, 75e18, 0x0C);
        vm.prank(publisher);
        vault.anchorEpoch(2, leaf2, 75e18);

        // Claim Epoch 2 FIRST (0x0C), then Epoch 0 (0x04), then Epoch 1 (0x04) out of order!
        vm.prank(alice);
        vault.claimEpoch(2, 75e18, 0x0C, emptyProof);
        assertEq(vault.ascentBitmap(alice), 0x0C);
        assertEq(vault.highestClaimedEpoch(alice), 3);

        vm.prank(alice);
        vault.claimEpoch(0, 100e18, 0x04, emptyProof);
        assertEq(vault.ascentBitmap(alice), 0x0C);
        assertEq(vault.highestClaimedEpoch(alice), 3);

        vm.prank(alice);
        vault.claimEpoch(1, 50e18, 0x04, emptyProof);
        assertEq(vault.ascentBitmap(alice), 0x0C);
        assertEq(token.balanceOf(alice), 225e18);
        assertEq(vault.totalCommittedUnclaimed(), 0);
    }

    function test_ct04_post_pause_inter_epoch_7day_wall_clock_cadence() public {
        // Simulate 28-day Phase-1 shadow period before first on-chain anchor
        vm.warp(vault.genesisTimestamp() + 28 days);

        bytes32 leaf0 = vault.computeLeaf(0, alice, 100e18, 0);
        vm.prank(publisher);
        vault.anchorEpoch(0, leaf0, 100e18);

        uint256 anchored0 = vault.lastAnchoredAt();
        assertEq(anchored0, block.timestamp);

        // Attempting back-to-back Epoch 1 burst in the same block MUST revert until anchored0 + 7 days
        uint256 expectedEarliest1 = anchored0 + 7 days;
        vm.expectRevert(
            abi.encodeWithSelector(
                TandaRiverVault.EpochCadenceNotReached.selector,
                expectedEarliest1,
                block.timestamp
            )
        );
        vm.prank(publisher);
        vault.anchorEpoch(1, bytes32(uint256(2)), 100e18);

        // Even 7 days - 1 second after Epoch 0 still reverts
        vm.warp(anchored0 + 7 days - 1);
        vm.expectRevert(
            abi.encodeWithSelector(
                TandaRiverVault.EpochCadenceNotReached.selector,
                expectedEarliest1,
                block.timestamp
            )
        );
        vm.prank(publisher);
        vault.anchorEpoch(1, bytes32(uint256(2)), 100e18);

        // Exactly 7 days after Epoch 0 succeeds
        vm.warp(anchored0 + 7 days);
        vm.prank(publisher);
        vault.anchorEpoch(1, bytes32(uint256(2)), 100e18);
        assertEq(vault.nextEpochId(), 2);
    }

    function test_md01_cross_chain_and_cross_vault_replay_rejected_and_atomic_deploy() public {
        bytes32[] memory emptyProof = new bytes32[](0);
        bytes32 leaf480 = vault.computeLeaf(0, alice, 100e18, 0x04);

        vm.prank(publisher);
        vault.anchorEpoch(0, leaf480, 100e18);

        // Cross-chain replay (same vault address, different chainId) fails Merkle check
        vm.chainId(1);
        vm.prank(alice);
        vm.expectRevert(TandaRiverVault.InvalidMerkleProof.selector);
        vault.claimEpoch(0, 100e18, 0x04, emptyProof);

        // Restore chainId 480 -> succeeds on canonical vault
        vm.chainId(480);
        // Cross-vault replay (same chainId 480, sibling vault instance anchored with vault's root) fails
        DeployTandaRiver480 deployer = new DeployTandaRiver480();
        (, TandaRiverVault siblingVault,) = deployer.deployAtomic(polVault, publisher, block.timestamp);
        vm.prank(publisher);
        siblingVault.anchorEpoch(0, leaf480, 100e18);

        vm.prank(alice);
        vm.expectRevert(TandaRiverVault.InvalidMerkleProof.selector);
        siblingVault.claimEpoch(0, 100e18, 0x04, emptyProof);

        // Atomic deployer rejects zero polVault or Founder polVault/publisher
        vm.expectRevert(TandaRiverGenesisDeployer.InvalidVaultConfig.selector);
        deployer.deployAtomic(address(0), publisher, 0);

        vm.expectRevert(TandaRiverGenesisDeployer.InvalidVaultConfig.selector);
        deployer.deployAtomic(FOUNDER, publisher, 0);

        vm.expectRevert(TandaRiverGenesisDeployer.InvalidVaultConfig.selector);
        deployer.deployAtomic(polVault, FOUNDER, 0);

        // Original vault claim succeeds
        vm.prank(alice);
        vault.claimEpoch(0, 100e18, 0x04, emptyProof);
        assertEq(token.balanceOf(alice), 100e18);
    }

    function test_hi04_365_day_jubilee_recycle_expired_epoch() public {
        bytes32 leafA = vault.computeLeaf(0, alice, 60e18, 0);
        bytes32 leafB = vault.computeLeaf(0, bob, 40e18, 0);
        bytes32 root0 = leafA <= leafB
            ? keccak256(abi.encodePacked(leafA, leafB))
            : keccak256(abi.encodePacked(leafB, leafA));

        vm.prank(publisher);
        vault.anchorEpoch(0, root0, 100e18);

        // Unanchored epoch cannot be recycled
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVault.EpochNotAnchored.selector, 1));
        vault.recycleExpiredEpoch(1);

        // Alice claims 60e18; Bob's 40e18 remains unclaimed
        bytes32[] memory proofA = new bytes32[](1);
        proofA[0] = leafB;
        vm.prank(alice);
        vault.claimEpoch(0, 60e18, 0, proofA);
        assertEq(vault.totalCommittedUnclaimed(), 40e18);

        // Before 365 days, recycle reverts
        vm.warp(block.timestamp + 365 days - 1);
        vm.expectRevert(TandaRiverVault.ClaimWindowStillActive.selector);
        vault.recycleExpiredEpoch(0);

        // At 365 days, permissionless Jubilee recycles Bob's unclaimed 40e18 back to River
        vm.warp(block.timestamp + 1);
        vault.recycleExpiredEpoch(0);
        assertEq(vault.totalCommittedUnclaimed(), 0);
        assertEq(
            vault.maxAnchorableBudget(),
            ((32_340_000e18 - 60e18) * vault.MAX_EPOCH_DECAY_BPS()) / vault.BPS_DENOMINATOR()
        );

        // Repeating recycle reverts NothingToRecycle
        vm.expectRevert(TandaRiverVault.NothingToRecycle.selector);
        vault.recycleExpiredEpoch(0);

        // Bob can no longer claim from the expired recycled epoch
        bytes32[] memory proofB = new bytes32[](1);
        proofB[0] = leafA;
        vm.prank(bob);
        vm.expectRevert(abi.encodeWithSelector(TandaRiverVault.EpochCapExceeded.selector, 100e18, 60e18));
        vault.claimEpoch(0, 40e18, 0, proofB);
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

        // CT-03: Claim Epoch 2 (0x0C) BEFORE older unclaimed Epoch 0 (0x04) — out-of-order claim succeeds!
        vm.prank(alice);
        vault.claimEpoch(2, b2, 0x0C, emptyProof);

        vm.prank(alice);
        vault.claimEpoch(0, b0, 0x04, emptyProof);

        assertEq(vault.ascentBitmap(alice), 0x0C);
        assertEq(vault.totalCommittedUnclaimed(), 0);
        assertEq(token.balanceOf(alice), uint256(b0) + uint256(b1) + uint256(b2));
        assertEq(token.balanceOf(address(vault)) + token.balanceOf(alice), 32_340_000e18);
    }
}
