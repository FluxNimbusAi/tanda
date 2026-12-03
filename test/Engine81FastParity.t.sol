// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillV2} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice ENGINE-81 (card t_11477384): Fast-twin parity leg for the multi-settlement
///         INTERLEAVED lifecycle golden matrix (V2 canonical file:
///         Engine81MultiSettlementInterleave.t.sol). Per the ENGINE-73 disposition,
///         cross-twin divergences are documented GOLDEN-DIFFS (pinned current
///         behavior), NOT failures; V2 pull-model is canonical.
///         #264 LATCH-2 FOLD UPDATE: the LATCH axis below (last table row + the
///         "latch never clears" pins) RESOLVED into parity — Fast ports
///         _allSettlementsDrained with push semantics and clears settlementInitiated
///         at the execute/refund/rescue tails, mirroring V2. The remaining axes
///         (claim route, residue, constants) stay genuine divergences, still pinned.
///
///         DIVERGENCE TABLE (measured against contracts/ at main a96d26f40; latch row
///         updated for the #264 fold):
///         | axis               | V2 mainline (pull)          | Fast twin (push)             |
///         | Settlement fields  | claimedMask present       | ABSENT (7-slot getter)       |
///         |                    | (8-slot getter, V2:63)     | (Fast:68-77)                 |
///         | executeSettlement  | claims-open only; shares  | pushes every expected payout |
///         |                    | stay in escrow until each | IN-LOOP, sets settledAt      |
///         |                    | seat claims (V2:418-432)  | AFTER the loop (Fast:368-391)|
///         | claim route        | claimSettlement /         | none: claimSettlement and    |
///         |                    | claimablePayout exist     | claimablePayout are absent   |
///         | unclaimed residue  | possible forever (pull)   | structurally impossible      |
///         | execute gate       | full confirm (V2:422)     | full confirm (Fast:372) -    |
///         |                    |                           | PARITY (card-literal "execute |
///         |                    |                           | settles confirmed-only" RED) |
///         | latch clears on  | yes via _allSettlements-  | YES (#264 fold): ported      |
///         | drain            | Drained (claim/refund/    | _allSettlementsDrained at    |
///         |                    | rescue tails)             | execute/refund/rescue tails  |
///         | constants          | WINDOW 1h / HOLD 72h      | WINDOW 60s / HOLD 120s       |
///         | no-double-pay gate | claimedMask per seat      | settledAt whole-round        |
///         Cells: FP1 two-bill interleave isolation (mirror of V2 golden-1),
///         FP2 push semantics + rotation dead-zone (mirror of V2 golden-2/E1),
///         FP3 refund under rotation mid-window (mirror of V2 golden-3),
///         FP4 cross-twin parity of shared surface + pinned divergence contrasts,
///         REDPROOF naive-parity probe (see test below; measured red before pins).
///         Factory-lineage setup per lane law (createBill via factory, ENGINE-77 pattern).
contract MockToken81F {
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

contract Engine81FastParityTest is Test {
    TandaBillFactory fastFactory;
    TandaBillFactory mainFactory;
    MockToken81F token;
    address owner = address(0xA11CE);   // creator + seat 0 + funder (Gap-3)
    address alice = address(0xB0B);     // seat 1
    address alice2 = address(0xD1CE);   // rotation target

    function setUp() public {
        fastFactory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        mainFactory = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        token = new MockToken81F();
    }

    function _fastBill() internal returns (FastTandaBillV2 bill) {
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = alice;
        vm.prank(owner);
        bill = FastTandaBillV2(payable(fastFactory.createBill(IERC20(address(token)), s)));
    }

    function _mainBill() internal returns (TandaBillV2 bill) {
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = alice;
        vm.prank(owner);
        bill = TandaBillV2(payable(mainFactory.createBill(IERC20(address(token)), s)));
    }

    function _initiateF(FastTandaBillV2 bill, uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.mint(owner, amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _initiateM(TandaBillV2 bill, uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.mint(owner, amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _confirmBothF(FastTandaBillV2 bill, uint256 sid) internal {
        vm.prank(owner); bill.confirmSettlement(sid);
        vm.prank(alice); bill.confirmSettlement(sid);
    }

    // Fast Settlement getter = 7 slots (NO claimedMask - struct Fast:68-77).
    // 0 totalAmount, 1 settledAt, 2 initiatedAt, 3 expectedMask, 4 confirmedMask,
    // 5 fullyConfirmedAt, 6 refunded.
    function _totalF(FastTandaBillV2 b, uint256 i) internal view returns (uint256 v) { (v, , , , , , ) = b.settlements(i); }
    function _expF(FastTandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , v, , , ) = b.settlements(i); }
    function _confF(FastTandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , , v, , ) = b.settlements(i); }
    function _fullyF(FastTandaBillV2 b, uint256 i) internal view returns (bool ok) { (, , , , , uint64 f, ) = b.settlements(i); ok = f != 0; }
    function _refundedF(FastTandaBillV2 b, uint256 i) internal view returns (bool v) { (, , , , , , bool r) = b.settlements(i); v = r; }

    // V2 getter = 8 slots (claimedMask at position 5 - struct V2:56-66), per-field
    // helpers to keep FP4 stack sane on 0.8.38 non-IR.
    function _totalM(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (v, , , , , , , ) = b.settlements(i); }
    function _expM(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , v, , , , ) = b.settlements(i); }
    function _confM(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , , v, , , ) = b.settlements(i); }
    function _claimM(TandaBillV2 b, uint256 i) internal view returns (uint256 v) { (, , , , , v, , ) = b.settlements(i); }

    // ─── REDPROOF (measured before pins): naive parity assumes Fast mirrors V2 ──────
    /// @dev Written FIRST per card law and run against main commit a96d26f40: FAILED with
    ///      "GOLDEN-DIFF: Fast latch stays armed" and "GOLDEN-DIFF: Fast has no claim
    ///      route" (raw assertion output in the commit message). After the red capture
    ///      this cell was INVERTED into the divergence pin below. #264 LATCH-2 fold:
    ///      the LATCH half of the pin re-inverted to naive parity (Fast now mirrors V2's
    ///      drain-clears-freeze law); the claim-route divergence stays pinned.
    function test_f81_divergence_pin_not_naive_parity() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateF(bill, 100);
        _confirmBothF(bill, 0);
        vm.warp(block.timestamp + bill.SETTLEMENT_WINDOW()); // +60s
        bill.executeSettlement(0);
        // #264 fold: the naive V2-style expectation NOW HOLDS on the latch axis — the push
        // execute fully drains the round in-call, so the ported tail clears the freeze.
        assertFalse(bill.settlementInitiated(), "LATCH-2 fold: Fast execute-leg reopen (V2 parity)");
        // Still a genuine divergence (claim-route axis): no pull phase on Fast. PIN:
        (bool ok, ) = address(bill).call(abi.encodeWithSignature("claimSettlement(uint256)", uint256(0)));
        assertFalse(ok, "GOLDEN-DIFF: Fast has no claim route");
    }

    // ─── FP1: card golden-1 on the Fast twin - two-bill interleave isolation ───────
    function test_f81_two_bill_interleave_isolation() public {
        FastTandaBillV2 A = _fastBill();
        _initiateF(A, 601);                        // A.s0 @t=1, expectedMask 0b11
        FastTandaBillV2 B = _fastBill();
        _initiateF(B, 402);                        // B.s0 [201,201]

        _confirmBothF(B, 0);                       // fully B @t=1
        vm.warp(61);                               // B window (60s) elapsed
        B.executeSettlement(0);                    // PUSH loop settles B in-call
        assertEq(token.balanceOf(owner), 201, "GOLDEN-DIFF: push pays at execute");
        assertEq(token.balanceOf(alice), 201, "no pull phase on Fast");
        assertEq(token.balanceOf(address(B)), 0, "GOLDEN-DIFF: no unclaimed residue");

        // Cross-bill isolation: A untouched by B's entire lifecycle.
        assertEq(_confF(A, 0), 0, "A.s0 conf untouched by B confirms");
        assertEq(_fullyF(A, 0), false, "A.s0 window NOT armed by B");
        assertEq(_expF(A, 0), 0x3, "A.s0 mask intact");
        assertEq(_totalF(A, 0), 601, "A.s0 total intact");
        assertEq(_confF(B, 0), 0x3, "B.s0 fully confirmed");

        vm.prank(owner); A.confirmSettlement(0);   // ONE leg of A (card literal)
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.NotFullyConfirmed.selector));
        A.executeSettlement(0);                    // RED: card-literal partial-confirm
        // execute is impossible on Fast too (Fast:372 gate) - twin PARITY on the gate.

        vm.prank(alice); A.confirmSettlement(0);   // fully A @61
        vm.warp(122);
        A.executeSettlement(0);                    // [301,300] pushed
        assertEq(token.balanceOf(alice), 201 + 300, "seat paid across both bills");
        assertEq(token.balanceOf(owner), 201 + 301, "owner paid across both bills");

        // No-double-pay on Fast = whole-round settledAt (diff vs V2 per-seat mask):
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.AlreadySettled.selector));
        A.executeSettlement(0);
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.AlreadySettled.selector));
        vm.prank(owner); B.refundSettlement(0);    // executed round is terminal

        // LATCH isolation ACROSS BILLS, now V2-symmetric after the #264 fold: mainline
        // clears a drained bill at its last claim; Fast clears at its push-drained execute.
        assertFalse(A.settlementInitiated(), "LATCH-2 fold: A latch cleared by A's own drain");
        assertFalse(B.settlementInitiated(), "LATCH-2 fold: B latch cleared by B's own drain");
    }

    // ─── FP2: card golden-2 on Fast - push makes "unclaimed share" impossible ──────
    function test_f81_push_no_unclaimed_shares_rotation_deadzone() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateF(bill, 601);
        vm.prank(alice); bill.confirmSettlement(0);  // partial confirm (card literal)
        vm.warp(61);
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.NotFullyConfirmed.selector));
        bill.executeSettlement(0);                   // RED: "settles confirmed-only"
        // does not exist - Fast pushes ALL expected seats, never a confirmed subset.
        vm.prank(owner); bill.confirmSettlement(0);  // fully @61
        vm.warp(122);
        bill.executeSettlement(0);
        assertEq(token.balanceOf(address(bill)), 0, "s0 fully drained IN execute itself");
        assertEq(token.balanceOf(alice), 300, "push delivered - no share can strand");

        _initiateF(bill, 400);                       // settlement 1 on the same bill
        assertEq(_confF(bill, 0), 0x3, "s0 conf stays terminal");
        assertEq(_confF(bill, 1), 0, "s1 born empty - per-id isolation parity");

        // Rotation dead-zone contrast vs V2 E1: rotating AFTER s0 executed cannot
        // recover anything on Fast - the payout already moved to the old wallet in
        // execute. V2's "rotated wallet collects OLD round" has no Fast analog.
        vm.prank(alice); bill.rotateSeatWallet(1, alice2); // last = open s1 -> allowed
        assertEq(token.balanceOf(alice2), 0, "GOLDEN-DIFF: post-execute rotation recovers nothing");
        assertEq(token.balanceOf(alice), 300, "old wallet keeps the pushed payout");

        // Rotated-out wallet LOSES the confirm route (seat-indexed lookup via current
        // seatIdOf - rotated-out address falls out of seatIdOf entirely):
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.NotAnExpectedSeat.selector));
        vm.prank(alice); bill.confirmSettlement(1);
        vm.prank(owner); bill.confirmSettlement(1);   // owner bit0
        vm.prank(alice2); bill.confirmSettlement(1);  // s1 fully @122 via NEW wallet
        vm.warp(183);
        bill.executeSettlement(1);                   // pays CURRENT seat wallet: alice2
        assertEq(token.balanceOf(alice2), 200, "s1 push follows seat, wallet at execute");
        assertEq(token.balanceOf(alice), 300, "s1 payout did not follow the OLD wallet");

        // F=T conservation across two rounds: 1001 minted = 1001 distributed, bill 0.
        assertEq(token.balanceOf(owner) + token.balanceOf(alice) + token.balanceOf(alice2), 1001,
                 "conservation across rounds (push model)");
        assertEq(token.balanceOf(address(bill)), 0, "escrow fully pushed");
    }

    // ─── FP3: card golden-3 on Fast - refund under rotation, s1 mid-window ─────────
    function test_f81_refund_under_rotation_midwindow_fast() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateF(bill, 601);                       // s0 @t=1, never confirmed
        vm.warp(62);                                 // 60s before s0 hold matures
        _initiateF(bill, 400);                       // s1 @62
        _confirmBothF(bill, 1);                      // fully @62 -> window until 122
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.WindowNotElapsed.selector));
        bill.executeSettlement(1);                   // s1 genuinely mid-window

        vm.warp(121);                                // s0 MAX_HOLD (120s) matured; s1 <122
        vm.prank(owner); bill.refundSettlement(0);   // refund s0 ONLY
        assertEq(token.balanceOf(owner), 601, "refund = exactly s0 total");
        assertEq(token.balanceOf(address(bill)), 400, "s1 escrow share untouched");
        assertEq(_confF(bill, 1), 0x3, "s1 conf intact");
        assertTrue(_fullyF(bill, 1), "s1 window intact");
        assertTrue(_refundedF(bill, 0), "s0 refunded");

        // #264 fold, LIVE-ROUND leg: refunding s0 alone must NOT reopen — s1 is still
        // non-terminal, so _allSettlementsDrained() is false and the per-round freeze
        // holds (identical law to V2's mixed-drain gate, Engine81MultiSettlementInterleave).
        assertTrue(bill.settlementInitiated(), "s1 still live -> freeze persists after s0 refund");
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.SettlementInitiatedAlready.selector));
        vm.prank(owner); bill.addSeat(address(0xF00D));

        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.WindowNotElapsed.selector));
        bill.executeSettlement(1);                   // still mid-window post-refund:
        // the s0 refund event did not fast-forward or poison s1's own gate.

        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.AlreadySettled.selector));
        vm.prank(owner); bill.refundSettlement(0);   // no double refund
        vm.expectRevert(abi.encodeWithSelector(FastTandaBillV2.RefundNotAvailable.selector));
        vm.prank(owner); bill.refundSettlement(1);   // confirmed settlement cannot refund

        vm.warp(122);                                // s1's own window elapses
        bill.executeSettlement(1);                   // push [200,200]
        assertEq(token.balanceOf(alice), 200, "s1 completes normally after s0 refund");

        // #264 fold, TAIL leg (inverts the GOLDEN-DIFF): refund (s0) + push-drained execute
        // (s1) makes every round terminal, so the ported tail clears the latch exactly as
        // V2:654/675 does — the roster reopens, no life-brick.
        assertFalse(bill.settlementInitiated(), "LATCH-2 fold: refund+execute clears Fast latch (V2 parity)");
        vm.prank(owner); bill.addSeat(address(0xF00D)); // roster reopened, no revert

        assertEq(token.balanceOf(owner) + token.balanceOf(alice), 1001, "F=T 601+400");
        assertEq(token.balanceOf(address(bill)), 0, "escrow unwound across ids");
    }

    // ─── FP4: shared-surface parity + divergence contrasts in one frame ────────────
    /// @dev Identical two-round drives on both twins must produce IDENTICAL final
    ///      wallet balances and identical per-id confirm masks (the shared surface);
    ///      the four tabled axes are pinned as documented divergences, not errors.
    function test_f81_cross_twin_parity_and_divergence() public {
        // --- mainline: init 601, confirm, execute (claims-open only) ---
        TandaBillV2 m = _mainBill();
        _initiateM(m, 601);
        assertEq(_expM(m, 0), 0x3, "V2 expectedMask 0b11");
        assertEq(_confM(m, 0), 0, "V2 conf born empty");
        assertEq(_claimM(m, 0), 0, "V2 claimed born empty");
        assertEq(_totalM(m, 0), 601, "V2 total snapshot");

        vm.prank(owner); m.confirmSettlement(0);
        vm.prank(alice); m.confirmSettlement(0);
        vm.warp(block.timestamp + m.SETTLEMENT_WINDOW()); // t=3601
        m.executeSettlement(0);
        // V2 mid-state: execute moves ZERO tokens (claims-open only) - the residue
        // axis FP2 pinned as impossible on Fast.
        assertEq(token.balanceOf(address(m)), 601, "PARITY-BASE: V2 escrow intact post-execute");

        // --- fast twin mirror (init/confirm/execute at same timestamps) ---
        FastTandaBillV2 f = _fastBill();
        _initiateF(f, 601);
        _confirmBothF(f, 0);                               // fully @3601
        vm.prank(owner); m.claimSettlement(0);
        vm.prank(alice); m.claimSettlement(0);             // V2 drained (t still 3601)
        vm.warp(3661);                                     // Fast 60s window elapses
        f.executeSettlement(0);                            // pushes 301/300 in-call
        assertEq(token.balanceOf(address(f)), 0, "GOLDEN-DIFF: Fast residue-less post-execute");

        // --- round 2 on both: 400 each, full cycle ---
        _initiateM(m, 400);
        _initiateF(f, 400);
        vm.prank(owner); m.confirmSettlement(1);
        vm.prank(alice); m.confirmSettlement(1);
        _confirmBothF(f, 1);
        vm.warp(3661 + 3600);                              // t=7261 covers both windows
        m.executeSettlement(1);
        f.executeSettlement(1);
        vm.prank(owner); m.claimSettlement(1);
        vm.prank(alice); m.claimSettlement(1);

        // SHARED SURFACE parity: same 1001 in, same wallet totals out (both twins):
        // owner 301+200 (m) + 301+200 (f) = 1002; alice 300+200 x2 = 1000; minted 2002.
        assertEq(token.balanceOf(owner), 1002, "cross-twin payout parity (owner)");
        assertEq(token.balanceOf(alice), 1000, "cross-twin payout parity (alice)");
        assertEq(token.balanceOf(address(m)), 0, "V2 fully drained");
        assertEq(token.balanceOf(address(f)), 0, "Fast fully pushed");

        // Per-id mask isolation parity on the shared surface (s1 born clean on both):
        assertEq(_confM(m, 1), 0x3, "m s1 conf only s1 ops");
        assertEq(_claimM(m, 1), 0x3, "m s1 claims isolated");

        // #264 fold: the latch axis is now PARITY, not divergence — both twins clear
        // settlementInitiated once every round is terminal (V2 via last claim+refund,
        // Fast via push-drained execute). The claim-ROUTE divergence pins stay true.
        assertFalse(f.settlementInitiated(), "LATCH-2 fold: Fast latch cleared by push-drain (V2 parity)");
        assertFalse(m.settlementInitiated(), "V2 LATCH-2 cleared by drains");
        (bool v2HasClaim, ) = address(m).staticcall(abi.encodeWithSignature(
            "claimablePayout(uint256,address)", uint256(0), alice));
        (bool fastHasClaim, ) = address(f).staticcall(abi.encodeWithSignature(
            "claimablePayout(uint256,address)", uint256(0), alice));
        assertTrue(v2HasClaim, "V2 exposes pull views");
        assertFalse(fastHasClaim, "GOLDEN-DIFF: Fast exposes no pull views");
    }
}
