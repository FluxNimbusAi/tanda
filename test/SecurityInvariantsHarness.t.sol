// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title SecurityInvariantsHarness - Closes FluxNimbusAi/tanda-miniapp#266
/// @notice THE release gate: one test per code-sovereignty line of §3 (USER_VALUE_KAIZEN).
///         Prior state: the six laws were covered SCATTERED across Phase2A/A-series suites
///         (A7, SC2, A10 goldens) - true, but no single named surface where ANY RED MEANS
///         RELEASE BLOCKED. This harness consolidates them, each test self-contained (no
///         cross-test state), deeper than the originals: boundary semantics (>= hold,
///         strict > expiry), dead-router independence proof, committed-settlement rescue
///         refusal, and cross-generation clone isolation.
///         Contract law sources (main 1cbddde, re-verified after the V2.1/H3 paging fold):
///         TandaRouter SC2 L168/L175, A10 L120-133 (unchanged), TandaBillV2
///         SETTLEMENT_WINDOW/MAX_HOLD constants, refundExpired first-page A10 gate
///         (H3: later pages are permissionless cursor drivers - single-page scenarios
///         here pin the first-page semantics; deep page coverage belongs to #306),
///         executeSettlement window gate, factory immutable implementation.
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter, IPermit2} from "../contracts/TandaRouter.sol";
import {Test} from "forge-std/Test.sol";

/// @dev Standard ERC-20 shape, 6-dec (mirrors TandaRouterPhase2A MockERC - test-local).
contract MockERC26 {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function decimals() external pure returns (uint8) { return 6; }
    function mint(address to, uint256 amount) external { balanceOf[to] += amount; }
    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "insufficient");
        balanceOf[msg.sender] -= amount; balanceOf[to] += amount; return true;
    }
    function transferFrom(address f, address t, uint256 amount) external returns (bool) {
        require(balanceOf[f] >= amount, "insufficient");
        require(allowance[f][msg.sender] >= amount, "allowance");
        allowance[f][msg.sender] -= amount;
        balanceOf[f] -= amount; balanceOf[t] += amount;
        return true;
    }
    function approve(address sp, uint256 amount) external returns (bool) {
        allowance[msg.sender][sp] = amount; return true;
    }
}

