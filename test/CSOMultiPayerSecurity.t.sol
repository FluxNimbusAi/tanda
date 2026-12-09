// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2, IERC20 as IFastERC20} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter} from "../contracts/TandaRouter.sol";

contract CSOMockERC20 {
    string public name = "Mock Token";
    string public symbol = "MOCK";
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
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
}

/// @title CSOMultiPayerSecurityTest
/// @notice Regression proofs for multi-payer escrow hardening:
///   - SC-1: refundSettlement returns principal to actual co-payers via pulled[p] (never diverts to owner)
///   - SC-2: rotateSeatWallet is strictly self-only (caller == seats[seatId].wallet) on V2 and Fast twin
///   - SC-3: initiateSettlement cannot reset expiresAt to block refundExpired while a round is unresolved or expired
///   - SC-4: TandaBillFactory.createBillFor enforces msg.sender == routerBound (contract) + optional canonicalRouter lock
///   - SC-11: TandaBillV2 & FastTandaBillV2 constructors lock _initialized = true on bare implementations
contract CSOMultiPayerSecurityTest is Test {
    CSOMockERC20 internal usdc;
    CSOMockERC20 internal wld;
    TandaBillV2 internal v2Impl;
    FastTandaBillV2 internal fastImpl;
    TandaBillFactory internal factory;
    TandaBillFactory internal fastFactory;
    TandaRouter internal router;

    address internal deployer = address(0xD39107);
    address internal owner = address(0xA11CE);
    address internal alice = address(0xB0B);
    address internal bob = address(0xCAFE);
    address internal attacker = address(0xBAD0);

    function setUp() public {
        usdc = new CSOMockERC20();
        wld = new CSOMockERC20();

        vm.startPrank(deployer);
        v2Impl = new TandaBillV2();
        fastImpl = new FastTandaBillV2();
        factory = new TandaBillFactory(address(v2Impl), address(usdc), address(wld));
        fastFactory = new TandaBillFactory(address(fastImpl), address(0), address(0));
        router = new TandaRouter(factory, address(usdc), address(wld));
        vm.stopPrank();
    }

    function _seats3() internal view returns (address[] memory s) {
        s = new address[](3);
        s[0] = owner;
        s[1] = alice;
        s[2] = bob;
    }

    function _fundDirect(TandaBillV2 bill, address payer, uint256 amount) internal {
        usdc.mint(payer, amount);
        vm.startPrank(payer);
        usdc.approve(address(bill), amount);
        bill.fundEscrow(amount);
        vm.stopPrank();
    }

    function _assertPulledConservation(TandaBillV2 bill) internal view {
        uint256 sum = bill.pulled(owner) + bill.pulled(alice) + bill.pulled(bob) + bill.pulled(attacker);
        assertEq(sum, usdc.balanceOf(address(bill)), "sum(pulled) must equal token.balanceOf(bill)");
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // SC-1: Payer-attributed refundSettlement + sum(pulled) == balanceOf invariant
    // ═══════════════════════════════════════════════════════════════════════════

    function test_SC1_multipayer_refundSettlement_returns_to_actual_payers_not_owner() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));

        // Co-payers alice (180 USDC) and bob (120 USDC) fund the bill; owner funds 0!
        _fundDirect(bill, alice, 180e6);
        _fundDirect(bill, bob, 120e6);
        _assertPulledConservation(bill);

        vm.startPrank(owner);
        bill.addExpense(300e6);
        bill.initiateSettlement();
        vm.stopPrank();
        _assertPulledConservation(bill);

        // Partial confirm only -> MAX_HOLD timeout reached
        vm.prank(alice);
        bill.confirmSettlement(0);
        vm.warp(block.timestamp + bill.MAX_HOLD() + 1);

        uint256 ownerBefore = usdc.balanceOf(owner);
        uint256 aliceBefore = usdc.balanceOf(alice);
        uint256 bobBefore = usdc.balanceOf(bob);

        vm.prank(owner);
        bill.refundSettlement(0);

        // Owner contributed 0 -> receives 0; alice & bob recover 100% of their exact deposits!
        assertEq(usdc.balanceOf(owner), ownerBefore, "SC-1: non-funding owner must receive 0");
        assertEq(usdc.balanceOf(alice), aliceBefore + 180e6, "SC-1: alice must recover 180 USDC");
        assertEq(usdc.balanceOf(bob), bobBefore + 120e6, "SC-1: bob must recover 120 USDC");
        assertEq(bill.pulled(owner), 0);
        assertEq(bill.pulled(alice), 0);
        assertEq(bill.pulled(bob), 0);
        assertEq(usdc.balanceOf(address(bill)), 0);
        _assertPulledConservation(bill);
    }

    function test_SC1_mixed_owner_and_copayers_partial_settlement_preserves_ledger_for_rescue() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));

        // owner funds 50, alice funds 150, bob funds 200 -> 400 total
        _fundDirect(bill, owner, 50e6);
        _fundDirect(bill, alice, 150e6);
        _fundDirect(bill, bob, 200e6);
        _assertPulledConservation(bill);

        // Settlement 0 covers 300 (leaving 100 unallocated in escrowBalance)
        vm.startPrank(owner);
        bill.addExpense(300e6);
        bill.initiateSettlement();
        vm.stopPrank();
        assertEq(bill.escrowBalance(), 100e6);
        _assertPulledConservation(bill);

        vm.warp(block.timestamp + bill.MAX_HOLD() + 1);
        vm.prank(owner);
        bill.refundSettlement(0);

        // 50 to owner, 150 to alice, 100 to bob -> bob still has 100 pulled in the contract
        assertEq(usdc.balanceOf(owner), 50e6, "owner refunded own 50");
        assertEq(usdc.balanceOf(alice), 150e6, "alice refunded own 150");
        assertEq(usdc.balanceOf(bob), 100e6, "bob refunded 100 from s0");
        assertEq(bill.pulled(bob), 100e6, "bob retains 100 pulled residual");
        assertEq(usdc.balanceOf(address(bill)), 100e6);
        _assertPulledConservation(bill);

        // Bob rescues remaining 100 via refundExpired with zero LedgerDesync
        vm.prank(bob);
        bill.refundExpired();
        assertEq(usdc.balanceOf(bob), 200e6, "bob recovers full 200 across refund + rescue");
        assertEq(usdc.balanceOf(address(bill)), 0);
        _assertPulledConservation(bill);
    }

    function test_SC1_fastTwin_multipayer_refundSettlement_parity() public {
        vm.prank(owner);
        FastTandaBillV2 fast = FastTandaBillV2(payable(fastFactory.createBill(IERC20(address(usdc)), _seats3())));

        usdc.mint(alice, 90e6);
        vm.startPrank(alice);
        usdc.approve(address(fast), 90e6);
        fast.fundEscrow(90e6);
        vm.stopPrank();

        vm.startPrank(owner);
        fast.addExpense(90e6);
        fast.initiateSettlement();
        vm.stopPrank();

        vm.warp(block.timestamp + fast.MAX_HOLD() + 1);
        vm.prank(owner);
        fast.refundSettlement(0);

        assertEq(usdc.balanceOf(owner), 0, "Fast SC-1: owner gets 0");
        assertEq(usdc.balanceOf(alice), 90e6, "Fast SC-1: alice gets 90e6 back");
        assertEq(fast.pulled(alice), 0);
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // SC-2: Strict self-only rotateSeatWallet (no unilateral owner seat takeover)
    // ═══════════════════════════════════════════════════════════════════════════

    function test_SC2_owner_cannot_rotate_other_participants_seat_in_any_phase() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));
        address newAlice = address(0xB0B2);
        address newOwner = address(0xA11CE2);

        // 1. Pre-initiation: owner rejected on alice's seat (direct + factory forwarder)
        vm.prank(owner);
        vm.expectRevert(TandaBillV2.NotSeatOrOwner.selector);
        bill.rotateSeatWallet(1, newAlice);

        vm.prank(owner);
        vm.expectRevert(TandaBillV2.NotSeatOrOwner.selector);
        factory.callBill(address(bill), abi.encodeCall(bill.rotateSeatWallet, (1, newAlice)));

        // Owner CAN rotate owner's own seat 0; once rotated to newOwner, old owner address loses seat 0!
        vm.prank(owner);
        bill.rotateSeatWallet(0, newOwner);
        vm.prank(owner);
        vm.expectRevert(TandaBillV2.NotSeatOrOwner.selector);
        bill.rotateSeatWallet(0, address(0xA11CE3));
        // Rotate seat 0 back to owner via newOwner
        vm.prank(newOwner);
        bill.rotateSeatWallet(0, owner);

        // 2. Post-initiation pre-confirm & partial-confirm: owner still rejected on seat 1
        _fundDirect(bill, alice, 300e6);
        vm.startPrank(owner);
        bill.addExpense(300e6);
        bill.initiateSettlement();
        vm.expectRevert(TandaBillV2.NotSeatOrOwner.selector);
        bill.rotateSeatWallet(1, newAlice);
        bill.confirmSettlement(0);
        vm.expectRevert(TandaBillV2.NotSeatOrOwner.selector);
        bill.rotateSeatWallet(1, newAlice);
        vm.stopPrank();

        // Alice rotates her own seat 1 and confirms + claims payout
        vm.prank(alice);
        bill.rotateSeatWallet(1, newAlice);
        vm.prank(newAlice);
        bill.confirmSettlement(0);
        vm.prank(bob);
        bill.confirmSettlement(0);

        vm.warp(block.timestamp + bill.SETTLEMENT_WINDOW() + 1);
        bill.executeSettlement(0);
        vm.prank(newAlice);
        bill.claimSettlement(0);
        assertEq(usdc.balanceOf(newAlice), 100e6);
    }

    function test_SC2_fastTwin_owner_cannot_rotate_other_participants_seat() public {
        vm.prank(owner);
        FastTandaBillV2 fast = FastTandaBillV2(payable(fastFactory.createBill(IERC20(address(usdc)), _seats3())));

        vm.prank(owner);
        vm.expectRevert(FastTandaBillV2.NotSeatOrOwner.selector);
        fast.rotateSeatWallet(1, attacker);

        address aliceNew = address(0xB0B9);
        vm.prank(alice);
        fast.rotateSeatWallet(1, aliceNew);
        (address w1,,) = fast.seats(1);
        assertEq(w1, aliceNew);
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // SC-3: initiateSettlement cannot extend expiresAt while unresolved or expired
    // ═══════════════════════════════════════════════════════════════════════════

    function test_SC3_owner_1wei_reinitiate_cannot_extend_expiresAt_or_block_refundExpired() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));

        _fundDirect(bill, alice, 500e6);
        _fundDirect(bill, bob, 500e6);

        vm.warp(block.timestamp + 1 hours);
        vm.startPrank(owner);
        bill.addExpense(1000e6);
        bill.initiateSettlement(); // s0 initiated
        vm.stopPrank();

        uint64 s0Expiry = bill.expiresAt();
        assertEq(uint256(s0Expiry), block.timestamp + bill.MAX_HOLD());

        // 71 hours later (1h before expiry), owner tries to extend expiresAt with a 1-wei s1!
        vm.warp(block.timestamp + 71 hours);
        _fundDirect(bill, owner, 1);
        vm.startPrank(owner);
        bill.addExpense(1);
        bill.initiateSettlement(); // s1 initiated while s0 is still unresolved
        vm.stopPrank();

        assertEq(bill.expiresAt(), s0Expiry, "SC-3: expiresAt MUST NOT move forward while s0 is unresolved");

        // 1h + 1s later: original s0Expiry has passed -> alice self-rescues via refundExpired!
        vm.warp(uint256(s0Expiry) + 1);
        vm.prank(alice);
        bill.refundExpired();

        assertEq(usdc.balanceOf(alice), 500e6, "SC-3: alice rescues full 500 USDC on original schedule");
        assertEq(usdc.balanceOf(bob), 500e6, "SC-3: bob rescues full 500 USDC on original schedule");
        assertEq(usdc.balanceOf(address(bill)), 0);
    }

    function test_SC3_owner_cannot_push_expiresAt_after_bill_already_expired() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));
        uint64 createExpiry = bill.expiresAt();

        _fundDirect(bill, alice, 400e6);

        // Warp PAST createExpiry before any settlement was ever initiated
        vm.warp(uint256(createExpiry) + 10);

        // Owner tries to front-run alice's refundExpired with addExpense + initiateSettlement
        vm.startPrank(owner);
        bill.addExpense(400e6);
        bill.initiateSettlement();
        vm.stopPrank();

        assertEq(bill.expiresAt(), createExpiry, "SC-3: post-expiry initiateSettlement cannot push expiresAt");
        vm.prank(alice);
        bill.refundExpired();
        assertEq(usdc.balanceOf(alice), 400e6, "SC-3: alice still rescues full 400 USDC immediately");
    }

    function test_SC3_legitimate_sequential_round_after_drain_refreshes_expiresAt() public {
        vm.prank(owner);
        TandaBillV2 bill = TandaBillV2(payable(factory.createBill(IERC20(address(usdc)), _seats3())));

        // Round 0 completes and drains cleanly
        _fundDirect(bill, owner, 300e6);
        vm.startPrank(owner);
        bill.addExpense(300e6);
        bill.initiateSettlement();
        bill.confirmSettlement(0);
        vm.stopPrank();
        vm.prank(alice);
        bill.confirmSettlement(0);
        vm.prank(bob);
        bill.confirmSettlement(0);
        vm.warp(block.timestamp + bill.SETTLEMENT_WINDOW() + 1);
        bill.executeSettlement(0);
        vm.prank(owner);
        bill.claimSettlement(0);
        vm.prank(alice);
        bill.claimSettlement(0);
        vm.prank(bob);
        bill.claimSettlement(0);
        assertEq(usdc.balanceOf(address(bill)), 0);
        assertFalse(bill.settlementInitiated());

        // 14 days later (well past Round 0 expiresAt), Round 1 starts on the drained recurring bill
        vm.warp(block.timestamp + 14 days);
        _fundDirect(bill, alice, 150e6);
        _fundDirect(bill, bob, 150e6);
        vm.warp(block.timestamp + 10 minutes);
        vm.startPrank(owner);
        bill.addExpense(300e6);
        bill.initiateSettlement();
        vm.stopPrank();

        assertEq(uint256(bill.expiresAt()), block.timestamp + bill.MAX_HOLD(), "legitimate Round 1 gets fresh 72h horizon");
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // SC-4: TandaBillFactory router binding & canonicalRouter lock
    // ═══════════════════════════════════════════════════════════════════════════

    function test_SC4_spoofed_createBillFor_rejected_and_canonicalRouter_lock_works() public {
        address[] memory seats = _seats3();

        // 1. EOA spoofing legitimate router address as routerBound -> REJECTED
        vm.prank(attacker);
        vm.expectRevert(TandaBillFactory.UnauthorizedRouter.selector);
        factory.createBillFor(IERC20(address(usdc)), seats, owner, address(router));

        // 2. EOA passing itself as routerBound (code.length == 0) -> REJECTED
        vm.prank(attacker);
        vm.expectRevert(TandaBillFactory.UnauthorizedRouter.selector);
        factory.createBillFor(IERC20(address(usdc)), seats, owner, attacker);

        // 3. Non-deployer cannot lock canonicalRouter
        vm.prank(attacker);
        vm.expectRevert(TandaBillFactory.NotFactoryDeployer.selector);
        factory.lockCanonicalRouter(address(router));

        // 4. Deployer locks canonicalRouter to `router` (one-shot)
        vm.prank(deployer);
        factory.lockCanonicalRouter(address(router));
        assertEq(factory.canonicalRouter(), address(router));

        // Cannot re-lock or overwrite once set
        TandaRouter rogueRouter = new TandaRouter(factory, address(usdc), address(wld));
        vm.prank(deployer);
        vm.expectRevert(TandaBillFactory.ZeroConfig.selector);
        factory.lockCanonicalRouter(address(rogueRouter));

        // 5. Foreign router contract rejected once canonicalRouter is locked
        vm.prank(owner);
        vm.expectRevert(TandaBillFactory.UnauthorizedRouter.selector);
        rogueRouter.createBill(IERC20(address(usdc)), seats);

        // 6. Canonical router continues to create bills cleanly
        vm.prank(owner);
        address goodBill = router.createBill(IERC20(address(usdc)), seats);
        assertTrue(factory.isClone(goodBill));
        assertEq(TandaBillV2(payable(goodBill)).router(), address(router));
    }

    // ═══════════════════════════════════════════════════════════════════════════
    // SC-11: Bare implementation contracts locked in constructor
    // ═══════════════════════════════════════════════════════════════════════════

    function test_SC11_bare_implementations_locked_against_direct_initialize() public {
        TandaBillV2 bareV2 = new TandaBillV2();
        FastTandaBillV2 bareFast = new FastTandaBillV2();
        address[] memory seats = _seats3();

        vm.startPrank(attacker);
        vm.expectRevert(TandaBillV2.AlreadyInitialized.selector);
        bareV2.initialize(IERC20(address(usdc)), attacker, seats);

        vm.expectRevert(TandaBillV2.AlreadyInitialized.selector);
        bareV2.initializeFor(IERC20(address(usdc)), attacker, seats, address(router));

        vm.expectRevert(FastTandaBillV2.AlreadyInitialized.selector);
        bareFast.initialize(IFastERC20(address(usdc)), attacker, seats);

        vm.expectRevert(FastTandaBillV2.AlreadyInitialized.selector);
        bareFast.initializeFor(IFastERC20(address(usdc)), attacker, seats, address(router));
        vm.stopPrank();

        assertEq(bareV2.owner(), address(0), "SC-11: bare V2 implementation owner stays zero");
        assertEq(bareFast.owner(), address(0), "SC-11: bare Fast implementation owner stays zero");
    }
}
