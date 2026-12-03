// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillV2} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice ENGINE-77 (card t_1ead50f0): cross-twin settlementInitiated lifecycle parity.
///         Structural finding (characterized here; fix landed in the #264 LATCH-2 fold):
///           - Fast BEFORE the fold: settlementInitiated = true was the ONLY write
///             (initiateSettlement). No clear existed anywhere: execute tail ended at emit,
///             refund tail ended at emit, and _allSettlementsDrained was never ported.
///           - Mainline cleared at the claim leg (all shares claimed) and refund leg via
///             _allSettlementsDrained.
///           - Consequence (pre-fold): any Fast bill that survived round 1 (execute OR
///             refund) kept addSeat / removeSeat frozen PERMANENTLY, while initiateSettlement
///             remained guard-free, so round-2 settlements ran on an uncorrectable roster.
///         #264 FOLD (this file, inverted pins): Fast now ports the identical law —
///         _allSettlementsDrained (push semantics: executed == fully drained) clears the
///         latch at execute tail, refund tail, and refundExpired rescue tail. V2+Fast
///         symmetric; the freeze is per-round, not per-life.
///         Cells: F1 refund-leg reopen, F2 execute-leg reopen,
///         F3 per-round freeze (round-2 re-arms; roster correctable between rounds),
///         M1 mainline refund recovery loop (unfreeze + seat op + round-2),
///         M2 mainline claim-leg recovery (unfreeze after full claims).
///         Factory-lineage setup per lane law (createBill via factory, never raw initialize).

/// @notice Plain bool-returning 6-decimal mock; no hooks (latch behavior is hook-independent).
contract PlainToken77 {
    string public name = "Mock USDC";
    string public symbol = "mUSDC";
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external { balanceOf[to] += amount; }
    function approve(address sp, uint256 a) external returns (bool) { allowance[msg.sender][sp] = a; return true; }
    function transfer(address to, uint256 a) external returns (bool) {
        require(balanceOf[msg.sender] >= a, "insufficient");
        balanceOf[msg.sender] -= a; balanceOf[to] += a; return true;
    }
    function transferFrom(address f, address t, uint256 a) external returns (bool) {
        require(balanceOf[f] >= a && allowance[f][msg.sender] >= a, "no");
        balanceOf[f] -= a; balanceOf[t] += a; allowance[f][msg.sender] -= a; return true;
    }
}

