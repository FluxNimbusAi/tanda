// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice Mock ERC-20 (USDC 6-decimal shape), same pattern as MockToken81F.
contract MockToken85 {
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

/// @notice ENGINE-85 (t_16f95bdb): post-refund gate matrix on the FAST twin (push model).
///         Lineage census on main (b92d515e4): FastTwinMatrixParity pins the pre-refund legs
///         (RefundNotAvailable, refund-success, post-refund EXECUTE -> AlreadySettled at test
///         L433 / contract L371, non-owner refund at test L446-449 / contract L397) and
///         ENGINE-81 pins no pull views (its latch-never-clears divergence pins were
///         re-inverted to V2-parity by the #264 LATCH-2 fold). Unpinned
///         post-refund legs closed here (V2 analogs closed on mainline by ENGINE-84):
///           E85-1 double refund           -> AlreadySettled via the s.refunded disjunct
///               (Fast L400) EVEN after MAX_HOLD (120s) matures again - the disjunct
///               short-circuits the L402 window require; without it the transfer leg would
///               double-restore escrow to owner. Mirrors V2 R2 shape.
///           E85-2 post-refund confirm     -> AlreadySettled for seats AND non-seats AND
///               double-confirmer (L342 gate precedes NotAwaitingConfirmations L343 and the
///               membership legs L345-350; refunded is the only reachable terminal answer).
///               Mirrors V2 R1 (claim leg) - Fast has no claim, confirm is the analog.
///           E85-3 frozen views            -> settlementPayouts still returns the FULL
///               original vector post-refund (GOLDEN-DIFF vs V2 R1b claimablePayout zeroing:
///               Fast exposes no pull view to zero - L442-445 returns the snapshot as-is),
///               isSeatConfirmed keeps the frozen pre-refund mask (L432-437), and
///               escrowBalance stays 0 after refund (reserve model: initiate debited at
///               L326; refund L405 sends tokens OUT to owner, never re-credits the
///               unreserved pool).
///           E85-4 post-refund round 2     -> #264 LATCH-2 fold (re-inverts the pre-fold
///               permanence pin): the ported refund-leg tail CLEARS settlementInitiated,
///               addSeat/removeSeat live again between rounds (V2 parity), and round 2
///               re-arms the per-round freeze (initiate has no latch gate). s1 pays fresh
///               money only; s0 fields untouched; conservation across the mixed drain
///               (refunded + executed rounds).
///           E85-5 refund-window isolation -> s1 refund availability measures from
///               s1.initiatedAt, NOT s0's: at t = s0.initiatedAt + MAX_HOLD the refund of s1
///               reverts RefundNotAvailable; one second later it succeeds. Both rounds
///               refunded restore every token to owner.
///           E85-6 rotation unlock         -> rotateSeatWallet is dead while the refunded s0
///               is the LAST settlement (L223 s.refunded disjunct -> SeatRotationClosed) but
///               lives again once a fresh OPEN s1 becomes last (L223 last.settledAt==0 &&
///               !refunded passes). The refund lockout is "last-round"-scoped, not bill-scoped.
contract Engine85FastPostRefundTest is Test {
    FastTandaBillV2 internal bill;
    MockToken85 internal token;
    TandaBillFactory internal factory;

    address internal owner = address(0xA11CE);
    address internal alice = address(0xB0B);
    address internal bob = address(0xCA5); // never a seat

    function setUp() public {
        // Factory lineage per tanda-forge-test-lineage: never new+initialize from the test
        // contract (it would become the forwarder anchor and poison _caller()).
        factory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        token = new MockToken85();
        address[] memory s = new address[](2);
        s[0] = owner;
        s[1] = alice;
        vm.prank(owner);
        bill = FastTandaBillV2(factory.createBill(IERC20(address(token)), s));
        vm.warp(1);
    }

    // owner-fronted funding + initiation on the active bill (ENGINE-81 helper shape)
    function _initiate(uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.mint(owner, amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _refund0() internal {
        vm.warp(121); // MAX_HOLD = 120s from initiatedAt = 1
        vm.prank(owner);
        bill.refundSettlement(0);
    }

    // ─── E85-1: refund idempotence (double refund) ───────────────────────────────
    function test_e851_double_refund_idempotent_already_settled() public {
        _initiate(601);
        vm.prank(owner);
        bill.confirmSettlement(0); // partial mask arms nothing; fullyConfirmedAt stays 0

        uint256 ownerBefore = token.balanceOf(owner);
        _refund0();
        assertEq(token.balanceOf(owner), ownerBefore + 601, "first refund restores total");
        assertEq(token.balanceOf(address(bill)), 0, "contract drained to owner");

        vm.warp(500); // MAX_HOLD long matured AGAIN - only the s.refunded disjunct can stop L402
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner);
        bill.refundSettlement(0);
        assertEq(token.balanceOf(owner), ownerBefore + 601, "no double-restore");
        // non-owner double attempt surfaces the OWNER gate first (L397 precedes L400):
        vm.expectRevert(FastTandaBillV2.NotOwner.selector);
        vm.prank(alice);
        bill.refundSettlement(0);
    }

    // ─── E85-2: post-refund confirm is AlreadySettled for everyone ────────────────
    function test_e852_confirm_post_refund_terminal_answer() public {
        _initiate(601);
        vm.prank(owner);
        bill.confirmSettlement(0);  // bit0 set
        _refund0();

        // fresh seat that never confirmed: gate order L342 precedes the membership legs
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(alice);
        bill.confirmSettlement(0);

        // double-confirmer: AlreadySettled, NOT AlreadyConfirmed (L342 precedes L350)
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner);
        bill.confirmSettlement(0);

        // non-seat: also AlreadySettled (never reaches NotAnExpectedSeat) - same
        // client-decodable terminal answer as V2 R1 on the claim leg
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(bob);
        bill.confirmSettlement(0);
    }

    // ─── E85-3: views frozen post-refund (no zeroing analog on Fast) ─────────────
    function test_e853_views_frozen_post_refund() public {
        _initiate(601); // payouts [301, 300] (base 300, remainder 1 to seat 0)
        vm.prank(owner);
        bill.confirmSettlement(0);
        assertEq(bill.escrowBalance(), 0, "initiate reserved the escrow (L326)");
        _refund0();

        uint256[] memory payouts = bill.settlementPayouts(0);
        assertEq(payouts.length, 2, "snapshot vector intact");
        assertEq(payouts[0], 301, "GOLDEN-DIFF: no view zeroing on Fast (vs V2 R1b)");
        assertEq(payouts[1], 300, "payout snapshot frozen at initiate density");

        assertTrue(bill.isSeatConfirmed(0, owner), "frozen confirmedMask survives refund");
        assertFalse(bill.isSeatConfirmed(0, alice), "never-confirmed seat still false");
        assertEq(bill.escrowBalance(), 0, "refund sends tokens out, never re-credits pool");
        assertEq(token.balanceOf(address(bill)), 0, "contract holds nothing post-refund");
    }

    // ─── E85-4: post-refund round 2 on the same bill (roster REOPENS, #264 fold) ──
    function test_e854_round2_post_refund_roster_reopens() public {
        _initiate(601);
        _refund0();

        // #264 LATCH-2 fold: the ported refund-leg tail clears the Fast latch (V2 parity).
        // The pre-fold pin (ops permanently dead, "latch never clears") is inverted here:
        assertFalse(bill.settlementInitiated(), "LATCH-2: refund tail clears the Fast latch");
        vm.startPrank(owner);
        bill.addSeat(bob);       // roster reopens between rounds...
        bill.removeSeat(2);      // ...probe seat retired, 2-seat roster preserved for s1
        vm.stopPrank();

        // round 2 with fresh money (initiate never had a latch gate — unchanged law)
        vm.warp(121);
        _initiate(400); // s1: unsettled = 400 (s0 expense stays settled), same roster
        assertTrue(bill.settlementInitiated(), "round 2 re-arms the per-round freeze");
        uint256[] memory p1 = bill.settlementPayouts(1);
        // ENGINE-35 OOB guard doubles as the birth probe: absent s1 would return empty.
        assertEq(p1.length, 2, "s1 dense over same 2 active seats (born)");
        assertEq(p1[0], 200); assertEq(p1[1], 200);

        // s0 fields untouched by s1 birth (per-id isolation, post-refund kind)
        (uint256 t0, , , , uint256 c0, uint64 f0, bool r0) = bill.settlements(0);
        assertEq(t0, 601, "s0 total intact");
        assertEq(c0, 0, "s0 mask frozen (owner never confirmed in this scenario)");
        assertEq(f0, 0, "s0 window never armed");
        assertTrue(r0, "s0 stays refunded");

        vm.prank(owner); bill.confirmSettlement(1);
        vm.prank(alice); bill.confirmSettlement(1); // fully @121
        vm.warp(182);
        bill.executeSettlement(1); // push pays current wallets
        assertEq(token.balanceOf(alice), 200, "s1 push delivered");
        assertEq(token.balanceOf(owner), 601 + 200, "refund + push conservation (owner leg)");
        assertEq(token.balanceOf(address(bill)), 0, "no residue");
        assertFalse(bill.settlementInitiated(), "push-drained s1 reopens the bill again (fold)");
    }

    // ─── E85-5: refund window measures per settlement id, post-refund rounds ─────
    function test_e855_refund_window_per_id_isolation() public {
        _initiate(601); // s0 initiatedAt = 1
        _refund0();     // refunded @121

        vm.warp(121);
        _initiate(400); // s1 initiatedAt = 121 -> matures at 241

        vm.warp(240); // past s0.initiatedAt + MAX_HOLD (121) but NOT s1's
        vm.expectRevert(FastTandaBillV2.RefundNotAvailable.selector);
        vm.prank(owner);
        bill.refundSettlement(1);
        // window is per-id: 240 is >241-1 for s1; s0's own refund is long terminal
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner);
        bill.refundSettlement(0);

        vm.warp(241);
        vm.prank(owner);
        bill.refundSettlement(1);
        assertEq(token.balanceOf(owner), 601 + 400, "both rounds refunded in full");
        assertEq(token.balanceOf(address(bill)), 0, "no stranded escrow");
    }

    // ─── E85-6: rotation lockout is last-round-scoped, not bill-scoped ───────────
    function test_e856_rotate_refund_lockout_lifts_with_fresh_open_round() public {
        _initiate(601); // s0 open
        _refund0();     // s0 refunded and is the LAST settlement

        vm.expectRevert(FastTandaBillV2.SeatRotationClosed.selector);
        vm.prank(alice);
        bill.rotateSeatWallet(1, bob); // L223: last.refunded kills rotation

        vm.warp(121);
        _initiate(400); // s1 open becomes LAST
        vm.prank(alice);
        bill.rotateSeatWallet(1, bob); // gate passes (last is open, settledAt==0, !refunded)
        assertEq(bill.seatIdOf(bob), 2, "rotation live again with an open last round");
        assertEq(bill.seatIdOf(alice), 0, "old wallet falls out of seatIdOf");
    }
}
