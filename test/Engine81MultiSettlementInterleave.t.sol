// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice ENGINE-81 (card t_11477384): multi-settlement INTERLEAVED lifecycle goldens for
///         the V2 mainline. Prior suites (SeatGateLatchGolden BS-3.2, P13SplitLockCoverage)
///         only ever exercise ROUND-THEN-REOPEN (one settlement terminal before the next
///         exists). This suite pins the regime where settlement 1 (or 2) is initiated while
///         earlier settlements are still live, because initiateSettlement() carries NO
///         settlementInitiated gate and _allSettlementsDrained() spans history:
///           A. unsettled-only accounting: e-settled legs never double-count across rounds;
///           B. mask independence: confirm/execute/claim state never leaks between ids;
///           C. LATCH-2 stays armed until EVERY live settlement is terminal AND drained;
///           D. refund eligibility keys on each settlement's OWN initiatedAt (asymmetry);
///           E. the rotation gate scopes ONLY to settlements[last] (V2:267) - an executed
///              older settlement cannot close rotation while a fresh last one is open, and
///              conversely a stranded unclaimed share in settlement 0 gets its rotation
///              re-opened by initiating settlement 2. Behavior PINNED AS-IS; whether the
///              mid-life closure is a defect or ratified scope is a Flux hold-vs-fix call
///              (same shape as ENGINE-71 A/B). No verdict implied by these goldens.
///         Self-contained mock + factory lineage (golden-lane pattern, Ugly2SeatGateGolden).

contract Engine81MockToken {
    string public name = "Mock USDC";
    string public symbol = "mUSDC";
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function mint(address to, uint256 amount) external { balanceOf[to] += amount; }
    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "insufficient");
        balanceOf[msg.sender] -= amount; balanceOf[to] += amount; return true;
    }
    function transferFrom(address f, address t, uint256 amount) external returns (bool) {
        require(balanceOf[f] >= amount && allowance[f][msg.sender] >= amount, "no");
        balanceOf[f] -= amount; balanceOf[t] += amount; allowance[f][msg.sender] -= amount;
        return true;
    }
    function approve(address sp, uint256 a) external returns (bool) {
        allowance[msg.sender][sp] = a; return true;
    }
}