contract Engine77FastLatchLifecycleTest is Test {
    PlainToken77 token;
    TandaBillFactory fastFactory;
    TandaBillFactory mainFactory;

    address owner = address(0xA11CE);   // creator + seat 0 + funder (Gap-3 owner-fronted)
    address alice = address(0xB0B);      // seat 1
    address carol = address(0xCAFE);     // permissionless executor
    address newGuy = address(0xD00D);    // post-round seat addition attempt

    function setUp() public {
        token = new PlainToken77();
        fastFactory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        mainFactory = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        token.mint(owner, 10_000e6);
        token.mint(alice, 10_000e6);
    }

    function _twoSeats() internal view returns (address[] memory s) {
        s = new address[](2); s[0] = owner; s[1] = alice;
    }

    function _fastBill() internal returns (FastTandaBillV2 bill) {
        vm.prank(owner);
        bill = FastTandaBillV2(payable(fastFactory.createBill(IERC20(address(token)), _twoSeats())));
    }

    function _mainBill() internal returns (TandaBillV2 bill) {
        vm.prank(owner);
        bill = TandaBillV2(payable(mainFactory.createBill(IERC20(address(token)), _twoSeats())));
    }

    /// @notice owner fronted: addExpense + fund + initiate (mirrors canonical helper).
    function _initiateFast(FastTandaBillV2 bill, uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _initiateMain(TandaBillV2 bill, uint256 amount) internal {
        vm.startPrank(owner);
        bill.addExpense(amount);
        token.approve(address(bill), amount);
        bill.fundEscrow(amount);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    /// @notice Drive Fast bill to fully-confirmed + window-elapsed (not yet executed).
    function _confirmFast(FastTandaBillV2 bill) internal {
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.warp(block.timestamp + 61); // Fast SETTLEMENT_WINDOW = 60s
    }

    // ─── F1: refund leg - #264 fold: Fast refund leg REOPENS the bill ──────────────

    function test_f1_fast_refund_leg_reopens_latch() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        assertTrue(bill.settlementInitiated(), "gate: round 1 initiated");

        vm.warp(block.timestamp + 121); // Fast MAX_HOLD = 120s
        vm.prank(owner);
        bill.refundSettlement(0);

        (,,,,,, bool refunded0) = bill.settlements(0);
        assertTrue(refunded0, "refund landed");
        assertEq(token.balanceOf(owner), 10_000e6, "owner got 100e6 back");

        // #264 LATCH-2 fold (inverts the ENGINE-77 defect pin): the ported refund-leg tail
        // clears the freeze exactly like mainline V2 — the mirror has its unfreeze half.
        assertFalse(bill.settlementInitiated(), "LATCH-2: refund clears the freeze on Fast too");
        vm.prank(owner); bill.addSeat(newGuy);    // roster reopens, no revert
        vm.prank(owner); bill.removeSeat(0);      // dead seat correctable (P0.1 scenario closed)
    }

    // ─── F2: execute leg - push drains in-call, so the SAME tx reopens ─────────────

    function test_f2_fast_execute_leg_reopens_latch() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        _confirmFast(bill);
        vm.prank(carol);
        bill.executeSettlement(0);

        (, uint64 settledAt0, , , , , ) = bill.settlements(0);
        assertTrue(settledAt0 != 0, "round 1 executed");
        assertEq(token.balanceOf(alice), 10_000e6 + 50e6, "seat paid out (push model)");

        // #264 fold: V2's equivalent fires on the LAST CLAIM; Fast pushes every share inside
        // execute, so _allSettlementsDrained() is true the moment settledAt stamps.
        assertFalse(bill.settlementInitiated(), "LATCH-2: execute reopens the bill (push = instant drain)");
        vm.prank(owner); bill.addSeat(newGuy);    // roster reopens, no revert
    }

    // ─── F3: per-round freeze - round 2 re-arms; the life-brick is gone ────────────

    function test_f3_fast_freeze_is_per_round_not_permanent() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        vm.warp(block.timestamp + 121);
        vm.prank(owner);
        bill.refundSettlement(0);

        // Pre-fold this was the SPLIT-BRAIN cell: round 2 opened on a permanently dead roster.
        // #264 fold: the refund cleared the latch, so the roster is correctable between rounds.
        assertFalse(bill.settlementInitiated(), "latch cleared by the refund leg");
        vm.prank(owner); bill.removeSeat(0);      // dead wallet rotates OUT...
        vm.prank(owner); bill.addSeat(owner);     // ...and the human re-joins at a fresh id

        // Round 2 (initiateSettlement never had a latch guard) RE-ARMS the per-round freeze.
        _initiateFast(bill, 50e6);
        assertEq(bill.escrowBalance(), 0, "round-2 unsettled total consumed the fresh 50e6");
        assertEq(token.balanceOf(address(bill)), 50e6, "round-2 escrow live");
        assertTrue(bill.settlementInitiated(), "round 2 re-arms the freeze");

        // ...so seat ops die ONLY while a live round runs — V2-symmetric by design,
        // not a life-brick: they revive again when round 2 turns terminal.
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.addSeat(newGuy);
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.removeSeat(1);
    }

    // ─── M1: mainline contrast - refund leg clears latch, full recovery loop works ─

    function test_m1_mainline_latch_clears_after_refund_recovery_loop() public {
        TandaBillV2 bill = _mainBill();
        _initiateMain(bill, 100e6);
        assertTrue(bill.settlementInitiated(), "gate: round 1 initiated");

        vm.warp(block.timestamp + 72 hours + 1); // V2 MAX_HOLD = 72h
        vm.prank(owner);
        bill.refundSettlement(0);

        // V2:484 tail: _allSettlementsDrained -> settlementInitiated = false.
        assertFalse(bill.settlementInitiated(), "LATCH-2: refund clears the freeze on mainline");

        // Full recovery loop: roster correctable again, then round 2 settles cleanly.
        vm.prank(owner);
        bill.addSeat(newGuy);
        _initiateMain(bill, 50e6);
        assertTrue(bill.settlementInitiated(), "round 2 re-arms the freeze");
    }

    // ─── M2: mainline contrast - claim leg clears once every share is claimed ─────

    function test_m2_mainline_latch_clears_after_full_claims() public {
        TandaBillV2 bill = _mainBill();
        _initiateMain(bill, 100e6);

        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.warp(block.timestamp + 1 hours + 1); // V2 SETTLEMENT_WINDOW = 1h
        vm.prank(carol);
        bill.executeSettlement(0);

        assertTrue(bill.settlementInitiated(), "execute alone does not drain (pull model: claims pending)");

        vm.prank(owner); bill.claimSettlement(0);
        assertTrue(bill.settlementInitiated(), "half-claimed: not drained yet");
        vm.prank(alice); bill.claimSettlement(0);

        assertFalse(bill.settlementInitiated(), "LATCH-2: last claim clears the freeze");
        vm.prank(owner);
        bill.addSeat(newGuy); // roster re-opened
    }
}
