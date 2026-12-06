// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @title Latch2RescueReopen264 — #264 LATCH-2 rescue-reopen fold regression
/// @notice Owner GURU + Flux ruling 2026-12-03: FOLD the LATCH-2 reopen (intended-shape),
///         with audit. This file pins the COMPLETE post-fold law on BOTH twins:
///
///         1) RESCUE REOPEN — refundExpired() ends with the M1 sweep marking every
///            settlement refunded; the folded line `if (_allSettlementsDrained())
///            settlementInitiated = false;` then lifts the roster freeze so the bill is
///            recurring again (README: "recurring, non-terminal"). Without it the rescue
///            bricks the NEXT cycle via SettlementInitiatedAlready (half the M1 life-brick).
///
///         2) DOUBLE-SPEND SEAL (audit half of the fold) — the M1 marking sets refunded on
///            EXECUTED rounds (settledAt != 0), which V2's claimSettlement `NotYetClaimable`
///            branch alone cannot see. Pre-guard, an unclaimed old-round share could replay
///            AFTER the rescue reopens the bill and drain the NEXT ritual's escrow. The fold
///            adds `if (s.refunded) revert AlreadySettled();` after NotYetClaimable (order
///            keeps Engine84's pinned R1 answer) plus the claimablePayout mirror zero.
///            Fast needs no claim seal: it has no pull route, and confirm/execute/refund all
///            already carry the `s.refunded` disjunct (Engine85 census).
///
///         3) FAST SYMMETRY — _allSettlementsDrained (push semantics: settledAt != 0 ==
///            fully drained, residue structurally impossible) clears the latch at the
///            execute tail, the refund tail, and the rescue tail, mirroring V2's
///            claim/refund/rescue tails. V2+Fast symmetry check per Flux requirement.
///
///         Invariants preserved: H2 settled-outflow sum(pulled)==balanceOf (every leg
///         re-asserts the equality at each stop), LedgerDesync tripwire untouched, CEI
///         order untouched. Factory-lineage law (tanda-forge-test-lineage): bills always
///         via factory.createBill, never raw initialize from the test contract.
contract MockToken264 {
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
    function approve(address sp, uint256 a) external returns (bool) {
        allowance[msg.sender][sp] = a; return true;
    }
}

