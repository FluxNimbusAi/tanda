// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Phase 2A TandaRouter invariant suite — GURU_MASTER_DIRECTIVE_20261203 §3.4 gate 1:
///         SC1–SC10 + A3/A5/A7/A8/A10 against the PRODUCTION Permit2 runtime fixture
///         (test/lib/permit2-4801.hex, sha256-pinned, same ADR-0010 mechanism as
///         Permit2Funding.t.sol). Companion: test/Mainnet480Fork.t.sol (live 480 leg).
import {TandaBillV2, IERC20, IPermit2Transfer} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter, IPermit2} from "../contracts/TandaRouter.sol";
import {Test} from "forge-std/Test.sol";

// ─── Mocks ───────────────────────────────────────────────────────────────────

/// @notice Standard ERC-20 shape (like TestToken in Permit2Funding.t.sol) with configurable
///         decimals: 6 = USDC class, 18 = WLD class.
contract MockERC {
    uint8 public immutable dec;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    constructor(uint8 d) { dec = d; }
    function decimals() external view returns (uint8) { return dec; }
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

/// @notice SC9 hostile pull-path token: delivers only 90% of the approved amount while
///         returning true (fee-on-transfer class). The router's before/after balanceOf
///         delta proof must catch this and revert BEFORE crediting the clone.
contract FeeMock {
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
        balanceOf[f] -= amount;
        balanceOf[t] += (amount * 9) / 10; // short-deliver: fee burns 10%
        return true;
    }
    function approve(address sp, uint256 amount) external returns (bool) {
        allowance[msg.sender][sp] = amount; return true;
    }
}

/// @notice A3 witness: an ERC-4337-style CONTRACT wallet (code, not an EOA) drives the whole
///         Portal surface. Any tx.origin / extcodesize==0 / EOA-only check anywhere in the
///         app would strand or revert these legs; success across the flow falsifies the
///         ban-violation. (World App wallets are smart accounts.)
contract SmartAccount {
    function deposit(TandaRouter r, address bill, address token, uint256 amt) external {
        // Full 3-leg bundle executed BY the contract wallet itself.
        MockERC(token).approve(r.PERMIT2(), amt);                                   // leg 1
        IPermit2(r.PERMIT2()).approve(token, address(r), uint160(amt), uint48(block.timestamp + 60)); // leg 2
        r.fundFrom(bill, IERC20(address(token)), amt);                              // leg 3
    }
    function confirmVia(TandaRouter r, address bill, uint256 sid) external { r.confirm(bill, sid); }
    function claimVia(TandaRouter r, address bill, uint256 sid) external { r.claim(bill, sid); }
}

// ─── Suite ───────────────────────────────────────────────────────────────────

