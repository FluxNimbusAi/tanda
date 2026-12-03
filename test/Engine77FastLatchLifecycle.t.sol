// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillV2} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @notice ENGINE-77 (card t_1ead50f0): cross-twin settlementInitiated lifecycle parity.
///         Structural finding (characterized here, fix-vs-hold = Flux decision,
///         precedent ENGINE-71/73 A/B):
///           - Fast: settlementInitiated = true is the ONLY write (Fast:327, initiateSettlement).
///             No clear exists anywhere: execute tail ends at emit (Fast:388-390), refund tail
///             ends at emit (Fast:403-406), and _allSettlementsDrained was never ported.
///           - Mainline: clears at V2:466 (claim leg, all shares claimed) and V2:484
///             (refund leg) via _allSettlementsDrained (V2:494).
///           - Consequence: any Fast bill that survives round 1 (execute OR refund) keeps
///             addSeat (Fast:186) / removeSeat (Fast:201) frozen PERMANENTLY, while
///             initiateSettlement (Fast:290) remains guard-free, so round-2 settlements run
///             on an uncorrectable roster (e.g. a dead/blacklisted seat wallet can never be
///             rotated out via remove+re-add after refund - the exact scenario P0.1 fixed).
///           - Fast:184 comment claims "H-01/BS-3.2 (#185) parity: freeze mirrors mainline" -
///             the mirror is missing its unfreeze half. These goldens pin current behavior so
///             any future port change must consciously break them.
///         Cells: F1 refund-leg permanence, F2 execute-leg permanence,
///         F3 split-brain round-2 (settlement open / roster frozen),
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

    // ─── F1: refund leg - Fast freeze is PERMANENT (pin of current behavior) ───────

    function test_f1_fast_freeze_permanent_after_refund() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        assertTrue(bill.settlementInitiated(), "gate: round 1 initiated");

        vm.warp(block.timestamp + 121); // Fast MAX_HOLD = 120s
        vm.prank(owner);
        bill.refundSettlement(0);

        (,,,,,, bool refunded0) = bill.settlements(0);
        assertTrue(refunded0, "refund landed");
        assertEq(token.balanceOf(owner), 10_000e6, "owner got 100e6 back");

        // THE PIN: unlike mainline V2:484, Fast has NO drain-reset after refund.
        assertTrue(bill.settlementInitiated(), "DEFECT PIN: settlementInitiated still true post-refund");
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.addSeat(newGuy);
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.removeSeat(0);
    }

    // ─── F2: execute leg - same permanence on the success path ─────────────────────

    function test_f2_fast_freeze_permanent_after_full_execute() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        _confirmFast(bill);
        vm.prank(carol);
        bill.executeSettlement(0);

        (, uint64 settledAt0, , , , , ) = bill.settlements(0);
        assertTrue(settledAt0 != 0, "round 1 executed");
        assertEq(token.balanceOf(alice), 10_000e6 + 50e6, "seat paid out (push model)");

        assertTrue(bill.settlementInitiated(), "PIN: no clear on the execute path either");
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.addSeat(newGuy);
    }

    // ─── F3: split-brain - round-2 settlement allowed while roster stays frozen ────

    function test_f3_fast_round2_initiate_allowed_while_seats_frozen() public {
        FastTandaBillV2 bill = _fastBill();
        _initiateFast(bill, 100e6);
        vm.warp(block.timestamp + 121);
        vm.prank(owner);
        bill.refundSettlement(0);

        // initiateSettlement (Fast:290) has NO settlementInitiated guard -> round 2 opens...
        _initiateFast(bill, 50e6);
        assertEq(bill.escrowBalance(), 0, "round-2 unsettled total consumed the fresh 50e6");
        assertEq(token.balanceOf(address(bill)), 50e6, "round-2 escrow live");

        // ...while the roster can never be corrected (dead seat from round 1 unremovable).
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.addSeat(newGuy);
        vm.expectRevert(FastTandaBillV2.SettlementInitiatedAlready.selector);
        vm.prank(owner); bill.removeSeat(0);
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