contract Engine81MultiSettlementInterleaveTest is Test {
    TandaBillFactory factory;
    Engine81MockToken token;
    address owner = address(0xA11CE);   // seat 0
    address alice = address(0xB0B);     // seat 1
    address alice2 = address(0xD1CE);   // rotation target (fresh)

    function setUp() public {
        factory = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        token = new Engine81MockToken();
    }

    function _bill2() internal returns (TandaBillV2 bill) {
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = alice;
        vm.prank(owner);
        bill = TandaBillV2(payable(factory.createBill(IERC20(address(token)), s)));
    }

    /// @dev owner fronts expense, funds escrow exactly, initiates one settlement.
    function _initiate(TandaBillV2 bill, uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.mint(owner, amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _confirmBoth(TandaBillV2 bill, uint256 sid) internal {
        vm.prank(owner); bill.confirmSettlement(sid);
        vm.prank(alice); bill.confirmSettlement(sid);
    }

    // Per-field getters: 8-slot tuple destructures stack-overflow the test fn on 0.8.38
    // without via-IR; each helper gets its own frame (single destructure, one survivor).
    function _total(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (v, , , , , , , ) = b.settlements(i); }
    function _expectedMask(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , v, , , , ) = b.settlements(i); }
    function _confirmedMask(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , , v, , , ) = b.settlements(i); }
    function _claimedMask(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , , , v, , ) = b.settlements(i); }
    function _refunded(TandaBillV2 b, uint256 i) internal view returns (bool v) { (, , , , , , , v) = b.settlements(i); }
    function _fullyConfirmed(TandaBillV2 b, uint256 i) internal view returns (bool ok) { (, , , , , , uint64 fc, ) = b.settlements(i); ok = fc != 0; }

    function _executeAfterWindow(TandaBillV2 bill, uint256 sid) internal {
        vm.warp(block.timestamp + bill.SETTLEMENT_WINDOW());
        bill.executeSettlement(sid);
    }

    // ─── A. interleaved initiate accounts UNSETTLED legs only ───────────────
    function test_e81_interleaved_initiate_accounts_unsettled_only() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601); // e0 settles into s0
        _initiate(bill, 400); // s1 while s0 still live
        assertEq(_total(bill, 0), 601, "s0 total = e0 only");
        assertEq(_total(bill, 1), 400, "s1 total = e1 only - settled e0 not double-counted");
        assertEq(_expectedMask(bill, 0), 0x3, "s0 expectedMask");
        assertEq(_expectedMask(bill, 1), 0x3, "s1 snapshot identical roster (frozen)");
        assertEq(bill.escrowBalance(), 0, "both rounds reserved");
    }

    // ─── B. confirm state never leaks across settlement ids ─────────────────
    function test_e81_confirm_masks_independent_across_settlements() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);
        _initiate(bill, 400);
        _confirmBoth(bill, 0);
        assertEq(_confirmedMask(bill, 0), 0x3, "s0 fully confirmed");
        assertTrue(_fullyConfirmed(bill, 0), "s0 window armed");
        assertEq(_confirmedMask(bill, 1), 0, "s1 untouched by s0 confirmations");
        assertFalse(_fullyConfirmed(bill, 1), "s1 window NOT armed");
        assertEq(_expectedMask(bill, 1), 0x3, "s1 mask live");
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotAwaitingConfirmations.selector));
        vm.prank(alice); bill.confirmSettlement(0); // V2:388 fullyConfirmedAt gate precedes bit check
        vm.prank(alice); bill.confirmSettlement(1); // s1 still accepts fresh confirms
        assertEq(_confirmedMask(bill, 1), 0x2, "s1 partial mask");
        assertFalse(_fullyConfirmed(bill, 1), "partial confirm arms nothing");
    }

    // ─── B2. claim legs interleave: id-gated, never cross-redeemable ────────
    function test_e81_claim_legs_id_gated() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);
        _confirmBoth(bill, 0);
        _executeAfterWindow(bill, 0);
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.SettlementNotFound.selector));
        vm.prank(alice); bill.claimSettlement(1); // id does not exist yet
        _initiate(bill, 400);                     // s1 born AFTER s0 executed
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotYetClaimable.selector));
        vm.prank(alice); bill.claimSettlement(1); // fresh s1 pending, s0 claimable
        vm.prank(alice); bill.claimSettlement(0);
        assertEq(token.balanceOf(alice), 300, "s0 alice share (601: 301/300 remainder head)");
        assertEq(_claimedMask(bill, 0), 0x2, "s0 claim bit");
        assertEq(_claimedMask(bill, 1), 0, "s1 claim bit untouched");
    }

    // ─── C. LATCH-2: freeze lifts only when EVERY live settlement drained ───
    function test_e81_latch_stays_armed_until_all_drained() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);          // s0
        _initiate(bill, 400);          // s1 interleaved
        _confirmBoth(bill, 0);
        _executeAfterWindow(bill, 0);
        vm.prank(owner); bill.claimSettlement(0);
        vm.prank(alice); bill.claimSettlement(0); // s0 fully drained
        assertTrue(bill.settlementInitiated(), "latch armed: s1 still live");
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.SettlementInitiatedAlready.selector));
        vm.prank(owner); bill.addSeat(address(0xF00D));
        _confirmBoth(bill, 1);
        _executeAfterWindow(bill, 1);
        vm.prank(owner); bill.claimSettlement(1);
        vm.prank(alice); bill.claimSettlement(1); // s1 drained -> all terminal
        assertFalse(bill.settlementInitiated(), "LATCH-2 released after LAST drain");
        vm.prank(owner); bill.addSeat(address(0xF00D)); // roster reopens for next ritual
    }

    // ─── D. refund keys on each settlement's own initiatedAt ────────────────
    function test_e81_refund_initiatedAt_asymmetry() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);                       // s0 at t=1
        vm.warp(block.timestamp + 48 hours);
        _initiate(bill, 400);                       // s1 at t=48h+1
        vm.warp(block.timestamp + 24 hours);        // t=72h+1
        assertTrue(block.timestamp >= 1 + bill.MAX_HOLD(), "s0 hold matured");
        vm.prank(owner); bill.refundSettlement(0);  // s0 refundable
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.RefundNotAvailable.selector));
        vm.prank(owner); bill.refundSettlement(1);  // s1 hold matures 72h LATER
        assertEq(token.balanceOf(owner), 601, "owner refunded s0 total");
        assertTrue(bill.settlementInitiated(), "latch armed: s1 pending unrefunded");
        assertTrue(_refunded(bill, 0), "s0 refunded flag");
        vm.warp(block.timestamp + 48 hours);        // t=120h+1 >= s1.initiatedAt+72h
        vm.prank(owner); bill.refundSettlement(1);  // all-terminal drained -> latch lifts
        assertFalse(bill.settlementInitiated(), "refund-leg LATCH-2 across both ids");
        assertEq(token.balanceOf(owner), 1001, "both refunds conserved to funder");
    }

    // ─── E1. rotation gate = LAST settlement only (executed s0 can't close) ─
    function test_e81_rotation_scopes_last_settlement_only() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);
        _confirmBoth(bill, 0);
        _executeAfterWindow(bill, 0);        // s0 executed, unclaimed shares live
        // last settlement == s0 (settledAt != 0): rotation closed (P13 arm6 shape, multi ctx)
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.SeatRotationClosed.selector));
        vm.prank(alice); bill.rotateSeatWallet(1, alice2);
        _initiate(bill, 400);                // s1 becomes LAST and is pre-confirm...
        vm.prank(alice); bill.rotateSeatWallet(1, alice2); // ...so rotation re-opens,
        // pinning the gate reads ONLY settlements[length-1] (V2:267), never history.
        (address w0, , ) = bill.seats(1); // Seat getter: (wallet, joinedAt, active)
        assertEq(w0, alice2, "seat 1 wallet rotated mid-livesettlement0");
        vm.prank(alice2); bill.claimSettlement(0); // seat-indexed: rotated wallet collects OLD round
        assertEq(token.balanceOf(alice2), 300, "s0 share follows the seat, not the old wallet");
        assertEq(token.balanceOf(alice), 0, "old wallet drained of claim rights");
    }

    // ─── E2. stranded-seat repro: last-executed closure, reopened by s2 ─────
    function test_e81_stranded_seat_reopens_via_new_settlement() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);
        _confirmBoth(bill, 0);
        _executeAfterWindow(bill, 0);        // s0 executed; alice never claims (stranded share)
        _initiate(bill, 400);
        _confirmBoth(bill, 1);
        _executeAfterWindow(bill, 1);        // s1 now last AND executed
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.SeatRotationClosed.selector));
        vm.prank(alice); bill.rotateSeatWallet(1, alice2); // s0 share stranded: closure spans rounds
        _initiate(bill, 99);                 // a fresh open s2 re-arms rotation eligibility
        vm.prank(alice); bill.rotateSeatWallet(1, alice2);
        vm.prank(alice2); bill.claimSettlement(0);
        vm.prank(alice2); bill.claimSettlement(1);
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotYetClaimable.selector));
        vm.prank(alice2); bill.claimSettlement(2); // s2 pending confirms
        assertEq(token.balanceOf(alice2), 500, "300 + 200 legacy shares recovered by new wallet");
        assertEq(token.balanceOf(alice), 0, "old wallet holds nothing");
        uint256 held = token.balanceOf(owner) + token.balanceOf(alice2) + token.balanceOf(address(bill));
        // RED-PROOF CAPTURE (measured): pre-seed pinned 1101 -> FAIL "1100 != 1101".
        // Invariant inputs minted = 601+400+99 = 1100; contract conserves EXACTLY
        // (500 out to alice2 + 600 retained for unclaimed owner legs + s2). The
        // pre-seed constant was an author addition error, not a contract leak.
        assertEq(held, 1100, "conservation across three rounds incl. s2 escrow");
    }

    // ─── G1. CARD GOLDEN-1 LITERAL: two-bill interleave, cross-bill isolation ─────
    /// @dev createBill A -> initiate A (mask 0b11) -> createBill B -> fully confirm B
    ///      -> execute B -> confirm ONE leg of A -> [RED: execute A must REVERT
    ///      NotFullyConfirmed - B's lifecycle never bleeds into A's gates] -> full
    ///      confirm A -> execute A. Per-settlementId AND per-bill state isolation.
    function test_e81_two_bill_interleave_isolation() public {
        TandaBillV2 A = _bill2();
        _initiate(A, 601);                       // A.s0 at t=1, expectedMask 0b11
        TandaBillV2 B = _bill2();                // fresh bill, same roster + factory
        _initiate(B, 402);                       // B.s0 [201,201]

        _confirmBoth(B, 0);                      // fully confirm B at t=1
        vm.warp(block.timestamp + bill_window(B)); // +1h -> t=3601
        B.executeSettlement(0);                  // execute B (permissionless)
        vm.prank(owner); B.claimSettlement(0);   // one B leg claimed (201)

        // Cross-bill isolation: every B op above left A untouched.
        assertEq(_confirmedMask(A, 0), 0, "A.s0 conf untouched by B confirms");
        assertEq(_claimedMask(A, 0), 0, "A.s0 claim untouched by B claim");
        assertFalse(_fullyConfirmed(A, 0), "A.s0 window NOT armed by B full-confirm");
        assertEq(_expectedMask(A, 0), 0x3, "A.s0 mask intact");
        assertEq(_total(A, 0), 601, "A.s0 total intact");
        assertEq(_confirmedMask(B, 0), 0x3, "B.s0 fully confirmed");
        assertEq(_claimedMask(B, 0), 0x1, "B.s0 one leg claimed");

        vm.prank(owner); A.confirmSettlement(0); // confirm ONE leg of A (card literal)
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotFullyConfirmed.selector));
        A.executeSettlement(0);                  // RED-PROOF: card-literal "execute A"
        // after one leg is IMPOSSIBLE in the pull model - execute gates on that
        // settlement's OWN fullyConfirmedAt (V2:422). B's terminal state did not leak.

        vm.prank(alice); A.confirmSettlement(0); // legitimate completion
        vm.warp(block.timestamp + bill_window(A)); // +1h -> t=7201
        A.executeSettlement(0);
        vm.prank(owner); A.claimSettlement(0);   // 301
        vm.prank(alice); A.claimSettlement(0);   // 300 -> A drained

        // Latch isolation ACROSS BILLS: A fully drained clears (V2:466); B still
        // holds an unclaimed leg (201) so its own latch stays armed.
        assertFalse(A.settlementInitiated(), "A latch cleared by A's own drain");
        assertTrue(B.settlementInitiated(), "B latch unaffected by A lifecycle");

        // Conservation F=T per bill: A paid 601 exactly; B 201 out + 201 in escrow.
        assertEq(token.balanceOf(address(A)), 0, "A fully drained");
        assertEq(token.balanceOf(address(B)), 201, "B unclaimed leg held");
    }

    // ─── G2. CARD GOLDEN-2: unclaimed-share rotation + per-id conservation ────────
    /// @dev Card literal "partial confirm -> execute settles only confirmed payouts"
    ///      is IMPOSSIBLE on V2 (and Fast): execute gates on full confirmation
    ///      (V2:422 / Fast:372) - pinned RED. The realized unclaimed-share mechanism
    ///      is pull-model: ALL seats confirm, one seat never CLAIMS; its share stays
    ///      in escrow, gets re-scoped by a rotation, and is claimable AFTER a new
    ///      settlement exists - routing strictly to settlement 0's payout slot, with
    ///      per-settlementId masks and no double-claim across ids (E1/E2 deepen the
    ///      rotation angle; this cell adds the double-claim + F=T-per-id legs).
    function test_e81_unclaimed_rotation_per_id_conservation() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);
        vm.prank(alice); bill.confirmSettlement(0); // partial confirm, seat 0 pending
        vm.warp(block.timestamp + 1 hours);
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotFullyConfirmed.selector));
        bill.executeSettlement(0);                  // CARD-LITERAL RED: partial confirm
        // never reaches execute - there is NO "settle confirmed-only" path on either twin.
        vm.prank(owner); bill.confirmSettlement(0); // -> fully at t=3601
        vm.warp(block.timestamp + 1 hours);         // t=7201
        bill.executeSettlement(0);
        vm.prank(owner); bill.claimSettlement(0);   // owner drains 301; alice's 300 unclaimed

        _initiate(bill, 400);                       // settlement 1 on the SAME bill @7201
        assertEq(_confirmedMask(bill, 1), 0, "s1 conf born empty");
        assertEq(_claimedMask(bill, 1), 0, "s1 claim born empty");
        assertEq(bill.claimablePayout(0, alice), 300, "s0 alice slot readable");
        assertEq(bill.claimablePayout(1, alice), 0, "s1 nothing claimable yet");

        vm.prank(alice); bill.claimSettlement(0);   // unclaimed s0 share AFTER s1 exists
        assertEq(token.balanceOf(alice), 300, "routed to s0 payout slot [301,300]");
        assertEq(_claimedMask(bill, 1), 0, "s0 claim did NOT bleed into s1 claimedMask");
        assertEq(_claimedMask(bill, 0), 0x3, "s0 fully claimed");

        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.PayoutAlreadyClaimed.selector));
        vm.prank(alice); bill.claimSettlement(0);   // no double-claim on s0
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotYetClaimable.selector));
        vm.prank(alice); bill.claimSettlement(1);   // no cross-id shortcut into s1
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.SettlementNotFound.selector));
        vm.prank(alice); bill.claimSettlement(2);   // id boundary isolated

        // Conservation F=T per settlementId: s0 payouts sum == s0 total == paid-out;
        // s1 escrow-retained == its payout sum; bill token balance covers exactly s1.
        uint256[] memory p0 = bill.settlementPayouts(0);
        uint256[] memory p1 = bill.settlementPayouts(1);
        assertEq(p0[0] + p0[1], _total(bill, 0), "F=T s0 payouts vs total");
        assertEq(p1[0] + p1[1], _total(bill, 1), "F=T s1 payouts vs total");
        assertEq(token.balanceOf(address(bill)), _total(bill, 1), "bill holds exactly s1");
        assertTrue(bill.settlementInitiated(), "latch: s1 still live");
    }

    // ─── G3. CARD GOLDEN-3: refund under rotation, settlement 1 MID-WINDOW ────────
    /// @dev s0 never confirms; s1 fully confirms and sits INSIDE its 1h window when
    ///      the s0 MAX_HOLD refund fires. Refund must move exactly s0.totalAmount and
    ///      leave s1's masks/window/escrow share intact - including the fact that
    ///      execute is NOT deadline-capped, so s1 settles normally once its own
    ///      window elapses. Totals conserve; latch clears only after BOTH ids terminal.
    function test_e81_refund_under_rotation_midwindow() public {
        TandaBillV2 bill = _bill2();
        _initiate(bill, 601);                       // s0 @t=1, never confirmed
        vm.warp(258000);                            // t=71h40m, 20m before s0 MAX_HOLD
        _initiate(bill, 400);                       // s1 @71h40m
        _confirmBoth(bill, 1);                      // fully -> window until 261600
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.WindowNotElapsed.selector));
        bill.executeSettlement(1);                  // s1 genuinely mid-window

        vm.warp(1 + 72 hours);                      // t=259201: s0 refundable, s1 < 261600
        vm.prank(owner); bill.refundSettlement(0);  // refund s0 ONLY, s1 live mid-window
        assertEq(token.balanceOf(owner), 601, "refund = exactly s0 total");
        assertEq(token.balanceOf(address(bill)), 400, "s1 escrow share untouched");
        assertEq(_confirmedMask(bill, 1), 0x3, "s1 conf intact");
        assertTrue(_fullyConfirmed(bill, 1), "s1 window intact");
        assertEq(_claimedMask(bill, 1), 0, "s1 claim intact");
        assertTrue(_refunded(bill, 0), "s0 refunded flag");
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.AlreadySettled.selector));
        vm.prank(owner); bill.refundSettlement(0);   // no double refund
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.RefundNotAvailable.selector));
        vm.prank(owner); bill.refundSettlement(1);   // confirmed-settlement cannot refund
        assertTrue(bill.settlementInitiated(), "latch stays: s1 live (refunded != all)");

        vm.warp(261600);                             // s1's OWN window elapses
        bill.executeSettlement(1);                   // refund did not poison s1 route
        vm.prank(owner); bill.claimSettlement(1);
        vm.prank(alice); bill.claimSettlement(1);    // s1 drained -> all terminal
        assertFalse(bill.settlementInitiated(), "LATCH-2: refund+claim mix clears last");

        assertEq(token.balanceOf(owner) + token.balanceOf(alice), 1001, "F=T: 601+400");
        assertEq(token.balanceOf(address(bill)), 0, "escrow fully unwound");
    }

    // ─── helpers ───────────────────────────────────────────────────────────────────
    function bill_window(TandaBillV2 b) internal view returns (uint256) { return b.SETTLEMENT_WINDOW(); }
}
