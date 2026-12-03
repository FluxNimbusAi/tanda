// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2 as FastBill} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice H2 (qwen4-max post-code audit @459aa500, #263 BLOCK): an outbound settlement payout
///         that exceeds the recipient's own funding (co-pay / owner-fronted split) used to
///         leave the residual in `pulled` -> sum(pulled) > token.balanceOf(clone) permanently ->
///         refundExpired() bricked via the LedgerDesync equality check for the bill's whole life.
///         Fix = settled-outflow tracking in _settlePulled (draw recipient-first, then pooled
///         payers) so the A8/SC9 custody equality stays true on every honest transition.
///         These goldens REVERT on the pre-fix contract and PASS post-fix.
///         Factory-lineage law (tanda-forge-test-lineage): clone via factory.createBill, never
///         raw new+initialize (the test contract would become the forwarder anchor / router).

contract MockToken6 {
    string public name = "Mock USDC";
    string public symbol = "mUSDC";
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function mint(address to, uint256 a) external { balanceOf[to] += a; }
    function transfer(address to, uint256 a) external returns (bool) {
        require(balanceOf[msg.sender] >= a, "insufficient");
        balanceOf[msg.sender] -= a; balanceOf[to] += a; return true;
    }
    function transferFrom(address f, address t, uint256 a) external returns (bool) {
        require(balanceOf[f] >= a, "insufficient");
        require(allowance[f][msg.sender] >= a, "allowance");
        balanceOf[f] -= a; balanceOf[t] += a; allowance[f][msg.sender] -= a; return true;
    }
    function approve(address sp, uint256 a) external returns (bool) { allowance[msg.sender][sp] = a; return true; }
}

// ─── TandaBillV2 (PULL-claim): unfunded seat claims -> owner residual still rescuable ───
contract H2PullClaimTest is Test {
    TandaBillFactory factory;
    MockToken6 token;
    address owner = address(0xA11CE);
    address alice = address(0xB0B);
    address bob   = address(0xCA5);

    function setUp() public {
        factory = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        token = new MockToken6();
        token.mint(owner, 300e6);
    }
    function _seats() internal view returns (address[] memory s) {
        s = new address[](3); s[0] = owner; s[1] = alice; s[2] = bob;
    }

    function test_h2_rescue_survives_unfunded_seat_claim() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(token)), _seats())));
        vm.startPrank(owner);
        token.approve(address(bill), 300e6);
        bill.addExpense(300e6);
        bill.fundEscrow(300e6);            // pulled[owner]=300e6, balance=300e6
        bill.initiateSettlement();         // 3 seats -> 100e6 each
        vm.stopPrank();
        // all seats confirm (owner, alice, bob)
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.prank(bob);   bill.confirmSettlement(0);

        vm.warp(block.timestamp + 73 hours);   // past expiresAt (t+72h) AND SETTLEMENT_WINDOW (1h)
        vm.prank(owner); bill.executeSettlement(0);   // claims open, no transfers

        // alice claims a payout she never funded -> PRE-FIX this left pulled[owner] stale (300e6)
        vm.prank(alice); bill.claimSettlement(0);
        uint256 bal = token.balanceOf(address(bill));
        assertEq(bal, 200e6, "escrow after alice claim");
        // sum(pulled) must equal balance (H2 fix). owner's accumulator absorbed alice's 100e6.
        assertEq(bill.pulled(owner), 200e6, "H2: owner pulled tracks true residual");

        // PRE-FIX refundExpired REVERTS (LedgerDesync: sum 300 != bal 200). POST-FIX succeeds.
        uint256 before = token.balanceOf(owner);
        vm.prank(owner); bill.refundExpired();       // must NOT revert
        assertEq(token.balanceOf(owner) - before, 200e6, "owner residual returned");
        assertEq(token.balanceOf(address(bill)), 0, "escrow fully drained, no life-brick");

        // M1 parity + LATCH-2: settlement 0 executed with bob's share UNclaimed
        // (claimedMask < expectedMask), so _allSettlementsDrained() is true ONLY via the
        // refunded marking the rescue applies in the same pass. The latch clearing below
        // mechanically proves both halves of the M1 fold.
        (, , , , , , , bool ref0) = bill.settlements(0);
        assertTrue(ref0, "M1: swept settlement marked refunded by the rescue");
        assertFalse(bill.settlementInitiated(), "M1/LATCH-2: rescue reopens the bill");
        // and the reopen is real: a full second ritual runs with zero revert.
        vm.prank(owner); bill.addExpense(60e6);
        vm.startPrank(owner);
        token.approve(address(bill), 60e6);
        bill.fundEscrow(60e6);
        bill.initiateSettlement();
        vm.stopPrank();
        assertTrue(bill.settlementInitiated(), "ritual 2 initiates clean post-rescue");
    }
}

