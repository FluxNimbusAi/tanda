// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice GURU_MASTER_DIRECTIVE_20261203 §3.4 gate 2 — LIVE World Chain Mainnet (480)
///         fork suite for the Phase 2A TandaRouter stack. Runs against the REAL Mainnet
///         USDC (0x79A0…24d1, 6 dec, 1,852 B), WLD (0x2cFc…3003, 18 dec, 5,076 B) and
///         Permit2 (0x…8BA3, 9,152 B) bytecode — sizes pinned below from eth_getCode
///         (Flux live verification 2026-12-03, re-measured in-lane the same day).
///
/// Run shape (the §3.4 fork leg; NOT part of the offline default lane):
///   RUN_480_FORK=1 forge test --match-contract Mainnet480ForkTest --fork-url <480-rpc> -vv
///   RPC resolution (shape-only env reads; no secret values anywhere):
///     WORLDCHAIN_480_RPC_URL override -> canonical keyless public
///     https://worldchain-mainnet.g.alchemy.com/public (same public-endpoint pattern the
///     repo already uses for 4801 in scripts/deploy_hardened_4801.py / services/*).
///   Without RUN_480_FORK=1 every test vm.skip()s, so the default `forge test` lane stays
///   network-independent and green (4801 stays the CI/proof plane per MAINNET_MASTER_PLAN).
///
/// Funding law: real Mainnet tokens cannot be minted by a test. Test actors are funded by
/// vm.prank TRANSFERS from live EOAs observed in recent on-chain Transfer logs (eth_getLogs,
/// 2026-12-03, block ~38486626, candidates filtered to code.length == 0 at probe time).
/// Whale liquidity is not ours — every funding step re-checks the live balance on the fork
/// and vm.skip()s honestly if a candidate has moved on.
import {TandaBillV2, IERC20, IPermit2Transfer} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter, IPermit2} from "../contracts/TandaRouter.sol";
import {Test} from "forge-std/Test.sol";

interface IERC20Meta {
    function decimals() external view returns (uint8);
    function balanceOf(address) external view returns (uint256);
    function allowance(address, address) external view returns (uint256);
    function transfer(address, uint256) external returns (bool);
    function approve(address, uint256) external returns (bool);
}

/// @dev Vendored forge-std Vm has no skip() declaration; forge 1.9 ships the cheatcode, so
///      call it through the cheatcode address directly (same-address contract trick).
interface IVmSkip {
    function skip(bool shouldSkip) external;
}

