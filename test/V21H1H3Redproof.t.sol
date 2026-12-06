// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillV2} from "../contracts/TandaBillV2.sol";
import {IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// Mock 6-dec token (USDC shape), same pattern as MockToken85.
contract MockTokenR21 {
    string public name = "Mock USDC"; string public symbol = "mUSDC"; uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function mint(address to, uint256 a) external { balanceOf[to] += a; }
    function transfer(address to, uint256 a) external returns (bool) {
        require(balanceOf[msg.sender] >= a, "insufficient");
        balanceOf[msg.sender] -= a; balanceOf[to] += a; return true;
    }
    function transferFrom(address f, address t, uint256 a) external returns (bool) {
        require(balanceOf[f] >= a && allowance[f][msg.sender] >= a, "insufficient");
        allowance[f][msg.sender] -= a; balanceOf[f] -= a; balanceOf[t] += a; return true;
    }
    function approve(address s, uint256 a) external returns (bool) { allowance[msg.sender][s] = a; return true; }
}

/// @title V2.1 redproof gate — vectors H1-A/H1-B/H3-A/H3-B from
///        bridge/HARLEY_REDPROOF_H1_H3_R2_20261206.md (blob 6e286bf4...ae88a | Bytes:4096)
///        against merge-gate contract on #305/#306 (Flux ADJUDICATED PASS + H1/H3 ruling).
///        These MUST fail pre-fix (strict-equality brick + unbounded single-call sweep)
///        and pass post-fix (min()-drawdown, page cursor, push cap).
contract V21H1H3RedproofTest is Test {
    MockTokenR21 token;
    TandaBillFactory factory;
    address owner = address(0xA11CE);

    function setUp() public {
        factory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        token = new MockTokenR21();
    }

    function _fund(address who, uint256 amt) internal {
        token.mint(who, amt);
        vm.startPrank(who);
        token.approve(address(lastBill), amt);
        lastBill.fundEscrow(amt);
        vm.stopPrank();
    }
    FastTandaBillV2 lastBill;

    function _bill() internal returns (FastTandaBillV2) {
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = makeAddr("alice");
        vm.prank(owner);
        lastBill = FastTandaBillV2(payable(factory.createBill(IERC20(address(token)), s)));
        vm.warp(1);
        return lastBill;
    }

    /// drive the page machine to completion; returns calls used
    function _drive(FastTandaBillV2 b) internal returns (uint256 calls) {
        _driveAs(b, owner);
    }

    function _driveAs(FastTandaBillV2 b, address firstActor) internal returns (uint256 calls) {
        vm.warp(uint256(b.expiresAt()) + 1);
        while (true) {
            if (calls == 0) vm.prank(firstActor); // first page needs a funded participant; later pages permissionless
            b.refundExpired();
            calls++;
            (,, , , bool done) = b.rescueState();
            if (done) break;
            require(calls < 40, "page machine not terminal");
        }
    }

    // ── H1-A: 1-wei dust surplus must NOT brick the rescue (pre-fix: LedgerDesync revert) ──
    function test_H1A_surplus_dust_does_not_brick_refundExpired() public {
        FastTandaBillV2 b = _bill();
        _fund(owner, 100); _fund(makeAddr("carol"), 50); // 150 escrow
        token.mint(address(b), 7);                                    // +7 custody surplus
        uint256 calls = _drive(b);
        assertEq(token.balanceOf(owner), 100, "legit payer 1 not refunded");
        assertEq(token.balanceOf(address(b)), 7, "dust lost - must remain skimmable");
        assertEq(b.escrowBalance(), 0, "ledger not closed");
        assertLt(calls, 40);
    }

    // ── H1-B: tolerance sweep + recurring reuse - dust never lost across cycles ──
    function test_H1B_survival_across_recurring_cycles() public {
        FastTandaBillV2 b = _bill();
        _fund(owner, 100);
        token.mint(address(b), 7);
        _drive(b);
        assertEq(token.balanceOf(address(b)), 7);
        // fresh money reopens the lane (bill is non-terminal); cycle 2 sweep runs with
        // surplus custody present - pre-fix equality would revert LedgerDesync again.
        address dan = makeAddr("dan");
        _fund(dan, 10);
        uint256 calls2 = _driveAs(b, dan);
        assertEq(token.balanceOf(dan), 10, "cycle-2 refund failed");
        assertEq(token.balanceOf(address(b)), 7, "dust must persist, never burned");
        assertLt(calls2, 40);
    }

    // ── H3-A: 500 x 1-wei fakers - per-call gas BOUNDED independent of N ──
    function test_H3A_per_call_gas_bounded() public {
        FastTandaBillV2 b = _bill();
        _fund(owner, 100);
        for (uint256 i = 0; i < 500; i++) _fund(makeAddr(string(abi.encodePacked("faker", i))), 1);
        vm.warp(uint256(b.expiresAt()) + 1);
        uint256 calls;
        uint256 worst;
        while (true) {
            if (calls == 0) vm.prank(owner);
            uint256 g0 = gasleft();
            b.refundExpired();
            uint256 used = g0 - gasleft();
            if (used > worst) worst = used;
            calls++;
            (,,,, bool done) = b.rescueState();
            if (done) break;
            require(calls < 40, "too many pages");
        }
        assertLt(worst, 5_000_000, "per-call gas not bounded by REFUND_PAGE");
        assertEq(token.balanceOf(address(b)), 0, "payers left unpaid");
    }

    // ── H3-B: cursor pagination - first-page gas N-independent, idempotent terminal ──
    function test_H3B_pagination_independent_of_n() public {
        FastTandaBillV2 b1 = _bill();
        _fund(owner, 100);
        for (uint256 i = 0; i < 40; i++) _fund(makeAddr(string(abi.encodePacked("a", i))), 1);
        vm.warp(uint256(b1.expiresAt()) + 1);
        vm.prank(owner); uint256 g0 = gasleft(); b1.refundExpired(); uint256 small = g0 - gasleft();

        // reset fixture bill for the large-N case (fresh bill via factory)
        vm.warp(1);
        setUp();
        FastTandaBillV2 b2 = _bill();
        _fund(owner, 100);
        for (uint256 i = 0; i < 400; i++) _fund(makeAddr(string(abi.encodePacked("b", i))), 1);
        vm.warp(uint256(b2.expiresAt()) + 1);
        vm.prank(owner); uint256 g1 = gasleft(); b2.refundExpired(); uint256 big = g1 - gasleft();
        // first page pays at most REFUND_PAGE payers in either bill -> near-equal cost
        assertApproxEqAbs(big, small, small / 2 + 20_000, "page cost scales with N");
        (,,,, bool done1) = b1.rescueState();
        if (!done1) { vm.prank(owner); b1.refundExpired(); (,,,, done1) = b1.rescueState(); assertTrue(done1, "b1 not terminal after extra page"); }
        vm.expectRevert(FastTandaBillV2.RescueAlreadyCompleted.selector);
        b1.refundExpired(); // idempotent terminal page - no re-emit, no re-pay
        (,,,, bool done2) = b1.rescueState();
        assertTrue(done2, "b1 never reached terminal page");
    }

    // ── push cap (#306 defense-in-depth) ──
    function test_H3_push_cap_bounded_roster() public {
        FastTandaBillV2 b = _bill();
        _fund(owner, 100);
        for (uint256 i = 0; i < 511; i++) _fund(makeAddr(string(abi.encodePacked("p", i))), 1);
        address over = makeAddr("overflow513");
        token.mint(over, 1);
        vm.startPrank(over);
        token.approve(address(b), 1);
        vm.expectRevert(FastTandaBillV2.PayerRosterFull.selector); // arm AFTER approve, on the pulling call
        b.fundEscrow(1);
        vm.stopPrank();
        (, uint256 pc,,,) = b.rescueState();
        assertEq(pc, 0);
    }

    // ── V2 twin parity: H1-A shape on TandaBillV2 ──
    function test_H1A_V2_twin_parity() public {
        TandaBillFactory f2 = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = makeAddr("alice2");
        vm.prank(owner);
        TandaBillV2 v2 = TandaBillV2(payable(f2.createBill(IERC20(address(token)), s)));
        vm.warp(1);
        token.mint(owner, 100);
        vm.startPrank(owner); token.approve(address(v2), 100); v2.fundEscrow(100); vm.stopPrank();
        token.mint(address(v2), 7);
        vm.warp(uint256(v2.expiresAt()) + 1);
        bool first = true;
        while (true) {
            if (first) { vm.prank(owner); first = false; }
            v2.refundExpired();
            (,,,, bool done) = v2.rescueState();
            if (done) break;
        }
        assertEq(token.balanceOf(owner), 100, "V2 twin: legit payer bricked by dust");
        assertEq(token.balanceOf(address(v2)), 7, "V2 twin: dust lost");
    }
}