// ─── FastTandaBillV2 (PUSH-in-execute): funder over-escrow -> residual still rescuable ───
contract H2PushTest is Test {
    TandaBillFactory factory;
    MockToken6 token;
    address owner = address(0xA11CE);
    address alice = address(0xB0B);

    function setUp() public {
        factory = new TandaBillFactory(address(new FastBill()), address(0), address(0));
        token = new MockToken6();
        token.mint(owner, 300e6);
    }
    function _seats() internal view returns (address[] memory s) {
        s = new address[](2); s[0] = owner; s[1] = alice;
    }

    function test_h2_rescue_survives_push_copay_residual() public {
        vm.prank(owner);
        FastBill bill = FastBill(factory.createBill(IERC20(address(token)), _seats()));
        vm.startPrank(owner);
        token.approve(address(bill), 300e6);
        bill.addExpense(200e6);            // settlement distributes 200e6
        bill.fundEscrow(300e6);            // pulled[owner]=300e6, 100e6 left unreserved
        bill.initiateSettlement();         // 2 seats -> 100e6 each; 100e6 residual stays
        vm.stopPrank();
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);

        vm.warp(block.timestamp + 73 hours);
        // FAST push: executeSettlement sends BOTH seats their 100e6 now.
        vm.prank(owner); bill.executeSettlement(0);
        uint256 bal = token.balanceOf(address(bill));
        assertEq(bal, 100e6, "escrow residual after push");
        // PRE-FIX: alice's 100e6 left pulled[owner] stale (200e6) while balance=100e6.
        assertEq(bill.pulled(owner), 100e6, "H2: owner pulled tracks true residual");

        // PRE-FIX refundExpired REVERTS (LedgerDesync 200!=100). POST-FIX succeeds.
        uint256 before = token.balanceOf(owner);
        vm.prank(owner); bill.refundExpired();
        assertEq(token.balanceOf(owner) - before, 100e6, "owner residual returned");
        assertEq(token.balanceOf(address(bill)), 0, "escrow fully drained, no life-brick");

        // #264 fold, Fast twin: the push in executeSettlement already drained the round and
        // cleared the per-round latch (execute tail); the rescue tail's ported reopen line
        // keeps that law true for rounds turned terminal by the M1 marking itself. Either
        // way the bill is recurring, every old-round replay is sealed, nothing double-spends.
        assertFalse(bill.settlementInitiated(), "LATCH-2 fold: Fast bill open post-rescue");
        (, , , , , , bool refunded0) = bill.settlements(0);
        assertTrue(refunded0, "M1: executed round marked refunded by the sweep");
        vm.expectRevert(FastBill.AlreadySettled.selector);
        vm.prank(owner); bill.executeSettlement(0);  // replay against future escrow: sealed
        vm.expectRevert(FastBill.AlreadySettled.selector);
        vm.prank(owner); bill.refundSettlement(0);   // no double restore
        vm.prank(owner); bill.addExpense(60e6);      // reopen is real: round 2 lands clean
        vm.startPrank(owner);
        token.approve(address(bill), 60e6);
        bill.fundEscrow(60e6);
        bill.initiateSettlement();
        vm.stopPrank();
        assertTrue(bill.settlementInitiated(), "ritual 2 initiates post-rescue (Fast twin)");
    }
}