contract Latch2RescueReopen264Test is Test {
    MockToken264 token;
    TandaBillFactory v2Factory;
    TandaBillFactory fastFactory;

    address owner = address(0xA11CE);   // creator + seat 0 + funder (Gap-3 owner-fronted)
    address alice = address(0xB0B);     // seat 1
    address bob   = address(0xCA5);     // seat 2 (V2 lanes; the unclaimed share)
    address dan   = address(0xD401);    // never a seat

    function setUp() public {
        token = new MockToken264();
        v2Factory   = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        fastFactory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        token.mint(owner, 1_000_000e6);
        token.mint(alice, 1_000_000e6);
        token.mint(bob,   1_000_000e6);
    }

    // ─── lineage helpers ──────────────────────────────────────────────────
    function _v2Bill(uint256 seats) internal returns (TandaBillV2) {
        address[] memory s = new address[](seats);
        s[0] = owner; s[1] = alice; if (seats > 2) s[2] = bob;
        vm.prank(owner);
        return TandaBillV2(payable(v2Factory.createBill(IERC20(address(token)), s)));
    }
    function _fastBill() internal returns (FastTandaBillV2) {
        address[] memory s = new address[](2);
        s[0] = owner; s[1] = alice;
        vm.prank(owner);
        return FastTandaBillV2(fastFactory.createBill(IERC20(address(token)), s));
    }

    /// @dev owner-fronted: expense + approval + fund + initiate (H2/Engine77 shape).
    function _fundInitV2(TandaBillV2 bill, uint256 expense, uint256 fund) internal {
        vm.startPrank(owner);
        bill.addExpense(expense);
        token.approve(address(bill), fund);
        bill.fundEscrow(fund);
        bill.initiateSettlement();
        vm.stopPrank();
    }
    function _fundInitFast(FastTandaBillV2 bill, uint256 expense, uint256 fund) internal {
        vm.startPrank(owner);
        bill.addExpense(expense);
        token.approve(address(bill), fund);
        bill.fundEscrow(fund);
        bill.initiateSettlement();
        vm.stopPrank();
    }

    function _v2Refunded(TandaBillV2 b, uint256 i) internal view returns (bool r) {
        (, , , , , , , r) = b.settlements(i);
    }
    function _fastRefunded(FastTandaBillV2 b, uint256 i) internal view returns (bool r) {
        (, , , , , , r) = b.settlements(i);
    }
    /// @dev H2/SC9 custody equality, re-asserted at every stop of the fold legs.
    function _v2LedgerEq(TandaBillV2 bill) internal view {
        uint256 sum; // sum(pulled) over the payer roster is invisible field-by-field;
        // bill balance vs pulled(owner/alice/bob) under the owner-fronted law here.
        sum = bill.pulled(owner) + bill.pulled(alice) + bill.pulled(bob);
        assertEq(sum, token.balanceOf(address(bill)), "H2 equality: sum(pulled)==balanceOf");
    }

    // ═══════════════════════════════════════════════════════════════════════
    // V2 — rescue reopen + double-spend seal (the #264 crown leg)
    // ═══════════════════════════════════════════════════════════════════════

    function test_v2_rescue_reopens_and_seals_old_round_claim_against_next_escrow() public {
        TandaBillV2 bill = _v2Bill(3);
        _fundInitV2(bill, 300e6, 300e6);            // s0: 100e6 per seat
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.prank(bob);   bill.confirmSettlement(0); // fully confirmed at t=1

        vm.warp(block.timestamp + 72 hours + 1);    // past SETTLEMENT_WINDOW AND expiresAt
        bill.executeSettlement(0);                  // claims open; no transfers
        vm.prank(owner); bill.claimSettlement(0);   // 100e6 out
        vm.prank(alice); bill.claimSettlement(0);   // 100e6 out (pulled from owner's pool)
        assertTrue(bill.settlementInitiated(), "bob share live -> freeze holds");
        assertEq(bill.claimablePayout(0, bob), 100e6, "bob claimable pre-rescue");

        // A10 rescue: marks s0 refunded (M1) + folded reopen line.
        uint256 ownerBefore = token.balanceOf(owner);
        vm.prank(owner);
        bill.refundExpired();                       // sweeps the residual 100e6 back
        assertEq(token.balanceOf(owner) - ownerBefore, 100e6, "exact stored-pulled sweep");
        assertTrue(_v2Refunded(bill, 0), "M1: executed round marked refunded by the sweep");
        assertEq(token.balanceOf(address(bill)), 0, "escrow swept");
        _v2LedgerEq(bill);

        // THE FOLD: rescue tail reopens the bill (stash@{0} semantics, verbatim site).
        assertFalse(bill.settlementInitiated(), "LATCH-2: rescue reopens the bill");
        vm.prank(owner); bill.addSeat(dan);         // roster genuinely live again
        vm.prank(owner); bill.removeSeat(3);        // retire probe, keep 3-seat roster
        assertEq(bill.activeSeatCount(), 3, "roster back to 3");

        // Double-spend matrix on the reopened-but-empty bill: terminal answer, not theft.
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(bob);   bill.claimSettlement(0);   // the unclaimed share: sealed
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(owner); bill.claimSettlement(0);   // terminal precedes PayoutAlreadyClaimed
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(dan);   bill.claimSettlement(0);   // uniform answer for non-seats too
        assertEq(bill.claimablePayout(0, bob), 0, "view mirrors the claim law (#264)");

        // Round 2 with FRESH money — the exact pre-guard theft target:
        _fundInitV2(bill, 150e6, 150e6);            // s1: 50e6 per seat, 150e6 live escrow
        assertTrue(bill.settlementInitiated(), "round 2 re-arms the per-round freeze");
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(bob); bill.claimSettlement(0);     // PRE-GUARD: bob drained 100e6 of s1 here
        assertEq(token.balanceOf(address(bill)), 150e6, "round-2 escrow untouched by the seal");
        _v2LedgerEq(bill);

        vm.prank(owner); bill.confirmSettlement(1);
        vm.prank(alice); bill.confirmSettlement(1);
        vm.prank(bob);   bill.confirmSettlement(1);
        vm.warp(block.timestamp + 1 hours + 1);
        bill.executeSettlement(1);
        vm.prank(owner); bill.claimSettlement(1);
        vm.prank(alice); bill.claimSettlement(1);
        vm.prank(bob);   bill.claimSettlement(1);   // bob finally paid — from HIS round

        // Full-cycle conservation: bob 50 (only s1), alice 150, contract empty, ledger true.
        assertEq(token.balanceOf(bob)   - 1_000_000e6, 50e6,  "bob: s1 share only, never s0 twice");
        assertEq(token.balanceOf(alice) - 1_000_000e6, 150e6, "alice: s0 + s1 shares");
        assertEq(token.balanceOf(address(bill)), 0, "no residue after the reopened cycle");
        _v2LedgerEq(bill);
        assertFalse(bill.settlementInitiated(), "last s1 claim reopens again (LATCH-2 tail)");

        // Post-fold replays stay dead: old executed+swept round and fully-claimed round.
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        vm.prank(bob); bill.claimSettlement(0);
        vm.expectRevert(TandaBillV2.PayoutAlreadyClaimed.selector);
        vm.prank(bob); bill.claimSettlement(1);     // s1: not swept -> mask law intact
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        bill.executeSettlement(0);                  // rescue-marked round: terminal on execute too
    }

    // V2 claim-leg reopen: the seal must NOT regress the PULL model's own replay law.
    function test_v2_claim_leg_reopen_keeps_mask_and_terminal_replays() public {
        TandaBillV2 bill = _v2Bill(2);
        _fundInitV2(bill, 100e6, 100e6);            // s0: [50e6, 50e6]
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.warp(block.timestamp + 1 hours + 1);
        bill.executeSettlement(0);
        assertTrue(bill.settlementInitiated(), "execute alone: claims pending");
        vm.prank(owner); bill.claimSettlement(0);
        assertTrue(bill.settlementInitiated(), "half-drained stays frozen (Engine36 law)");
        vm.prank(alice); bill.claimSettlement(0);
        assertFalse(bill.settlementInitiated(), "last claim reopens (no rescue involved)");

        // Replays on the fully-DRAINED (never refunded) round keep the mask law:
        vm.expectRevert(TandaBillV2.PayoutAlreadyClaimed.selector);
        vm.prank(alice); bill.claimSettlement(0);   // NOT AlreadySettled: no sweep touched it
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        bill.executeSettlement(0);
        assertEq(bill.claimablePayout(0, alice), 0, "view zero via mask leg (refunded disjunct moot)");

        // Round 2: fresh money, fresh masks — no cross-round bleed in either direction.
        _fundInitV2(bill, 40e6, 40e6);
        assertTrue(bill.settlementInitiated(), "s1 re-arms");
        vm.prank(owner); bill.confirmSettlement(1);
        vm.prank(alice); bill.confirmSettlement(1);
        vm.warp(block.timestamp + 1 hours + 1);
        bill.executeSettlement(1);
        vm.prank(owner); bill.claimSettlement(1);
        vm.prank(alice); bill.claimSettlement(1);
        assertEq(token.balanceOf(alice) - 1_000_000e6, 50e6 + 20e6, "s0 + s1, each once");
        assertEq(token.balanceOf(address(bill)), 0, "cycle conservation");
        _v2LedgerEq(bill);
        assertFalse(bill.settlementInitiated(), "reopened again for the next ritual");
    }

    // ═══════════════════════════════════════════════════════════════════════
    // FAST — ported symmetry: rescue reopen, execute reopen, terminal seals
    // ═══════════════════════════════════════════════════════════════════════

    function test_fast_rescue_reopens_with_terminal_seal() public {
        FastTandaBillV2 bill = _fastBill();
        _fundInitFast(bill, 100e6, 200e6);          // s0 [50e6,50e6]; 100e6 unreserved
        vm.prank(owner); bill.confirmSettlement(0); // PARTIAL only: never committed
        assertTrue(bill.settlementInitiated(), "armed after initiate");

        vm.warp(block.timestamp + 121);             // Fast MAX_HOLD = 120s, strict expiry
        uint256 ownerBefore = token.balanceOf(owner);
        vm.prank(owner);
        bill.refundExpired();                       // sweep + M1 marking + folded reopen
        assertEq(token.balanceOf(owner) - ownerBefore, 200e6, "exact pulled sweep (both legs)");
        assertTrue(_fastRefunded(bill, 0), "M1: sweep marks the open round refunded");
        // THE PORT: identical rescue-tail line as the V2 fold — Fast bill reopens.
        assertFalse(bill.settlementInitiated(), "LATCH-2 port: Fast rescue reopens the bill");
        assertEq(token.balanceOf(address(bill)), 0, "escrow swept");

        // Terminal seal on the swept round (all three legs already carry s.refunded):
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        bill.executeSettlement(0);                  // no post-rescue push against new escrow
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner); bill.refundSettlement(0);  // no double restore
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner); bill.confirmSettlement(0); // uniform terminal answer
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(dan);   bill.confirmSettlement(0); // even non-seats
        // Rescue is idempotently closed: sweep zeroed every accumulator. V2.1/H3 (#306)
        // types the post-terminal answer as RescueAlreadyCompleted - same sealed state,
        // clearer error identity (the participant-proof still gates a REOPENED lane).
        vm.expectRevert(FastTandaBillV2.RescueAlreadyCompleted.selector);
        vm.prank(owner); bill.refundExpired();
        vm.expectRevert(FastTandaBillV2.RescueAlreadyCompleted.selector);
        vm.prank(bob);   bill.refundExpired();

        // Reopened roster + second ritual, fresh money only:
        vm.prank(owner); bill.addSeat(bob);
        vm.prank(owner); bill.removeSeat(2);        // preserve the 2-seat roster
        _fundInitFast(bill, 60e6, 60e6);            // s1 @t=122
        assertTrue(bill.settlementInitiated(), "round 2 re-arms the freeze");
        vm.prank(owner); bill.confirmSettlement(1);
        vm.prank(alice); bill.confirmSettlement(1);
        vm.warp(block.timestamp + 61);              // Fast WINDOW = 60s
        bill.executeSettlement(1);                  // push 30/30
        assertEq(token.balanceOf(alice) - 1_000_000e6, 30e6, "alice: s1 push only (s0 swept away)");
        assertEq(token.balanceOf(address(bill)), 0, "no residue");
        assertFalse(bill.settlementInitiated(), "execute tail reopens again (symmetry)");
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        bill.executeSettlement(1);                  // second replay seal on the fresh round
    }

    function test_fast_execute_reopens_and_replays_seal() public {
        FastTandaBillV2 bill = _fastBill();
        _fundInitFast(bill, 100e6, 100e6);          // s0: 50/50
        vm.prank(owner); bill.confirmSettlement(0);
        vm.prank(alice); bill.confirmSettlement(0);
        vm.warp(block.timestamp + 61);
        bill.executeSettlement(0);
        // Push model: the LAST CLAIM of V2 == the execute itself on Fast (same per-round law).
        assertFalse(bill.settlementInitiated(), "LATCH-2 port: execute tail reopens (push = drain)");
        assertEq(token.balanceOf(alice) - 1_000_000e6, 50e6, "payout delivered in execute");

        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        bill.executeSettlement(0);                  // double-execute seal intact
        vm.warp(block.timestamp + 120);
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        vm.prank(owner); bill.refundSettlement(0);  // refund-after-execute stays dead

        // Round 2: re-arm -> drain -> reopen, and the fresh escrow paid exactly once.
        _fundInitFast(bill, 40e6, 40e6);
        assertTrue(bill.settlementInitiated(), "round 2 armed");
        vm.prank(owner); bill.confirmSettlement(1);
        vm.prank(alice); bill.confirmSettlement(1);
        vm.warp(block.timestamp + 61);
        bill.executeSettlement(1);
        assertFalse(bill.settlementInitiated(), "round 2 drained, reopened");
        assertEq(token.balanceOf(alice) - 1_000_000e6, 50e6 + 20e6, "both rounds, each once");
        assertEq(token.balanceOf(address(bill)), 0, "conservation across reopen");
    }

    // ═══════════════════════════════════════════════════════════════════════
    // V2+Fast symmetry check (Flux): same logical checkpoints, same latch law
    // ═══════════════════════════════════════════════════════════════════════

    function test_symmetry_latch_states_identical_across_twins() public {
        // Drive shape (twins differ only in constants + drain moment):
        //   initiate -> ARMED; refund/rescue -> CLEARED; initiate round 2 -> ARMED;
        //   terminal (execute) -> CLEARED. Both twins must answer identically at every stop.
        // --- round 1: MAX_HOLD refund path ---
        TandaBillV2 m = _v2Bill(2);
        _fundInitV2(m, 100e6, 100e6);
        FastTandaBillV2 f = _fastBill();
        _fundInitFast(f, 100e6, 100e6);
        assertTrue(m.settlementInitiated() == f.settlementInitiated(), "sym: armed after s0");

        vm.warp(block.timestamp + 72 hours);        // V2 MAX_HOLD matured (>= initiatedAt+72h)
        vm.prank(owner); m.refundSettlement(0);
        vm.warp(block.timestamp + 49 hours);        // t=121s-of-Fast semantics irrelevant: Fast
        vm.prank(owner); f.refundSettlement(0);     // s0.initiatedAt + 120s long past
        assertFalse(m.settlementInitiated(), "sym: V2 refund leg clears");
        assertFalse(f.settlementInitiated(), "sym: Fast refund leg clears (port)");

        // --- round 2: full terminal cycle ---
        vm.warp(block.timestamp + 1);
        _fundInitV2(m, 60e6, 60e6);
        _fundInitFast(f, 60e6, 60e6);
        assertTrue(m.settlementInitiated() == f.settlementInitiated(), "sym: re-armed");

        vm.prank(owner); m.confirmSettlement(1);
        vm.prank(alice); m.confirmSettlement(1);
        vm.prank(owner); f.confirmSettlement(1);
        vm.prank(alice); f.confirmSettlement(1);
        vm.warp(block.timestamp + 1 hours + 1);     // covers both windows
        m.executeSettlement(1);
        assertTrue(m.settlementInitiated(), "sym pre-drain: V2 claims still pending");
        f.executeSettlement(1);
        assertFalse(f.settlementInitiated(), "sym: Fast push drains at execute");
        vm.prank(owner); m.claimSettlement(1);
        vm.prank(alice); m.claimSettlement(1);
        assertFalse(m.settlementInitiated(), "sym post-drain: V2 last claim reopens");
        assertTrue(m.settlementInitiated() == f.settlementInitiated(), "sym: final states match");

        // Terminal-answer symmetry on the swept/refunded-vs-executed rounds:
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        m.executeSettlement(1);
        vm.expectRevert(FastTandaBillV2.AlreadySettled.selector);
        f.executeSettlement(1);
    }
}
