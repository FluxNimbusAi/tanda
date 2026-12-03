// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice Mock ERC-20 (USDC 6-decimal shape), same pattern as MainlineRefundBranchOrder.
contract MockTokenEngine84 {
    string public name = "Mock USDC";
    string public symbol = "mUSDC";
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "insufficient");
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        require(balanceOf[from] >= amount, "insufficient");
        require(allowance[from][msg.sender] >= amount, "allowance");
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        allowance[from][msg.sender] -= amount;
        return true;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }
}

/// @notice ENGINE-84 (t_e566b67f): post-refund settlement-state guards on MAINLINE V2.
///         Lineage census on main (ca8d0ff5c): the refunded disjunct (`|| s.refunded`) was only
///         ever pinned for confirmSettlement / executeSettlement (MainlineRefundBranchOrder)
///         and rotateSeatWallet (P13SplitLockCoverage arm7). Unpinned legs closed here:
///           R1  claimSettlement after refund    -> NotYetClaimable (L447 settledAt==0 leg;
///               for a refunded settlement this branch is the ONLY reachable terminal answer,
///               and it precedes the seat-membership check, so even non-seat callers get it).
///           R1b claimablePayout after refund    -> 0 for every expected seat (view zeroing).
///           R2  double refund                   -> AlreadySettled via the `s.refunded`
///               disjunct at L476 EVEN after MAX_HOLD matures again — the disjunct is what
///               short-circuits the L478 window require; without it the second refund would
///               reach the transfer leg. Idempotence gate ordering is client-decodable law.
///           R3  MIXED drain LATCH-2             -> one executed-fully-claimed settlement +
///               one refunded settlement together lift settlementInitiated (each drain class
///               was previously pinned only against its own kind: SeatGateLatch h2 execute-
///               drain, h4 refund-drain; the cross-kind fold through _allSettlementsDrained
///               was unpinned). Roster reopens (addSeat), a fresh round initiates, masks stay
///               frozen snapshots (late seat never retro-joins the refunded settlement).
contract Engine84PostRefundClaimTest is Test {
    MockTokenEngine84 token;
    TandaBillV2 impl;
    TandaBillFactory factory;

    address owner = address(0xA11CE);
    address alice = address(0xB0B);
    address bob   = address(0xBEEF);
    address dan   = address(0xD401);

    function setUp() public {
        token   = new MockTokenEngine84();
        impl    = new TandaBillV2();
        factory = new TandaBillFactory(address(impl), address(0), address(0));
        token.mint(owner, 1_000_000e6);
        token.mint(alice, 1_000_000e6);
        token.mint(bob,   1_000_000e6);
    }

    function _seats3() internal view returns (address[] memory s) {
        s = new address[](3);
        s[0] = owner;
        s[1] = alice;
        s[2] = bob;
    }

    /// @notice 3-seat bill with expense funded and settlement 0 initiated.
    function _initiatedBill(uint256 amount) internal returns (TandaBillV2 bill) {
        vm.prank(owner);
        bill = TandaBillV2(payable(factory.createBill(IERC20(address(token)), _seats3())));
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    /// @notice Initiate, one partial confirm (keeps fullyConfirmedAt == 0, so refund is the
    ///         ONLY terminal exit), mature MAX_HOLD, refund via owner.
    function _refundedBill(uint256 amount) internal returns (TandaBillV2 bill) {
        bill = _initiatedBill(amount);
        vm.prank(alice);
        bill.confirmSettlement(0);          // partial mask; never fully confirms
        vm.warp(block.timestamp + 72 hours); // MAX_HOLD matures
        vm.prank(owner);
        bill.refundSettlement(0);
    }

    // ─── R1: claim zeroing after refund ───────────────────────────────────

    function test_r1_claim_afterRefund_notYetClaimable_forEveryCaller() public {
        TandaBillV2 bill = _refundedBill(600e6);
        // refund itself: shares never left escrow -> owner got the full total back
        assertEq(token.balanceOf(owner), 1_000_000e6 - 600e6 + 600e6, "refund returned total");
        assertEq(bill.escrowBalance(), 0, "escrow zeroed by refund");

        // expected seats: NotYetClaimable (settledAt==0 leg) — NOT PayoutAlreadyClaimed,
        // NOT NotAnExpectedSeat: the terminal answer for a refunded round is one branch earlier.
        vm.expectRevert(TandaBillV2.NotYetClaimable.selector);
        vm.prank(alice);
        bill.claimSettlement(0);
        vm.expectRevert(TandaBillV2.NotYetClaimable.selector);
        vm.prank(bob);
        bill.claimSettlement(0);

        // owner-as-seat0 too, and a NON-seat caller: guard order pins NotYetClaimable
        // BEFORE seat membership, so refunded state answers uniformly.
        vm.expectRevert(TandaBillV2.NotYetClaimable.selector);
        vm.prank(owner);
        bill.claimSettlement(0);
        vm.expectRevert(TandaBillV2.NotYetClaimable.selector);
        vm.prank(dan);
        bill.claimSettlement(0);

        // out-of-bounds id on a refunded-history bill still classifies as unknown
        vm.expectRevert(TandaBillV2.SettlementNotFound.selector);
        vm.prank(alice);
        bill.claimSettlement(99);
    }

    function test_r1b_claimablePayout_afterRefund_isZero_forAllExpectedSeats() public {
        TandaBillV2 bill = _refundedBill(600e6);
        // even a seat that CONFIRMED before the refund (alice holds bit 1 of confirmedMask)
        assertEq(bill.claimablePayout(0, owner),  0, "seat0 nothing claimable post-refund");
        assertEq(bill.claimablePayout(0, alice),  0, "confirmed seat still zero post-refund");
        assertEq(bill.claimablePayout(0, bob),    0, "seat2 zero");
        assertEq(bill.claimablePayout(0, dan),    0, "non-seat zero");
    }

    // ─── R2: refund idempotence — the s.refunded disjunct short-circuits ──

    function test_r2_doubleRefund_alreadySettled_beatsWindowRequire() public {
        TandaBillV2 bill = _refundedBill(600e6);
        // MAX_HOLD matures AGAIN so the L478 require (fullyConfirmedAt==0 && window past)
        // would PASS on its own — AlreadySettled must fire first via `|| s.refunded`.
        vm.warp(block.timestamp + 72 hours);
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(owner);
        bill.refundSettlement(0);
        // and the refund is NOT a second payment: owner holds exactly one restore
        assertEq(token.balanceOf(owner), 1_000_000e6, "no double-restore");
        assertEq(bill.escrowBalance(), 0, "escrow untouched by the denied second refund");
    }

    function test_r2b_thirdParty_refund_afterRefund_notOwnerFirst() public {
        TandaBillV2 bill = _refundedBill(600e6);
        // owner gate precedes state guards even in the refunded post-state
        vm.expectRevert(TandaBillV2.NotOwner.selector);
        vm.prank(alice);
        bill.refundSettlement(0);
    }

    // ─── R3: mixed drain — executed-drained + refunded together lift LATCH-2 ──

    function test_r3_mixedDrain_liftsLatch_reopensRoster_startsCleanRound() public {
        // Round 1 (s0): execute + fully claim -> drained by execution path
        TandaBillV2 bill = _initiatedBill(300e6);
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.prank(bob);   bill.confirmSettlement(0);   // fullyConfirmedAt arms
        vm.warp(block.timestamp + 1 hours + 1);       // SETTLEMENT_WINDOW elapses
        bill.executeSettlement(0);
        vm.prank(owner); bill.claimSettlement(0);
        vm.prank(alice); bill.claimSettlement(0);
        vm.prank(bob);   bill.claimSettlement(0);     // s0 fully drained (claimedMask==0b111)

        // Round 2 (s1): initiate, ONE confirm, refund via MAX_HOLD -> drained by refund path
        vm.startPrank(owner);
        bill.addExpense(200e6);
        token.approve(address(bill), 200e6);
        bill.fundEscrow(200e6);
        bill.initiateSettlement();                    // settlementId 1
        vm.stopPrank();
        vm.prank(alice);
        bill.confirmSettlement(1);                    // partial -> refundable
        assertTrue(bill.settlementInitiated(), "latch armed while s1 pending");
        // addSeat frozen while ANY non-drained settlement is live (h1 law, now cross-kind)
        vm.expectRevert(TandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner);
        bill.addSeat(dan);
        vm.warp(block.timestamp + 72 hours);
        vm.prank(owner);
        bill.refundSettlement(1);                     // s1 refunded -> MIXED drain fold

        // _allSettlementsDrained: s0 executed+claimed AND s1 refunded => both terminal => lift
        assertFalse(bill.settlementInitiated(), "mixed drain lifts LATCH-2");

        // roster reopens; late seat does NOT retro-join the refunded snapshot
        vm.prank(owner);
        bill.addSeat(dan);
        assertEq(bill.activeSeatCount(), 4, "dan joined post-drain");
        assertEq(bill.claimablePayout(1, dan), 0, "refunded round pays nobody, ever");
        vm.expectRevert(TandaBillV2.NotYetClaimable.selector);
        vm.prank(dan);
        bill.claimSettlement(1);                      // not a member, but terminal answer first

        // Round 3 (s2): fresh expectedMask covers all four active seats
        vm.startPrank(owner);
        bill.addExpense(100e6);
        token.approve(address(bill), 100e6);
        bill.fundEscrow(100e6);
        bill.initiateSettlement();                    // settlementId 2
        vm.stopPrank();
        (uint256 total2, , , uint256 expected2, , uint256 claimed2, , bool refunded2) =
            bill.settlements(2);
        assertEq(total2, 100e6, "s2 carries fresh expense");
        assertEq(expected2, 0xF, "s2 mask = 4 active seats (dense at initiation)");
        assertEq(claimed2, 0, "fresh round unclaimed");
        assertFalse(refunded2, "s2 not refunded");
        // s0 keeps executed-claimed history, s1 keeps refunded history — views disambiguate
        assertEq(bill.claimablePayout(0, owner), 0, "s0 fully claimed");
        assertEq(bill.claimablePayout(1, owner), 0, "s1 refunded zero");
        // committed funds leave escrowBalance at initiate (uncommitted-escrow semantics);
        // the live round's money is physically in the contract until execute/claim drains it
        assertEq(token.balanceOf(address(bill)), 100e6, "contract holds the live round");
        assertEq(bill.escrowBalance(), 0, "s2 committed -> uncommitted escrow zero");
    }
}