contract Mainnet480ForkTest is Test {
    // §3.3 canonical constants — the locked 4-ADDRESS Portal set (Guru Catch #1 X1+F18).
    address constant PERMIT2 = 0x000000000022D473030F116dDEE9F6B43aC78BA3;
    address constant USDC_480 = 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1;
    address constant WLD_480 = 0x2cFc85d8E48F8EAB294be644d9E25C3030863003;

    /// @dev Live EOA funding candidates (recent large Transfer recipients, EOA-verified at
    ///      probe time 2026-12-03). Balances are re-checked on the fork before use.
    address[4] internal usdcWhales = [
        0x3e2F43dE25f68da31894276bC9333DbB369525BD, address(0), address(0), address(0)
    ];
    address[4] internal wldWhales = [
        0x6d6679fF7975bF3C1887De8641bDac1aCc062C14,
        0xb3e8c75912438c2282e0aFA51B41Bff8E835Bc88,
        0x3D80B8237899d4B80555beDC4728F090595288f6,
        address(0)
    ];

    string constant RPC_DEFAULT = "https://worldchain-mainnet.g.alchemy.com/public";

    TandaBillV2 internal impl;
    TandaBillFactory internal factory;
    TandaRouter internal router;

    address internal alice = address(0xA11CE000000000000000000000000000000F01);
    address internal bob   = address(0xB0B00000000000000000000000000000000F02);
    address internal carol = address(0xCA401000000000000000000000000000000F03);
    address internal attacker = address(0xDEAD00000000000000000000000000000F04);
    address internal outsider = address(0xF005);

    uint256 internal constant H72 = 72 hours;
    uint256 internal constant WIN = 1 hours;

    event PulledRefunded(address indexed payer, uint256 amount);

    address constant VM_ADDR = 0x7109709ECfa91a80626fF3989D68f67F5b1DD12D; // forge cheatcode wallet

    function setUp() public {
        if (!vm.envOr("RUN_480_FORK", false)) {
            // Offline default lane: the whole fork file skips (network-independent goldens
            // live in test/TandaRouterPhase2A.t.sol against the same Permit2 runtime bytes).
            IVmSkip(VM_ADDR).skip(true);
            return;
        }
        vm.createSelectFork(vm.envOr("WORLDCHAIN_480_RPC_URL", RPC_DEFAULT));
        assertEq(block.chainid, 480, "must fork World Chain Mainnet 480");

        // Canonical constants gate (eth_getCode re-verification on THIS fork):
        assertEq(PERMIT2.code.length, 9152, "PERMIT2 9,152 B (byte-verified)");
        assertEq(USDC_480.code.length, 1852, "USDC 1,852 B (Flux-verified)");
        assertEq(WLD_480.code.length, 5076, "WLD 5,076 B (Flux-verified)");
        assertEq(uint256(uint8(IERC20Meta(USDC_480).decimals())), 6, "USDC 6 decimals");
        assertEq(uint256(uint8(IERC20Meta(WLD_480).decimals())), 18, "WLD 18 decimals");

        impl = new TandaBillV2();
        factory = new TandaBillFactory(address(impl), USDC_480, WLD_480);
        router = new TandaRouter(factory, USDC_480, WLD_480);
    }

    // ─── funding plumbing ───

    function _fundFromWhale(address token, address to, uint256 amount) internal returns (bool) {
        address[4] storage pool = token == USDC_480 ? usdcWhales : wldWhales;
        for (uint256 i = 0; i < pool.length; i++) {
            address w = pool[i];
            if (w == address(0)) continue;                    // unused slot
            if (w.code.length != 0) continue;                 // must be a prank-able EOA
            if (IERC20Meta(token).balanceOf(w) < amount) continue;
            vm.prank(w);
            if (IERC20Meta(token).transfer(to, amount)) return true;
        }
        return false;
    }

    /// @dev Fund two actors from live whales or skip the test honestly (no fabricated state).
    function _requireFunded(address token, uint256 amtAlice, uint256 amtBob) internal view {
        // caller has already transferred; this is a post-check helper
        assertTrue(IERC20Meta(token).balanceOf(alice) >= amtAlice, "alice funded");
        assertTrue(IERC20Meta(token).balanceOf(bob) >= amtBob, "bob funded");
    }

    // ─── bundle helpers (mirror the locked client leg-shape exactly) ───

    function _seats3() internal view returns (address[] memory s) {
        s = new address[](3); s[0] = alice; s[1] = bob; s[2] = carol;
    }
    function _seats2() internal view returns (address[] memory s) {
        s = new address[](2); s[0] = alice; s[1] = bob;
    }

    function _routedBill(address creator, address token, address[] memory seats) internal returns (address bill) {
        vm.prank(creator);
        bill = router.createBill(IERC20(address(token)), seats);
    }

    function _arm(address user, address token, uint256 amount, uint48 ttl) internal {
        vm.startPrank(user);
        IERC20Meta(token).approve(PERMIT2, amount);
        IPermit2(PERMIT2).approve(token, address(router), uint160(amount), uint48(block.timestamp + uint256(ttl)));
        vm.stopPrank();
    }

    function _fund(address user, address bill, address token, uint256 amount) internal {
        vm.prank(user);
        router.fundFrom(bill, IERC20(address(token)), amount);
    }

    // ═══ 0) canonical surface pins ═══════════════════════════════════════════

    function test_480_canonical_constants() public view {
        assertEq(router.PERMIT2(), PERMIT2);
        assertEq(router.USDC(), USDC_480);
        assertEq(router.WLD(), WLD_480);
        assertEq(factory.tokenA(), USDC_480);
        assertEq(factory.tokenB(), WLD_480);
        assertEq(uint256(router.MAX_TTL()), 300);
    }

    // ═══ 1) virgin wallet 3-leg USDC deposit -> confirm -> payout ════════════

    function test_480_virgin_3leg_usdc_lifecycle() public {
        if (!_fundFromWhale(USDC_480, alice, 1e6) || !_fundFromWhale(USDC_480, bob, 1e6)
            || !_fundFromWhale(USDC_480, carol, 1e6)) {
            IVmSkip(VM_ADDR).skip(true); // whales moved on — honest skip, no fabricated funds
            return;
        }
        _requireFunded(USDC_480, 1e6, 1e6);
        address bill = _routedBill(alice, USDC_480, _seats3());
        assertEq(IERC20Meta(USDC_480).allowance(alice, PERMIT2), 0, "virgin token allowance");

        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(3e6);
        _arm(alice, USDC_480, 1e6, 120); _fund(alice, bill, USDC_480, 1e6);
        _arm(bob, USDC_480, 1e6, 120);   _fund(bob, bill, USDC_480, 1e6);
        _arm(carol, USDC_480, 1e6, 120); _fund(carol, bill, USDC_480, 1e6);
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 3e6, "3-leg custody on REAL USDC");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 3e6);

        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.prank(carol); router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        vm.prank(carol); router.claim(bill, 0);
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 0, "escrow drained");
        // 3e6 / 3 with dust law: [1000001, 1000000, 1000000]? no — 3e6 divides exactly.
        assertEq(IERC20Meta(USDC_480).balanceOf(alice), 1e6);
        assertEq(IERC20Meta(USDC_480).balanceOf(bob), 1e6);
        assertEq(IERC20Meta(USDC_480).balanceOf(carol), 1e6);
    }

    // ═══ 2) virgin wallet 3-leg $WLD (18-dec) deposit -> confirm -> payout ═══

    function test_480_virgin_3leg_wld18_lifecycle() public {
        // 0.51 / 0.50 / 0.50 WLD over a 1.51e18 expense: 1-wei dust lands on seat 0.
        if (!_fundFromWhale(WLD_480, alice, 51e16) || !_fundFromWhale(WLD_480, bob, 50e16)
            || !_fundFromWhale(WLD_480, carol, 50e16)) {
            IVmSkip(VM_ADDR).skip(true);
            return;
        }
        address bill = _routedBill(alice, WLD_480, _seats3());
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(151e16);
        _arm(alice, WLD_480, 51e16, 120); _fund(alice, bill, WLD_480, 51e16);
        _arm(bob, WLD_480, 50e16, 120);   _fund(bob, bill, WLD_480, 50e16);
        _arm(carol, WLD_480, 50e16, 120); _fund(carol, bill, WLD_480, 50e16);
        assertEq(IERC20Meta(WLD_480).balanceOf(bill), 151e16, "18-dec custody exact");

        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.prank(carol); router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        vm.prank(carol); router.claim(bill, 0);
        assertEq(IERC20Meta(WLD_480).balanceOf(alice), 503333333333333334);
        assertEq(IERC20Meta(WLD_480).balanceOf(bob), 503333333333333333);
        assertEq(IERC20Meta(WLD_480).balanceOf(carol), 503333333333333333);
        assertEq(IERC20Meta(WLD_480).balanceOf(bill), 0);
    }

    // ═══ 3) repeat wallet 2-leg deposit (skip leg 1 cleanly) ═════════════════

    function test_480_repeat_wallet_two_leg() public {
        if (!_fundFromWhale(USDC_480, alice, 10e6)) { IVmSkip(VM_ADDR).skip(true); return; }
        address bill = _routedBill(alice, USDC_480, _seats2());
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(4e6);

        // Deposit #1: full 3-leg bundle.
        _arm(alice, USDC_480, 1e6, 120);
        _fund(alice, bill, USDC_480, 1e6);

        // Standing token-layer grant (session setup, NOT a deposit leg).
        vm.prank(alice);
        IERC20Meta(USDC_480).approve(PERMIT2, 5e6);
        uint256 l1 = IERC20Meta(USDC_480).allowance(alice, PERMIT2);

        // Deposit #2: legs 2+3 ONLY.
        vm.startPrank(alice);
        IPermit2(PERMIT2).approve(USDC_480, address(router), 1e6, uint48(block.timestamp + 120));
        router.fundFrom(bill, IERC20(address(USDC_480)), 1e6);
        vm.stopPrank();
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 2e6, "repeat deposit credited");
        assertEq(IERC20Meta(USDC_480).allowance(alice, PERMIT2), l1 - 1e6, "leg 1 never re-run");
    }

    // ═══ 4) rejection matrix on REAL bytecode: exp=0, ttl>300, uint160.max, spoof ═

    function test_480_rejections() public {
        if (!_fundFromWhale(USDC_480, alice, 2e6)) { IVmSkip(VM_ADDR).skip(true); return; }
        address bill = _routedBill(alice, USDC_480, _seats2());

        // expiration == 0 (never armed): typed reject.
        vm.startPrank(alice);
        IERC20Meta(USDC_480).approve(PERMIT2, 2e6);
        vm.expectRevert(TandaRouter.ZeroFuseRejected.selector);
        router.fundFrom(bill, IERC20(address(USDC_480)), 1e6);
        vm.stopPrank();

        // ttl > 300 s.
        vm.startPrank(alice);
        IPermit2(PERMIT2).approve(USDC_480, address(router), 1e6, uint48(block.timestamp + 3600));
        vm.expectRevert(TandaRouter.TtlTooLong.selector);
        router.fundFrom(bill, IERC20(address(USDC_480)), 1e6);
        vm.stopPrank();

        // uint160.max approval sentinel.
        vm.startPrank(alice);
        IPermit2(PERMIT2).approve(USDC_480, address(router), type(uint160).max, uint48(block.timestamp + 60));
        vm.expectRevert(TandaRouter.InfiniteApprovalBanned.selector);
        router.fundFrom(bill, IERC20(address(USDC_480)), 1e6);
        vm.stopPrank();

        // attacker-deployed spoof clone (same impl, no creation record):
        address spoof = makeSpoof(); // deploy BEFORE the revert-expectation frame
        vm.prank(attacker);
        vm.expectRevert(TandaRouter.NotVerifiedClone.selector);
        router.fundFrom(spoof, IERC20(address(USDC_480)), 1e6);

        // exact binding holds: a real 1e6 pull works and nets the slot to zero.
        _arm(alice, USDC_480, 1e6, 120);
        _fund(alice, bill, USDC_480, 1e6);
        assertEq(IPermit2(PERMIT2).allowance(alice, USDC_480, address(router)).amount, 0, "consume exact");
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 1e6);
    }

    function makeSpoof() internal returns (address spoof) {
        // raw EIP-1167 deploy of the same impl outside the production factory.
        bytes memory init = abi.encodePacked(
            hex"3d602d80600a3d3981f3363d3d373d3d3d363d73", address(impl),
            hex"5af43d82803e903d91602b57fd5bf3");
        assembly { spoof := create(0, add(init, 0x20), mload(init)) }
        require(spoof != address(0));
    }

    // ═══ 5) pause deposits -> confirm, claim, refund still succeed ═══════════

    function test_480_pause_deposits_still_confirm_claim_refund() public {
        if (!_fundFromWhale(USDC_480, alice, 3e6) || !_fundFromWhale(USDC_480, bob, 3e6)) {
            IVmSkip(VM_ADDR).skip(true); return;
        }
        address bill = _routedBill(alice, USDC_480, _seats2());
        _arm(alice, USDC_480, 1e6, 120); _fund(alice, bill, USDC_480, 1e6);
        _arm(bob, USDC_480, 1e6, 120);   _fund(bob, bill, USDC_480, 1e6);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(2e6);

        // A second funded bill for the refund-leg witness below.
        address refundBill = _routedBill(alice, USDC_480, _seats2());
        vm.prank(alice);
        TandaBillV2(payable(refundBill)).addExpense(1e6);
        _arm(alice, USDC_480, 1e6, 300); _fund(alice, refundBill, USDC_480, 1e6);

        router.pauseNewActivity();

        vm.prank(alice);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.createBill(IERC20(address(USDC_480)), _seats2());
        _arm(alice, USDC_480, 1e6, 120);
        vm.prank(alice);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.fundFrom(bill, IERC20(address(USDC_480)), 1e6);

        // exit lanes untouched:
        vm.prank(alice); TandaBillV2(payable(bill)).initiateSettlement();
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        assertEq(IERC20Meta(USDC_480).balanceOf(alice), 1e6 + 1e6, "claim under pause");

        vm.prank(alice);
        TandaBillV2(payable(refundBill)).initiateSettlement();
        vm.warp(block.timestamp + H72 + 1);
        uint256 pre = IERC20Meta(USDC_480).balanceOf(alice);
        vm.prank(alice);
        router.refund(refundBill, 0); // refund under pause: exact
        assertEq(IERC20Meta(USDC_480).balanceOf(alice) - pre, 1e6, "refund under pause");
    }

    // ═══ 6) MAX_HOLD expiry -> router refund AND direct-clone refundExpired ═══

    function test_480_expiry_router_refund_exact() public {
        if (!_fundFromWhale(USDC_480, alice, 1e6)) { IVmSkip(VM_ADDR).skip(true); return; }
        address bill = _routedBill(alice, USDC_480, _seats2());
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(1e6);
        _arm(alice, USDC_480, 1e6, 300);
        _fund(alice, bill, USDC_480, 1e6);
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.warp(block.timestamp + H72 + 1);
        uint256 pre = IERC20Meta(USDC_480).balanceOf(alice);
        vm.prank(alice);
        router.refund(bill, 0);
        assertEq(IERC20Meta(USDC_480).balanceOf(alice) - pre, 1e6, "router refund exact");
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 0);
    }

    function test_480_expiry_direct_clone_refundExpired_exact() public {
        // A10 self-rescue on REAL Mainnet tokens: two payers, 6-dec dust split (1/2/3 wei),
        // router paused — participants rescue EXACT stored pulled directly on the clone.
        if (!_fundFromWhale(USDC_480, alice, 10) || !_fundFromWhale(USDC_480, bob, 10)
            || !_fundFromWhale(USDC_480, carol, 10)) {
            IVmSkip(VM_ADDR).skip(true); return;
        }
        address bill = _routedBill(alice, USDC_480, _seats3());
        _arm(alice, USDC_480, 1, 300); _fund(alice, bill, USDC_480, 1);
        _arm(bob, USDC_480, 2, 300);   _fund(bob, bill, USDC_480, 2);
        _arm(carol, USDC_480, 3, 300); _fund(carol, bill, USDC_480, 3);
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 6, "6-wei escrow");
        router.pauseNewActivity();
        vm.warp(block.timestamp + H72 + 1);

        // carol (a funded participant) triggers; everyone gets their EXACT stored amounts
        // back — a recomputed 6/3 split would be [2,2,2] and LOSE the 1/3 asymmetry (A8).
        uint256 a0 = IERC20Meta(USDC_480).balanceOf(alice);
        uint256 b0 = IERC20Meta(USDC_480).balanceOf(bob);
        uint256 c0 = IERC20Meta(USDC_480).balanceOf(carol);
        vm.expectEmit(true, false, false, true);
        emit PulledRefunded(alice, 1);
        vm.prank(carol);
        TandaBillV2(payable(bill)).refundExpired();
        assertEq(IERC20Meta(USDC_480).balanceOf(alice) - a0, 1, "exact 1 wei");
        assertEq(IERC20Meta(USDC_480).balanceOf(bob) - b0, 2, "exact 2 wei");
        assertEq(IERC20Meta(USDC_480).balanceOf(carol) - c0, 3, "exact 3 wei");
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), 0, "clone empty, router never involved");
    }

    function test_480_virgin_smart_wallet_4leg_guest_portal_bundle() public {
        // Fund virgin from verified live Chain-480 USDC holder
        address virgin = makeAddr("virgin");
        address[] memory seats = new address[](2);
        seats[0] = virgin;
        seats[1] = bob;

        uint256 amount = 1e6;
        vm.prank(0xE741BC7c34758b4caE05062794E8Ae24978AF432);
        IERC20Meta(USDC_480).transfer(virgin, amount);

        // Create 2-seat bill and record ledger expense via virgin
        address bill = _routedBill(virgin, USDC_480, seats);
        vm.prank(virgin);
        TandaBillV2(payable(bill)).addExpense(amount * 2);

        // Pre-condition: no Permit2 allowance from virgin
        assertEq(IERC20Meta(USDC_480).allowance(virgin, PERMIT2), 0);

        // Prove omitting Leg 1 reverts: direct fundFrom without prior approve(PERMIT2) must revert
        vm.startPrank(virgin);
        IPermit2(PERMIT2).approve(USDC_480, address(router), uint160(amount), uint48(block.timestamp + 150));
        vm.expectRevert();
        router.fundFrom(bill, IERC20(address(USDC_480)), amount);
        vm.stopPrank();

        // Execute all 4 legs as virgin
        vm.startPrank(virgin);
        // Leg 1: approve Permit2 to spend USDC from virgin
        IERC20Meta(USDC_480).approve(PERMIT2, amount);
        // Leg 2: Permit2 approve router to pull USDC on behalf of virgin
        IPermit2(PERMIT2).approve(USDC_480, address(router), uint160(amount), uint48(block.timestamp + 150));
        // Leg 3: router pulls USDC from virgin via Permit2 and funds the bill
        router.fundFrom(bill, IERC20(address(USDC_480)), amount);
        // Leg 4: revoke Permit2 allowance (zero out)
        IPermit2(PERMIT2).approve(USDC_480, address(router), 0, 0);
        vm.stopPrank();

        // Post-conditions: bill holds exactly amount USDC; virgin's Permit2 allowance is zeroed
        assertEq(IERC20Meta(USDC_480).balanceOf(bill), amount);
        assertEq(IERC20Meta(USDC_480).allowance(virgin, PERMIT2), 0);
    }

}