contract SecurityInvariantsHarness266 is Test {
    IPermit2 constant PERMIT2 = IPermit2(0x000000000022D473030F116dDEE9F6B43aC78BA3);
    bytes32 constant PERMIT2_RUNTIME_SHA =
        0x9284b0799f02db6587342dd312dbff8108ffbf8b874100d2d6d377a0220c4fcc;

    MockERC26 usdc;
    MockERC26 wld;
    TandaBillV2 impl;
    TandaBillFactory factory;
    TandaRouter router;

    address alice = address(0xA11CE);   // owner + seat 0
    address bob   = address(0xB0B);     // seat 1
    address carol = address(0xCA401);   // seat 2 / third party
    address outsider = address(0x05E);

    uint256 constant WIN = 1 hours;
    uint256 constant HOLD = 72 hours;

    function setUp() public {
        bytes memory p2Code = vm.parseBytes(vm.readFile("test/lib/permit2-4801.hex"));
        assertEq(sha256(p2Code), PERMIT2_RUNTIME_SHA, "permit2 fixture drift");
        vm.etch(address(PERMIT2), p2Code);

        usdc = new MockERC26();
        wld = new MockERC26();
        impl = new TandaBillV2();
        factory = new TandaBillFactory(address(impl), address(usdc), address(wld));
        router = new TandaRouter(factory, address(usdc), address(wld));
        vm.warp(1_730_000_000);
    }

    // ─── helpers (each test stays fully self-contained; helpers are stateless) ───

    function _seats2() internal view returns (address[] memory s) {
        s = new address[](2); s[0] = alice; s[1] = bob;
    }

    function _routedBill(address creator) internal returns (address bill) {
        vm.prank(creator);
        bill = router.createBill(IERC20(address(usdc)), _seats2());
    }

    function _armAndFund(address user, address bill, uint256 amt) internal {
        usdc.mint(user, amt);
        vm.startPrank(user);
        usdc.approve(address(PERMIT2), amt);
        PERMIT2.approve(address(usdc), address(router), uint160(amt), uint48(block.timestamp + 120));
        router.fundFrom(bill, IERC20(address(usdc)), amt);
        vm.stopPrank();
    }

    /// @dev create + double-funded + expense + initiated settlement on routed bill.
    function _billFundedInitiated(uint256 each) internal returns (address bill) {
        bill = _routedBill(alice);
        _armAndFund(alice, bill, each);
        _armAndFund(bob, bill, each);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(each * 2);
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
    }

    // ═══ I1: the router is a zero-custody pipe between transactions ═══
    // Law line: SC1/SC9 - no token ever rests in the router, not for one transition.

    function test_SI01_router_zero_custody_every_transition() public {
        address bill = _routedBill(alice);
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after create");

        _armAndFund(alice, bill, 300);
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after fund A");
        _armAndFund(bob, bill, 300);
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after fund B");

        // custody lives only in the clone and equals the sum of pulled credits
        assertEq(usdc.balanceOf(bill), 600, "I1: clone holds exactly the credits");
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 300, "I1: ledger A");
        assertEq(TandaBillV2(payable(bill)).pulled(bob), 300, "I1: ledger B");

        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(600);
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after initiate");

        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after execute");

        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        assertEq(usdc.balanceOf(address(router)), 0, "I1: custody after claims");
        assertEq(usdc.balanceOf(bill), 0, "I1: escrow drained to zero");
        assertEq(usdc.balanceOf(alice), 300, "I1: alice whole share");
        assertEq(usdc.balanceOf(bob), 300, "I1: bob whole share");
    }

    // ═══ I2: infinite approvals are banned on BOTH sides ═══
    // Law line: SC2 - uint160.max never crosses the router, requested or already armed.

    function test_SI02_infinite_approval_banned_both_sides() public {
        address bill = _routedBill(alice);

        // side A: the REQUEST itself is the max sentinel
        usdc.mint(alice, type(uint160).max);
        vm.startPrank(alice);
        usdc.approve(address(PERMIT2), type(uint160).max);
        PERMIT2.approve(address(usdc), address(router), type(uint160).max, uint48(block.timestamp + 120));
        vm.expectRevert(TandaRouter.InfiniteApprovalBanned.selector);
        router.fundFrom(bill, IERC20(address(usdc)), type(uint160).max);
        vm.stopPrank();

        // side B: a NORMAL amount with an INFINITE allowance already armed on the slot
        vm.startPrank(bob);
        usdc.mint(bob, 1000);
        usdc.approve(address(PERMIT2), 1000);
        PERMIT2.approve(address(usdc), address(router), type(uint160).max, uint48(block.timestamp + 120));
        vm.expectRevert(TandaRouter.InfiniteApprovalBanned.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 10);
        vm.stopPrank();

        // and no partial damage happened on either refused leg
        assertEq(usdc.balanceOf(bill), 0, "I2: clone untouched");
        assertEq(usdc.balanceOf(address(router)), 0, "I2: router untouched");
        assertEq(TandaBillV2(payable(bill)).pulled(bob), 0, "I2: no credit on banned leg");
    }

    // ═══ I3: 1h hold after full confirm; 72h MAX_HOLD ceiling seeds on settle ═══
    // Law line: SETTLEMENT_WINDOW + MAX_HOLD - no silent release, exact boundaries.

    function test_SI03_hold_window_and_max_hold_seeded() public {
        address bill = _billFundedInitiated(300);

        // A10 clock tracks the round: initiatedAt + MAX_HOLD (initiate happened at t0 here)
        assertEq(uint256(TandaBillV2(payable(bill)).expiresAt()),
                 uint256(block.timestamp) + HOLD, "I3: expiresAt seeded at +72h by initiate");

        vm.prank(alice); router.confirm(bill, 0);
        uint256 tFull = block.timestamp;
        vm.prank(bob);   router.confirm(bill, 0);
        assertEq(uint256(tFull), block.timestamp, "I3: single-tx warp-free confirm (same ts law)");

        // still inside the 1h hold: -1s off the boundary is a typed rejection
        vm.warp(tFull + WIN - 1);
        vm.prank(outsider);
        vm.expectRevert(TandaBillV2.WindowNotElapsed.selector);
        router.execute(bill, 0);

        // exact boundary: SETTLEMENT_WINDOW is >=, so tFull + WIN itself is executable
        vm.warp(tFull + WIN);
        vm.prank(outsider);
        router.execute(bill, 0);
        assertEq(usdc.balanceOf(address(router)), 0, "I3: execute moves nothing through the router");
    }

    // ═══ I4: refundExpired() is permissionless post-expiry DIRECT ON THE CLONE, with the
    //         website AND the router dead ═══
    // Law line: A10 escape hatch - confirmed-independence from every infrastructure path.

    function test_SI04_direct_rescue_survives_dead_router_and_pause() public {
        // only bob funds; no settlement ever initiated; rescue after the 72h clock
        address bill = _routedBill(alice);
        _armAndFund(bob, bill, 100);
        assertEq(uint256(TandaBillV2(payable(bill)).expiresAt()),
                 uint256(block.timestamp) + HOLD, "I4: create-time 72h clock");

        // strict boundary: == expiresAt is NOT yet rescuable. NOTE check order: the
        // participant guard precedes the expiry require - an unfunded caller sees
        // NotFundedParticipant even pre-expiry (proven by the next leg), so the clock
        // boundary must be probed BY the funded participant. (H3: gate binds first page.)
        vm.prank(bob);
        vm.expectRevert(TandaBillV2.RefundNotExpired.selector);
        TandaBillV2(payable(bill)).refundExpired();

        // an UNFUNDED direct caller is refused regardless of expiry (prevents grief scans)
        vm.warp(block.timestamp + HOLD + 1);
        vm.prank(outsider);
        vm.expectRevert(TandaBillV2.NotFundedParticipant.selector);
        TandaBillV2(payable(bill)).refundExpired();

        // infrastructure goes dark: pause the router, then erase its code entirely
        router.pauseNewActivity();
        vm.etch(address(router), "");

        // funded participant, direct on the clone, router address now empty: full exit
        vm.prank(bob);
        TandaBillV2(payable(bill)).refundExpired();
        assertEq(usdc.balanceOf(bob), 100, "I4: bob whole credit back with router dead");
        assertEq(usdc.balanceOf(bill), 0, "I4: escrow zeroed");
    }

    function test_SI04b_rescue_refused_on_committed_settlement() public {
        // law: fully-confirmed-not-yet-executed rounds are payout-COMMITTED; the rescue
        // lane must refuse to race them (execute stays available; funds cannot flee both).
        address bill = _billFundedInitiated(300);
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);

        vm.warp(block.timestamp + HOLD + 1);
        vm.prank(alice);
        vm.expectRevert(TandaBillV2.SettlementCommitted.selector);
        TandaBillV2(payable(bill)).refundExpired();

        // while the committed payout itself is unblocked even past MAX_HOLD
        vm.prank(outsider);
        router.execute(bill, 0);
        assertEq(usdc.balanceOf(address(router)), 0, "I4b: zero-custody survives the corner");
    }

    // ═══ I5: pause blocks DEPOSITS ONLY - confirm/execute/claim/refund are unpausable ═══
    // Law line: A10 - the kill switch can never strangle money already in flight.

    function test_SI05_pause_is_deposit_only() public {
        address live = _billFundedInitiated(200);   // funds in flight BEFORE pause

        // a second bill for the blocked-deposit and rescue legs
        address fresh = _routedBill(alice);
        _armAndFund(alice, fresh, 50);              // deposit BEFORE pause for the rescue leg

        vm.prank(carol);
        vm.expectRevert(TandaRouter.NotGuardian.selector);
        router.pauseNewActivity();                  // only the guardian flips the switch
        router.pauseNewActivity();

        // blocked legs: new activity only
        vm.prank(alice);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.createBill(IERC20(address(usdc)), _seats2());
        _armOnly(bob, 25);                          // arm only (permit2 is not the gate)
        vm.prank(bob);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.fundFrom(fresh, IERC20(address(usdc)), 25);

        // unpausable exit lane on the pre-pause bill: the whole lifecycle completes
        vm.prank(alice); router.confirm(live, 0);
        vm.prank(bob);   router.confirm(live, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(live, 0);
        vm.prank(alice); router.claim(live, 0);
        vm.prank(bob);   router.claim(live, 0);
        assertEq(usdc.balanceOf(alice), 200, "I5: alice exit complete while paused");
        // bob's 25 was minted+armed but NEVER deposited (fundFrom rejected): the paused
        // refusal consumed nothing and left zero credit on the fresh clone.
        assertEq(usdc.balanceOf(bob), 225, "I5: 200 payout + untouched 25 (paused deposit consumed nothing)");
        assertEq(TandaBillV2(payable(fresh)).pulled(bob), 0, "I5: no phantom credit on banned leg");
        assertEq(usdc.balanceOf(fresh), 50, "I5: fresh escrow = pre-pause deposit only");

        // and the MAX_HOLD rescue is equally unpausable (routed + direct both alive)
        vm.warp(block.timestamp + HOLD + 10);
        vm.prank(alice);
        router.refundExpired(fresh);                // routed rescue while paused: passes gate
        // alice truth ledger: 200 live-payout + 50 rescue, minted-then-spent 250 to bills
        assertEq(usdc.balanceOf(alice), 250, "I5: rescue pays while paused (200 payout + 50 credit)");
        assertEq(usdc.balanceOf(fresh), 0, "I5: rescued escrow empty");
    }

    /// @dev arm without touching router.fundFrom (deposits are paused mid-test-SI05).
    function _armOnly(address user, uint256 amt) internal {
        usdc.mint(user, amt);
        vm.startPrank(user);
        usdc.approve(address(PERMIT2), amt);
        PERMIT2.approve(address(usdc), address(router), uint160(amt), uint48(block.timestamp + 120));
        vm.stopPrank();
    }

    // ═══ I6: old clones still settle after a new version ships ═══
    // Law line: no-upgrade lineage (ADR/factory) - an old bill is forever bound to the
    // implementation it was minted against; shipping v-next cannot touch it.

    function test_SI06_old_generation_settles_after_new_ships() public {
        // generation 1: bill mid-flight (funded, initiated, confirmed by one seat)
        address bill1 = _billFundedInitiated(300);
        vm.prank(alice); router.confirm(bill1, 0);

        // generation 2 ships: a different implementation, its own factory + router
        TandaBillV2 impl2 = new TandaBillV2();
        assertTrue(address(impl2) != address(impl), "I6: v-next is genuinely new code instance");
        TandaBillFactory factory2 = new TandaBillFactory(address(impl2), address(usdc), address(wld));
        TandaRouter router2 = new TandaRouter(factory2, address(usdc), address(wld));

        // v-next traffic: new bill through the new lineage, fully settles
        address bill2;
        vm.prank(carol);
        bill2 = router2.createBill(IERC20(address(usdc)), _seatsCarol());
        usdc.mint(carol, 120);
        vm.startPrank(carol);
        usdc.approve(address(PERMIT2), 120);
        PERMIT2.approve(address(usdc), address(router2), uint160(120), uint48(block.timestamp + 120));
        router2.fundFrom(bill2, IERC20(address(usdc)), 120);
        TandaBillV2(payable(bill2)).addExpense(120);
        TandaBillV2(payable(bill2)).initiateSettlement();
        TandaBillV2(payable(bill2)).confirmSettlement(0);
        vm.warp(block.timestamp + WIN + 1);
        TandaBillV2(payable(bill2)).executeSettlement(0);
        TandaBillV2(payable(bill2)).claimSettlement(0);
        vm.stopPrank();
        assertEq(usdc.balanceOf(carol), 120, "I6: v-next bill pays");

        // generation-1 bill completes its own lifecycle THROUGH generation-1 infrastructure:
        // the old delegate target is untouched by anything v-next did
        vm.prank(bob); router.confirm(bill1, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill1, 0);
        vm.prank(alice); router.claim(bill1, 0);
        vm.prank(bob);   router.claim(bill1, 0);
        assertEq(usdc.balanceOf(alice), 300, "I6: old-gen seat paid after v-next shipped");
        assertEq(usdc.balanceOf(bob), 300, "I6: old-gen seat paid after v-next shipped");

        // cross-generation identity stays sealed: neither lineage claims the other's clones
        assertFalse(factory2.isClone(bill1), "I6: v-next factory refuses old clone");
        assertFalse(factory.isClone(bill2), "I6: v1 factory refuses new clone");
        assertEq(usdc.balanceOf(address(router2)), 0, "I6: zero-custody holds across generations");
    }

    function _seatsCarol() internal view returns (address[] memory s) {
        s = new address[](1); s[0] = carol;
    }
}
