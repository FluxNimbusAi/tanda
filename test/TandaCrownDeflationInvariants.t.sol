// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaToken} from "../contracts/TandaToken.sol";
import {TandaRiverVault} from "../contracts/TandaRiverVault.sol";

contract TandaCrownDeflationInvariantsTest is Test {
    address constant FOUNDER = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;

    address publisher = makeAddr("epochPublisher");
    address polVault = makeAddr("polVault");
    address alice = makeAddr("pohHumanAlice");
    address bob = makeAddr("dormantBob");
    address sovereignBurner = makeAddr("sovereignR7Burner");

    TandaToken token;
    TandaRiverVault vault;

    function setUp() public {
        vm.chainId(480);
        vm.warp(1_796_700_000);
        address predictedVault = vm.computeCreateAddress(address(this), vm.getNonce(address(this)) + 1);
        token = new TandaToken(predictedVault, polVault);
        vault = new TandaRiverVault(address(token), publisher, block.timestamp);
        assertEq(address(vault), predictedVault);
    }

    function testFuzz_crown_deflationary_burn_permanently_reduces_totalSupply(
        uint16 bps0,
        uint16 bps1,
        uint16 burnShareBps
    ) public {
        uint256 r0 = bound(uint256(bps0), 1, vault.MAX_EPOCH_DECAY_BPS());
        uint256 r1 = bound(uint256(bps1), 1, vault.MAX_EPOCH_DECAY_BPS());
        uint256 burnBps = bound(uint256(burnShareBps), 1, 10_000);
        bytes32[] memory emptyProof = new bytes32[](0);

        uint128 b0 = uint128((token.balanceOf(address(vault)) * r0) / vault.BPS_DENOMINATOR());
        bytes32 leaf0 = vault.computeLeaf(0, alice, b0, 0x04);
        vm.prank(publisher);
        vault.anchorEpoch(0, leaf0, b0);
        vm.prank(alice);
        vault.claimEpoch(0, b0, 0x04, emptyProof);

        vm.warp(block.timestamp + 7 days);
        uint256 unalloc1 = token.balanceOf(address(vault)) - vault.totalCommittedUnclaimed();
        uint128 b1 = uint128((unalloc1 * r1) / vault.BPS_DENOMINATOR());
        bytes32 leaf1 = vault.computeLeaf(1, alice, b1, 0x0C);
        vm.prank(publisher);
        vault.anchorEpoch(1, leaf1, b1);
        vm.prank(alice);
        vault.claimEpoch(1, b1, 0x0C, emptyProof);

        uint256 claimedTotal = uint256(b0) + uint256(b1);
        uint256 burnAmt = (claimedTotal * burnBps) / 10_000;
        if (burnAmt == 0) burnAmt = 1;

        vm.prank(alice);
        token.transfer(sovereignBurner, burnAmt);
        vm.prank(sovereignBurner);
        token.burn(burnAmt);

        assertEq(token.totalSupply(), token.TOTAL_GENESIS() - burnAmt);
        assertLt(token.totalSupply(), 33_000_000e18);
        assertEq(token.balanceOf(FOUNDER), 0);

        vm.prank(FOUNDER);
        vm.expectRevert(TandaRiverVault.FounderExcluded.selector);
        vault.claimEpoch(0, b0, 0x04, emptyProof);

        (bool tokenHasMint,) = address(token).staticcall(abi.encodeWithSignature("mint(address,uint256)", alice, 1e18));
        (bool vaultHasMint,) = address(vault).staticcall(abi.encodeWithSignature("mint(address,uint256)", alice, 1e18));
        assertFalse(tokenHasMint);
        assertFalse(vaultHasMint);
    }

    function test_crown_five_bucket_conservation_across_jubilee_365d_recycle_and_burn() public {
        uint256 aliceUnits = 60e18;
        uint256 bobUnits = 40e18;
        uint256 burnUnits = 15e18;

        bytes32 leafA = vault.computeLeaf(0, alice, aliceUnits, 0x04);
        bytes32 leafB = vault.computeLeaf(0, bob, bobUnits, 0);
        bytes32 root0 = leafA < leafB
            ? keccak256(abi.encodePacked(leafA, leafB))
            : keccak256(abi.encodePacked(leafB, leafA));

        vm.prank(publisher);
        vault.anchorEpoch(0, root0, 100e18);

        bytes32[] memory proofA = new bytes32[](1);
        proofA[0] = leafB;
        vm.prank(alice);
        vault.claimEpoch(0, aliceUnits, 0x04, proofA);

        vm.prank(alice);
        token.burn(burnUnits);

        vm.warp(block.timestamp + 365 days);
        vault.recycleExpiredEpoch(0);

        uint256 unallocated = token.balanceOf(address(vault)) - vault.totalCommittedUnclaimed();
        uint256 fiveBuckets = unallocated
            + vault.totalCommittedUnclaimed()
            + token.balanceOf(polVault)
            + token.balanceOf(alice)
            + burnUnits;

        assertEq(vault.totalCommittedUnclaimed(), 0);
        assertEq(unallocated, 32_340_000e18 - aliceUnits);
        assertEq(fiveBuckets, 33_000_000e18);
        assertEq(token.totalSupply(), 33_000_000e18 - burnUnits);
    }
}