contract TandaRouterPhase2ATest is Test {
    IPermit2 constant PERMIT2 = IPermit2(0x000000000022D473030F116dDEE9F6B43aC78BA3);

    /// @dev sha256 of the raw Permit2 runtime bytes (dual-RPC verified 2026-11-19; same pin
    ///      as Permit2Funding.t.sol — production bytecode, not a mock).
    bytes32 constant PERMIT2_RUNTIME_SHA =
        0x9284b0799f02db6587342dd312dbff8108ffbf8b874100d2d6d377a0220c4fcc;

    MockERC usdc;   // 6-dec USDC class
    MockERC wld;    // 18-dec WLD class
    TandaBillV2 impl;
    TandaBillFactory factory;
    TandaRouter router;

    address alice = address(0xA11CE);
    address bob   = address(0xB0B);
    address carol = address(0xCA401);
    address attacker = address(0xDEAD);
    address outsider = address(0x05E);

    uint256 constant H72 = 72 hours;
    uint256 constant WIN = 1 hours;

    /// @dev mirrors TandaBillV2.PulledRefunded (expectEmit side).
    event PulledRefunded(address indexed payer, uint256 amount);

    function setUp() public {
        bytes memory p2Code = vm.parseBytes(vm.readFile("test/lib/permit2-4801.hex"));
        assertEq(sha256(p2Code), PERMIT2_RUNTIME_SHA, "permit2 fixture drift");
        vm.etch(address(PERMIT2), p2Code);
        assertEq(address(PERMIT2).code.length, 9152, "etch size");

        usdc = new MockERC(6);
        wld = new MockERC(18);
        impl = new TandaBillV2();
        // Phase 2A production shape: factory frozen pair == router frozen pair.
        factory = new TandaBillFactory(address(impl), address(usdc), address(wld));
        router = new TandaRouter(factory, address(usdc), address(wld));
        vm.warp(1_730_000_000);
    }

    // ─── helpers ───

    function _seats2() internal view returns (address[] memory s) {
        s = new address[](2); s[0] = alice; s[1] = bob;
    }
    function _seats3() internal view returns (address[] memory s) {
        s = new address[](3); s[0] = alice; s[1] = bob; s[2] = carol;
    }

    function _routedBill(address creator, address token, address[] memory seats) internal returns (address bill) {
        vm.prank(creator);
        bill = router.createBill(IERC20(address(token)), seats);
    }

    /// @dev Bundle legs 1+2 exactly as the client sends them (conditional leg 1 included).
    function _arm(address user, address token, uint256 amount, uint48 ttl) internal {
        vm.startPrank(user);
        MockERC(token).approve(address(PERMIT2), amount);
        PERMIT2.approve(token, address(router), uint160(amount), uint48(block.timestamp + uint256(ttl)));
        vm.stopPrank();
    }

    function _fund(address user, address bill, address token, uint256 amount) internal {
        vm.prank(user);
        router.fundFrom(bill, IERC20(address(token)), amount);
    }

    function _slot(address user, address token)
        internal view returns (uint160 amt, uint48 exp, uint48 nonce)
    {
        IPermit2.PackedAllowance memory a = PERMIT2.allowance(user, token, address(router));
        return (a.amount, a.expiration, a.nonce);
    }

    // ═══ SC10 — frozen immutable pair, no registry ═══════════════════════════

    function test_SC10_frozen_pair_immutables() public view {
        assertEq(router.USDC(), address(usdc));
        assertEq(router.WLD(), address(wld));
        assertEq(factory.tokenA(), address(usdc));
        assertEq(factory.tokenB(), address(wld));
        assertEq(router.PERMIT2(), 0x000000000022D473030F116dDEE9F6B43aC78BA3);
        assertEq(uint256(router.MAX_TTL()), 300); // SC1 window law
    }

    function test_SC10_constructor_rejects_placeholders() public {
        vm.expectRevert(TandaRouter.ZeroConfig.selector);
        new TandaRouter(TandaBillFactory(address(0)), address(usdc), address(wld));
        vm.expectRevert(TandaRouter.ZeroConfig.selector);
        new TandaRouter(factory, address(0), address(wld));
        vm.expectRevert(TandaBillFactory.ZeroConfig.selector);
        new TandaBillFactory(address(0), address(usdc), address(wld));
        vm.expectRevert(TandaBillFactory.ZeroConfig.selector);
        new TandaBillFactory(address(impl), address(usdc), address(0)); // half pair
        // router bound to a factory whose immutable pair DIFFERS: refused at construction.
        TandaBillFactory other = new TandaBillFactory(address(impl), address(wld), address(usdc));
        vm.expectRevert(TandaRouter.TokenMismatch.selector);
        new TandaRouter(other, address(usdc), address(wld));
    }

    function test_SC10_non_allowlist_tokens_rejected() public {
        FeeMock junk = new FeeMock();
        vm.prank(alice);
        vm.expectRevert(TandaRouter.TokenNotAllowed.selector);
        router.createBill(IERC20(address(junk)), _seats2());

        address bill = _routedBill(alice, address(usdc), _seats2());
        vm.prank(alice);
        vm.expectRevert(TandaRouter.TokenNotAllowed.selector);
        router.fundFrom(bill, IERC20(address(junk)), 1);
        // factory-level: allowlist mode closes even the legacy direct createBill leg.
        vm.expectRevert(TandaBillFactory.TokenNotAllowed.selector);
        factory.createBill(IERC20(address(junk)), _seats2());
    }

    // ═══ SC7/SC8/A5 — creation record, atomic init, storage-only clones ══════

    function test_SC7_clone_record_and_binding() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        assertTrue(factory.isClone(bill), "record exists");
        assertFalse(factory.isClone(attacker), "random address has no record");
        assertFalse(factory.isClone(address(impl)), "the impl itself is not a clone");
        TandaBillFactory.CloneRecord memory rec = factory.cloneRecord(bill);
        assertEq(rec.organizer, alice);
        assertEq(rec.token, address(usdc));
        assertEq(rec.router, address(router));
        assertTrue(rec.paramsHash != bytes32(0));
        assertEq(uint256(rec.createdAt), block.timestamp);

        // A5: everything a clone knows lives in STORAGE; the runtime is the exact 45-byte
        // EIP-1167 minimal proxy embedding ONLY the factory-pinned impl (zero per-clone
        // immutables).
        bytes memory want = abi.encodePacked(
            hex"363d3d373d3d3d363d73", address(impl),
            hex"5af43d82803e903d91602b57fd5bf3");
        assertEq(bill.code, want, "pure minimal proxy (A5)");
        assertEq(TandaBillV2(payable(bill)).router(), address(router));
        assertEq(address(TandaBillV2(payable(bill)).token()), address(usdc));
        assertEq(TandaBillV2(payable(bill)).owner(), alice);
        assertEq(uint256(TandaBillV2(payable(bill)).expiresAt()), block.timestamp + H72);
    }

    function test_SC7_spoof_clone_rejected_everywhere() public {
        // Attacker legitimately creates a same-impl clone through a LEGACY (pair-less)
        // factory of his own. It is a real EIP-1167 proxy of the production impl (F12:
        // impl-equality checks cannot distinguish it) — only the creation record can.
        TandaBillFactory evil = new TandaBillFactory(address(impl), address(0), address(0));
        address evilBill = evil.createBill(IERC20(address(usdc)), _seats2());
        assertFalse(factory.isClone(evilBill), "foreign factory clone unrecorded");

        usdc.mint(attacker, 100);
        vm.startPrank(attacker);
        usdc.approve(address(PERMIT2), 100);
        PERMIT2.approve(address(usdc), address(router), 100, uint48(block.timestamp + 60));
        vm.expectRevert(TandaRouter.NotVerifiedClone.selector);
        router.fundFrom(evilBill, IERC20(address(usdc)), 100);
        vm.stopPrank();
        vm.prank(attacker);
        vm.expectRevert(TandaRouter.NotVerifiedClone.selector);
        router.confirm(evilBill, 0);
        vm.prank(attacker);
        vm.expectRevert(TandaRouter.NotVerifiedClone.selector);
        router.refundExpired(evilBill);
        assertEq(usdc.balanceOf(attacker), 100, "attacker funds never moved");
    }

    function test_SC7_foreign_router_bill_rejected() public {
        // A bill legitimately created through a DIFFERENT router on the SAME factory:
        // record exists, but the router bind is foreign — the first router refuses it.
        TandaRouter router2 = new TandaRouter(factory, address(usdc), address(wld));
        vm.prank(alice);
        address bill2 = router2.createBill(IERC20(address(usdc)), _seats2());
        usdc.mint(alice, 200);
        vm.startPrank(alice);
        usdc.approve(address(PERMIT2), 200);
        PERMIT2.approve(address(usdc), address(router), 100, uint48(block.timestamp + 60)); // armed for router 1
        vm.expectRevert(TandaRouter.ForeignRouter.selector);
        router.fundFrom(bill2, IERC20(address(usdc)), 100);
        vm.stopPrank();
        // The bound router2 lane funds end-to-end.
        vm.startPrank(alice);
        PERMIT2.approve(address(usdc), address(router2), 100, uint48(block.timestamp + 60));
        router2.fundFrom(bill2, IERC20(address(usdc)), 100);
        vm.stopPrank();
        assertEq(TandaBillV2(payable(bill2)).pulled(alice), 100, "bound lane funds");
    }

    function test_SC8_atomic_create_initialize() public {
        // SC8 witness: immediately after router.createBill returns (same tx), the clone is
        // initialized, rostered, recorded AND bound — no window where it is claimable.
        address bill = _routedBill(alice, address(usdc), _seats2());
        assertEq(TandaBillV2(payable(bill)).activeSeatCount(), 2, "roster live in-creation");
        assertEq(TandaBillV2(payable(bill)).owner(), alice);
        // second initialize attempt on a live clone is dead (AlreadyInitialized):
        vm.prank(attacker);
        vm.expectRevert(TandaBillV2.AlreadyInitialized.selector);
        TandaBillV2(payable(bill)).initialize(IERC20(address(wld)), attacker, _seats2());
        vm.prank(attacker);
        vm.expectRevert(TandaBillV2.AlreadyInitialized.selector);
        TandaBillV2(payable(bill)).initializeFor(IERC20(address(wld)), attacker, _seats2(), attacker);
        // legacy createBill seats validation bubbles through the router:
        address[] memory empty = new address[](0);
        vm.prank(alice);
        vm.expectRevert(TandaBillFactory.NoSeats.selector);
        router.createBill(IERC20(address(usdc)), empty);
    }

    // ═══ Core routed lifecycles (SC3/SC9/SC4) ════════════════════════════════

    /// @dev Virgin 3-leg deposit lifecycle (USDC 6-dec / WLD 18-dec): create -> 3 deposits ->
    ///      confirm x3 -> execute -> claim x3, with SC2/SC3/A8 conservation assertions.
    function _fullRoutedLifecycle(address token, uint256 aAmt, uint256 bAmt, uint256 cAmt)
        internal returns (address bill)
    {
        bill = _routedBill(alice, token, _seats3());
        uint256 total = aAmt + bAmt + cAmt;
        MockERC(token).mint(alice, aAmt);
        MockERC(token).mint(bob, bAmt);
        MockERC(token).mint(carol, cAmt);

        // virgin-wallet proof: zero allowance on BOTH layers before leg 1.
        assertEq(MockERC(token).allowance(alice, address(PERMIT2)), 0, "virgin token allowance");
        IPermit2.PackedAllowance memory virgin = PERMIT2.allowance(alice, token, address(router));
        assertEq(virgin.amount, 0, "virgin permit2 slot");
        assertEq(virgin.expiration, 0, "virgin permit2 fuse value");

        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(total);
        _arm(alice, token, aAmt, 120); _fund(alice, bill, token, aAmt);
        _arm(bob, token, bAmt, 120);   _fund(bob, bill, token, bAmt);
        _arm(carol, token, cAmt, 120); _fund(carol, bill, token, cAmt);
        // SC3: approved == pulled == credited, exact, three times.
        assertEq(MockERC(token).balanceOf(bill), total, "pulled == credited");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), total, "escrow == total");
        assertEq(TandaBillV2(payable(bill)).pulled(alice), aAmt);
        assertEq(TandaBillV2(payable(bill)).pulled(bob), bAmt);
        assertEq(TandaBillV2(payable(bill)).pulled(carol), cAmt);
        // SC2 consume: every Permit2 slot fully consumed by the exact pull.
        (uint160 s1,,) = _slot(alice, token);
        assertEq(s1, 0, "slot consumed");
        // A8 mid-flight: ledger reconciles custody exactly after all routed credits.
        assertEq(TandaBillV2(payable(bill)).pulled(alice)
            + TandaBillV2(payable(bill)).pulled(bob)
            + TandaBillV2(payable(bill)).pulled(carol), MockERC(token).balanceOf(bill),
            "sum(pulled) == balanceOf(clone)");

        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        // confirm x3 (routed), execute after window, claim x3 (routed).
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.prank(carol); router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        vm.prank(carol); router.claim(bill, 0);

        uint256 base = total / 3;
        uint256 rem = total - 3 * base;
        uint256 payA = base + (0 < rem ? 1 : 0);
        uint256 payB = base + (1 < rem ? 1 : 0);
        uint256 payC = base + (2 < rem ? 1 : 0);
        assertEq(MockERC(token).balanceOf(alice), payA, "alice share");
        assertEq(MockERC(token).balanceOf(bob), payB, "bob share");
        assertEq(MockERC(token).balanceOf(carol), payC, "carol share");
        assertEq(MockERC(token).balanceOf(bill), 0, "escrow drained exactly");
        // A8/SC9 post-drain (H2-corrected @ qwen4-max audit): with settled-outflow tracking
        // sum(pulled) == token.balanceOf(clone) holds EXACTLY — no capped residual is stranded.
        // The pre-fix recipient-only cap left the over-funded payer a phantom credit while the
        // balance was already 0 — precisely the refundExpired life-brick this fold removes.
        // This now mirrors the mid-flight A8 assertion above (same true invariant).
        assertEq(TandaBillV2(payable(bill)).pulled(alice)
            + TandaBillV2(payable(bill)).pulled(bob)
            + TandaBillV2(payable(bill)).pulled(carol), MockERC(token).balanceOf(bill),
            "ledger closes on the true A8/SC9 invariant (sum(pulled)==balance)");
    }

    function test_virgin_wallet_3leg_usdc_deposit_confirm_payout() public {
        _fullRoutedLifecycle(address(usdc), 100e6, 100e6, 100e6);
    }

    function test_virgin_wallet_3leg_wld18_deposit_confirm_payout() public {
        // 18-dec WLD with dust: deposits 1e18+1 / 2e18 / 3e18 over a 6e18+1 expense — the
        // remainder lands on seat 0; exact-amount accounting must hold anyway.
        _fullRoutedLifecycle(address(wld), 1e18 + 1, 2e18, 3e18);
    }

    function test_repeat_wallet_two_leg_skip() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(300);
        usdc.mint(alice, 300);

        // Deposit #1 — virgin: all three legs (token grant sized to the pull).
        assertEq(usdc.allowance(alice, address(PERMIT2)), 0, "pre-allowance zero");
        _arm(alice, address(usdc), 100, 120);
        _fund(alice, bill, address(usdc), 100);
        assertEq(usdc.allowance(alice, address(PERMIT2)), 0, "leg-1 grant fully consumed");

        // Standing session grant (NOT part of deposit #2). The repeat deposit is then the
        // 2-leg bundle: legs 2+3 only — leg 1 is skipped because allowance(user, PERMIT2)
        // already covers it.
        vm.prank(alice);
        usdc.approve(address(PERMIT2), 2000);
        uint256 l1Before = usdc.allowance(alice, address(PERMIT2));

        vm.startPrank(alice);
        PERMIT2.approve(address(usdc), address(router), 100, uint48(block.timestamp + 120)); // leg 2
        router.fundFrom(bill, IERC20(address(usdc)), 100);                                     // leg 3
        vm.stopPrank();
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 200, "second deposit credited");
        assertEq(usdc.allowance(alice, address(PERMIT2)), l1Before - 100, "leg 1 never re-run");
    }

    // ═══ SC1 — expiration/ttl bounds ═════════════════════════════════════════

    function test_SC1_reject_zero_expiration() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 100);
        // No leg 2 at all: the stored allowance slot is (0, 0, 0) — expiration == 0.
        vm.startPrank(alice);
        usdc.approve(address(PERMIT2), 100);
        vm.expectRevert(TandaRouter.ZeroFuseRejected.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 100);
        vm.stopPrank();
    }

    function test_SC1_reject_ttl_over_300() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 200);
        _arm(alice, address(usdc), 100, 301); // ttl > MAX_TTL
        vm.prank(alice);
        vm.expectRevert(TandaRouter.TtlTooLong.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 100);
        // boundary: ttl == 300 exactly is admitted.
        _arm(alice, address(usdc), 100, 300);
        vm.prank(alice);
        router.fundFrom(bill, IERC20(address(usdc)), 100);
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 100, "300s boundary inclusive");
    }

    function test_SC1_reject_stale_slot() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 100);
        _arm(alice, address(usdc), 100, 60);
        vm.warp(block.timestamp + 61); // bundle landed late: window closed
        vm.prank(alice);
        vm.expectRevert(TandaRouter.AllowanceStale.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 100);
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 0, "nothing credited on stale reject");
    }

    // ═══ SC2 — infinite approvals banned, consume-and-clear ══════════════════

    function test_SC2_reject_uint160max_both_sides() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        // amount side (checked before any allowance read):
        vm.prank(alice);
        vm.expectRevert(TandaRouter.InfiniteApprovalBanned.selector);
        router.fundFrom(bill, IERC20(address(usdc)), type(uint160).max);
        // armed-slot side: permit2 max-allowance sentinel vs a small fund amount.
        usdc.mint(alice, 5);
        vm.startPrank(alice);
        PERMIT2.approve(address(usdc), address(router), type(uint160).max, uint48(block.timestamp + 120));
        usdc.approve(address(PERMIT2), 5); // shrink the real token grant; the P2 slot stays max
        vm.expectRevert(TandaRouter.InfiniteApprovalBanned.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 5);
        vm.stopPrank();
    }

    function test_SC2_consume_and_clear_lockdown_leg() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 1200);
        _arm(alice, address(usdc), 500, 120);
        _fund(alice, bill, address(usdc), 500);
        // consume: the pull zeroed the slot exactly (SC3 binding).
        (uint160 amt,,) = _slot(alice, address(usdc));
        assertEq(amt, 0, "residual consumed by exact pull");

        // RR2 scenario (dropped bundle leaves a LIVE allowance within the bounded TTL):
        // the directive's literal lockdown leg — permit2.approve(token, router, 0, 0) by the
        // USER, same tx — revokes it immediately and advances the nonce.
        _arm(alice, address(usdc), 700, 120);
        (uint160 a0,,) = _slot(alice, address(usdc));
        assertEq(a0, 700, "live residual armed");
        vm.prank(alice);
        PERMIT2.approve(address(usdc), address(router), 0, 0);
        (uint160 a1,,) = _slot(alice, address(usdc));
        assertEq(a1, 0, "lockdown cleared");
        // with the slot inert (permit2 stores the zero-arg approve as a same-block fuse at
        // amount 0), a stray fundFrom is refused — AllowanceStale on the fuse, and the never-
        // armed (0,0,0) slot case is the typed ZeroFuseRejected path pinned in
        // test_SC1_reject_zero_expiration.
        vm.prank(alice);
        vm.expectRevert(TandaRouter.AllowanceStale.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 700);
    }

    // ═══ SC3 — exact-amount binding ══════════════════════════════════════════

    function test_SC3_exact_amount_binding() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 600);
        _arm(alice, address(usdc), 500, 120);
        vm.prank(alice);
        vm.expectRevert(TandaRouter.ExactAmountMismatch.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 600); // amount > approved
        vm.prank(alice);
        vm.expectRevert(TandaRouter.ExactAmountMismatch.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 499); // amount < approved
        assertEq(usdc.balanceOf(bill), 0, "no partial pull on mismatch");
        assertEq(usdc.balanceOf(alice), 600, "payer untouched");
    }

    // ═══ SC4 — actor := msg.sender, no calldata impersonation ════════════════

    function test_SC4_no_actor_impersonation() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        // Victim (bob) arms a router allowance; an attacker calling the router can only ever
        // move the ATTACKER's own slots (actor := msg.sender at the router).
        usdc.mint(bob, 400);
        _arm(bob, address(usdc), 400, 120);
        vm.prank(attacker);
        vm.expectRevert(TandaRouter.ZeroFuseRejected.selector); // attacker's slot is (0,0,0)
        router.fundFrom(bill, IERC20(address(usdc)), 400);
        assertEq(usdc.balanceOf(bob), 400, "victim funds unreachable by attacker");
        assertEq(TandaBillV2(payable(bill)).pulled(attacker), 0, "no credit from the failed pull");

        // OOB settlement bubbles bounds (proves forwarding, not swallowing):
        vm.prank(alice);
        vm.expectRevert(TandaBillV2.SettlementNotFound.selector);
        router.confirm(bill, 999);

        // Direct-on-clone spoofed actor tail (F5): with no router/factory caller status the
        // _caller() fallback ignores the tail — attacker is never alice/bob.
        vm.prank(attacker);
        (bool ok,) = bill.call(abi.encodeWithSelector(TandaBillV2.confirmSettlement.selector, 0, uint160(alice)));
        assertFalse(ok, "forged confirm tail inert");
        vm.prank(attacker);
        (bool ok2,) = bill.call(abi.encodeWithSelector(TandaBillV2.claimSettlement.selector, 0, uint160(alice)));
        assertFalse(ok2, "forged claim tail inert");
        // attacker cannot credit the clone without being its bound router (SC4 clone side):
        vm.prank(attacker);
        vm.expectRevert(TandaBillV2.NotRouter.selector);
        TandaBillV2(payable(bill)).creditRouted(1, attacker);
    }

    // ═══ SC9 — CEI balance-delta proof before any write/callback ═════════════

    function test_SC9_short_pull_reverts_before_credit() public {
        FeeMock fee = new FeeMock();
        TandaBillFactory f2 = new TandaBillFactory(address(impl), address(fee), address(fee));
        TandaRouter r2 = new TandaRouter(f2, address(fee), address(fee));
        vm.prank(alice);
        address bill = r2.createBill(IERC20(address(fee)), _seats2());
        fee.mint(alice, 1000);
        vm.startPrank(alice);
        fee.approve(address(PERMIT2), 1000);
        PERMIT2.approve(address(fee), address(r2), 1000, uint48(block.timestamp + 120));
        vm.expectRevert(TandaRouter.PullDeltaMismatch.selector);
        r2.fundFrom(bill, IERC20(address(fee)), 1000);
        vm.stopPrank();
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 0, "no credit on short pull");
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 0, "no ledger entry");
        assertEq(fee.balanceOf(bill), 0, "whole tx rolled back incl. the pull");
    }

    // ═══ A3 — smart-account wallets ══════════════════════════════════════════

    function test_A3_smart_account_full_flow() public {
        // Bill seats: alice (EOA) + wallet (contract). Both fund, confirm; the contract wallet
        // claims through the router: falsifies any EOA-only / extcodesize / tx.origin check.
        SmartAccount wallet = new SmartAccount();
        address w = address(wallet);
        address[] memory s = new address[](2); s[0] = alice; s[1] = w;
        address bill = _routedBill(alice, address(usdc), s);

        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(100);
        usdc.mint(alice, 50);
        usdc.mint(w, 50);
        _arm(alice, address(usdc), 50, 60);
        _fund(alice, bill, address(usdc), 50);

        wallet.deposit(router, bill, address(usdc), 50); // 3-leg bundle executed BY a contract
        assertEq(TandaBillV2(payable(bill)).pulled(w), 50, "contract payer credited");

        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.prank(alice); router.confirm(bill, 0);
        wallet.confirmVia(router, bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        wallet.claimVia(router, bill, 0); // contract seat claims THROUGH the router
        vm.prank(alice); router.claim(bill, 0);
        assertEq(usdc.balanceOf(w), 50, "contract wallet received payout");
        assertEq(usdc.balanceOf(alice), 50);
    }

    // ═══ A7 — zero token custody ═════════════════════════════════════════════

    function test_A7_router_holds_no_custody() public {
        // (1) behavior: value transfer into the router fails; the router has no receive/
        //     fallback, so even a crafted token-withdrawal calldata hits the default revert.
        (bool valOk,) = address(router).call{value: 1}("");
        assertFalse(valOk, "no payable entry (A7)");
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(address(router), 7);
        (bool sent,) = address(router).call(abi.encodeCall(MockERC.transfer, (address(0x1234), 7)));
        assertFalse(sent, "no fallback / no withdrawal path (A7)");
        assertEq(usdc.balanceOf(address(router)), 7, "router never routes funds itself");
        assertEq(usdc.balanceOf(bill), 0);

        // (2) source lock (AST-law precedent, AbiSelectorLock25C style): banned constructs
        //     are absent from the shipped sources.
        string memory rsrc = _stripComments(vm.readFile("contracts/TandaRouter.sol"));
        assertFalse(_contains(rsrc, "receive("), "no receive() (A7)");
        assertFalse(_contains(rsrc, "fallback("), "no fallback() (A7)");
        assertFalse(_contains(rsrc, "tx.origin"), "tx.origin banned (SC4/A3)");
        assertFalse(_contains(rsrc, "extcodesize"), "extcodesize banned (A3)");
        string memory fsrc = _stripComments(vm.readFile("contracts/TandaBillFactory.sol"));
        assertFalse(_contains(fsrc, "tx.origin"), "factory tx.origin ban");
        assertFalse(_contains(fsrc, "extcodesize"), "factory extcodesize ban");
        string memory bsrc = _stripComments(vm.readFile("contracts/TandaBillV2.sol"));
        assertFalse(_contains(bsrc, "tx.origin"), "clone tx.origin ban");
        assertFalse(_contains(bsrc, "extcodesize"), "clone extcodesize ban");
        string memory fbsrc = _stripComments(vm.readFile("contracts/FastTandaBillV2.sol"));
        assertFalse(_contains(fbsrc, "tx.origin"), "fast clone tx.origin ban");
        assertFalse(_contains(fbsrc, "extcodesize"), "fast clone extcodesize ban");
        // Zero-placeholder law (§3.2): the dead stub address appears nowhere in shipped sources.
        assertFalse(_contains(rsrc, "0x0000000000000000000000000000000000000000"), "no 0x0000 placeholder");
        assertFalse(_contains(fsrc, "0x0000000000000000000000000000000000000000"), "no 0x0000 placeholder in factory");
    }

    /// @dev Line-based // comment stripper (all four contract files are line-comment only).
    function _stripComments(string memory src) internal pure returns (string memory out) {
        bytes memory b = bytes(src);
        bytes memory acc = new bytes(b.length);
        uint256 m = 0;
        uint256 i = 0;
        while (i < b.length) {
            if (i + 1 < b.length && b[i] == 0x2f && b[i + 1] == 0x2f) {
                // skip to end of line
                while (i < b.length && b[i] != 0x0a) i++;
                continue;
            }
            acc[m++] = b[i++];
        }
        bytes memory cut = new bytes(m);
        for (uint256 j = 0; j < m; j++) cut[j] = acc[j];
        out = string(cut);
    }

    function _contains(string memory haystack, string memory needle) internal pure returns (bool) {
        bytes memory h = bytes(haystack);
        bytes memory n = bytes(needle);
        if (n.length > h.length) return false;
        for (uint256 i = 0; i + n.length <= h.length; i++) {
            bool hit = true;
            for (uint256 j = 0; j < n.length; j++) {
                if (h[i + j] != n[j]) { hit = false; break; }
            }
            if (hit) return true;
        }
        return false;
    }

    // ═══ A10 — deposit-only pause + direct-clone self-rescue ═════════════════

    function test_A10_pause_blocks_deposits_only() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 400);
        usdc.mint(bob, 100);
        _arm(alice, address(usdc), 100, 120);
        _fund(alice, bill, address(usdc), 100);
        _arm(bob, address(usdc), 100, 120);
        _fund(bob, bill, address(usdc), 100);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(200);
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();

        vm.prank(bob);
        vm.expectRevert(TandaRouter.NotGuardian.selector);
        router.pauseNewActivity();
        router.pauseNewActivity(); // guardian == deployer == this contract

        // Blocked legs only:
        vm.prank(alice);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.createBill(IERC20(address(usdc)), _seats2());
        _arm(alice, address(usdc), 100, 120);
        vm.prank(alice);
        vm.expectRevert(TandaRouter.DepositsPaused.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 100);

        // Structurally unpausable legs — confirm -> execute -> claim ALL succeed paused:
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0);
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob);   router.claim(bill, 0);
        assertEq(usdc.balanceOf(alice), 400, "alice: 400 minted -100 funded +100 claim, paused");
        assertEq(usdc.balanceOf(bob), 100, "bob: 100 minted -100 funded +100 claim, paused");

        // refund lane is not pause-gated either (proof: typed lineage reject, not paused):
        vm.prank(alice);
        vm.expectRevert(TandaBillV2.AlreadySettled.selector);
        router.refund(bill, 0);

        router.resumeNewActivity();
        _arm(alice, address(usdc), 100, 120);
        _fund(alice, bill, address(usdc), 100);
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 100, "resume restores deposits");
    }

    function test_A10_maxhold_router_refund_exact() public {
        // Owner-fronted MAX_HOLD escape THROUGH the router (refund leg, unpausable).
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 100e6);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(100e6);
        _arm(alice, address(usdc), 100e6, 300);
        _fund(alice, bill, address(usdc), 100e6);
        router.pauseNewActivity(); // A10: pausing must NOT block the exit lane
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.warp(block.timestamp + H72 + 1); // MAX_HOLD elapsed, never confirmed
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        router.refund(bill, 0);
        assertEq(usdc.balanceOf(alice) - before, 100e6, "exact stored pulled returned");
        assertEq(TandaBillV2(payable(bill)).pulled(alice), 0, "ledger netted by lineage refund");
        assertEq(usdc.balanceOf(bill), 0, "escrow empty");
    }

    function test_A10_direct_clone_refundExpired_exact_multi_payer() public {
        // A10 catch #2 + A8: router paused (out of the picture), participants rescue EXACTLY
        // their stored pulled amounts directly on the clone — 18-dec dust: a recomputed split
        // of 6 wei over 3 seats would pay 2/2/0 and LOSE 3 wei; must NOT happen.
        address bill = _routedBill(alice, address(wld), _seats3());
        wld.mint(alice, 1); wld.mint(bob, 2); wld.mint(carol, 3);
        _arm(alice, address(wld), 1, 300); _fund(alice, bill, address(wld), 1);
        _arm(bob, address(wld), 2, 300);   _fund(bob, bill, address(wld), 2);
        _arm(carol, address(wld), 3, 300); _fund(carol, bill, address(wld), 3);
        router.pauseNewActivity();
        vm.warp(block.timestamp + H72 + 1);

        // unfunded outsider cannot trigger the rescue:
        vm.prank(outsider);
        vm.expectRevert(TandaBillV2.NotFundedParticipant.selector);
        TandaBillV2(payable(bill)).refundExpired();

        // any funded participant may — carol sweeps everyone at their EXACT stored amounts.
        vm.expectEmit(true, false, false, true);
        emit PulledRefunded(alice, 1);
        vm.prank(carol);
        TandaBillV2(payable(bill)).refundExpired();
        assertEq(wld.balanceOf(alice), 1, "exact 1 wei");
        assertEq(wld.balanceOf(bob), 2, "exact 2 wei");
        assertEq(wld.balanceOf(carol), 3, "exact 3 wei");
        assertEq(wld.balanceOf(bob) + wld.balanceOf(alice) + wld.balanceOf(carol), 6, "no dust lost");
        assertEq(wld.balanceOf(bill), 0, "clone empty");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 0);
    }

    function test_A10_refundExpired_needs_expiry() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 200);
        _arm(alice, address(usdc), 100, 300);
        _fund(alice, bill, address(usdc), 100);
        vm.prank(alice);
        vm.expectRevert(TandaBillV2.RefundNotExpired.selector);
        TandaBillV2(payable(bill)).refundExpired();
        // and the routed lane refuses NEW deposits past the horizon (rescue-only traffic):
        _arm(alice, address(usdc), 100, 300);
        vm.warp(block.timestamp + H72 + 1);
        vm.prank(alice);
        vm.expectRevert(TandaRouter.RoutedFundingExpired.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 100);
        // ... while the direct-clone rescue returns the original deposit exactly:
        uint256 before = usdc.balanceOf(alice);
        vm.prank(alice);
        TandaBillV2(payable(bill)).refundExpired();
        assertEq(usdc.balanceOf(alice) - before, 100, "exact return");
    }

    function test_rescue_blocked_while_settlement_committed() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 200);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(200);
        _arm(alice, address(usdc), 200, 300);
        _fund(alice, bill, address(usdc), 200);
        vm.prank(alice);
        TandaBillV2(payable(bill)).initiateSettlement();
        vm.prank(alice); router.confirm(bill, 0);
        vm.prank(bob);   router.confirm(bill, 0); // fully-confirmed open settlement
        vm.warp(block.timestamp + H72 + 1);
        vm.prank(alice);
        vm.expectRevert(TandaBillV2.SettlementCommitted.selector);
        TandaBillV2(payable(bill)).refundExpired();
        // the payout lane instead remains fully live (nothing is pinned by the rescue rule):
        vm.warp(block.timestamp + WIN + 1);
        vm.prank(outsider); router.execute(bill, 0);
        vm.prank(alice); router.claim(bill, 0);
        vm.prank(bob); router.claim(bill, 0);
        assertEq(usdc.balanceOf(alice) + usdc.balanceOf(bob), 200, "payout track won cleanly");
    }

    // ═══ cross-token misroute + fast-twin parity ═════════════════════════════

    function test_token_mismatch_cross_route() public {
        address wldBill = _routedBill(alice, address(wld), _seats2());
        usdc.mint(alice, 100);
        _arm(alice, address(usdc), 100, 300); // armed USDC against the router
        vm.prank(alice);
        // record.token is authoritative: cannot pull USDC into a WLD-bound bill.
        vm.expectRevert(TandaRouter.TokenMismatch.selector);
        router.fundFrom(wldBill, IERC20(address(usdc)), 100);
    }

    function test_fast_twin_parity_and_rescue() public {
        FastTandaBillV2 fImpl = new FastTandaBillV2();
        TandaBillFactory ff = new TandaBillFactory(address(fImpl), address(usdc), address(wld));
        TandaRouter fr = new TandaRouter(ff, address(usdc), address(wld));
        vm.prank(alice);
        address bill = fr.createBill(IERC20(address(usdc)), _seats2());

        // twin selector parity (Engine81/103 convention for the Phase 2A surface):
        assertEq(FastTandaBillV2(payable(bill)).initializeFor.selector, impl.initializeFor.selector);
        assertEq(FastTandaBillV2(payable(bill)).creditRouted.selector, impl.creditRouted.selector);
        assertEq(FastTandaBillV2(payable(bill)).refundExpired.selector, impl.refundExpired.selector);
        assertEq(uint256(FastTandaBillV2(payable(bill)).expiresAt()), block.timestamp + 120); // Fast MAX_HOLD

        // full rescue on the 120-second clock, direct on the clone:
        usdc.mint(alice, 70); usdc.mint(bob, 30);
        vm.startPrank(alice);
        usdc.approve(address(PERMIT2), 70);
        PERMIT2.approve(address(usdc), address(fr), 70, uint48(block.timestamp + 60));
        fr.fundFrom(bill, IERC20(address(usdc)), 70);
        vm.stopPrank();
        vm.startPrank(bob);
        usdc.approve(address(PERMIT2), 30);
        PERMIT2.approve(address(usdc), address(fr), 30, uint48(block.timestamp + 60));
        fr.fundFrom(bill, IERC20(address(usdc)), 30);
        vm.stopPrank();
        vm.warp(block.timestamp + 121);
        vm.prank(bob);
        FastTandaBillV2(payable(bill)).refundExpired();
        assertEq(usdc.balanceOf(alice), 70);
        assertEq(usdc.balanceOf(bob), 30);
        // after the sweep nobody is funded -> the rescue is closed to non-participants
        // (funds are home; the gate is the participant-proof, not a liveness risk).
        vm.prank(bob);
        vm.expectRevert(FastTandaBillV2.NotFundedParticipant.selector);
        FastTandaBillV2(payable(bill)).refundExpired();
    }

    // ═══ lineage compatibility on router-bound bills ═════════════════════════

    function test_legacy_factory_forwarder_still_works_on_routed_bill() public {
        // The nudge/indexer lane keeps using factory.callBill (lineage E8). Router-bound
        // clones still honor it because _caller() accepts BOTH trusted forwarders.
        address bill = _routedBill(alice, address(usdc), _seats2());
        usdc.mint(alice, 100);
        vm.prank(alice);
        TandaBillV2(payable(bill)).addExpense(100);
        _arm(alice, address(usdc), 100, 300);
        _fund(alice, bill, address(usdc), 100);
        vm.prank(alice);
        factory.callBill(bill, abi.encodeCall(TandaBillV2.initiateSettlement, ()));
        (uint256 s0Total,,,,,,,) = TandaBillV2(payable(bill)).settlements(0);
        // getter arity: (totalAmount, settledAt, initiatedAt, expectedMask, confirmedMask,
        // claimedMask, fullyConfirmedAt, refunded) — payouts omitted by Solidity.
        assertEq(s0Total, 100, "forwarder leg live");
    }

    function test_zero_amount_rejected() public {
        address bill = _routedBill(alice, address(usdc), _seats2());
        vm.prank(alice);
        vm.expectRevert(TandaRouter.ZeroAmount.selector);
        router.fundFrom(bill, IERC20(address(usdc)), 0);
    }
}
