// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter} from "../contracts/TandaRouter.sol";
import {TandaRouterV2} from "../contracts/TandaRouterV2.sol";
import {Test} from "forge-std/Test.sol";

contract MockTokenRouterV2 {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 a) external {
        balanceOf[to] += a;
    }

    function transfer(address to, uint256 a) external returns (bool) {
        require(balanceOf[msg.sender] >= a, "insufficient");
        balanceOf[msg.sender] -= a;
        balanceOf[to] += a;
        return true;
    }

    function transferFrom(address f, address t, uint256 a) external returns (bool) {
        require(balanceOf[f] >= a, "insufficient");
        require(allowance[f][msg.sender] >= a, "allowance");
        balanceOf[f] -= a;
        balanceOf[t] += a;
        allowance[f][msg.sender] -= a;
        return true;
    }

    function approve(address sp, uint256 a) external returns (bool) {
        allowance[msg.sender][sp] = a;
        return true;
    }
}

contract MockPermit2RouterV2 {
    struct PackedAllowance {
        uint160 amount;
        uint48 expiration;
        uint48 nonce;
    }

    mapping(address => mapping(address => mapping(address => PackedAllowance))) public slot;

    function allowance(address owner, address token, address spender)
        external view returns (PackedAllowance memory)
    {
        return slot[owner][token][spender];
    }

    function approve(address token, address spender, uint160 amount, uint48 expiration) external {
        PackedAllowance storage p = slot[msg.sender][token][spender];
        p.amount = amount;
        p.expiration = expiration;
        p.nonce += 1;
    }

    function transferFrom(address from, address to, uint160 amount, address token) external {
        PackedAllowance storage p = slot[from][token][msg.sender];
        require(p.expiration >= block.timestamp, "expired");
        require(p.amount >= amount, "allowance");
        p.amount -= amount;
        require(MockTokenRouterV2(token).transferFrom(from, to, uint256(amount)), "transferFrom");
    }
}

contract TandaRouterV2Test is Test {
    address constant PERMIT2 = 0x000000000022D473030F116dDEE9F6B43aC78BA3;

    MockTokenRouterV2 usdc;
    MockTokenRouterV2 wld;
    TandaBillFactory factory;
    TandaRouter legacyRouter;
    TandaRouterV2 routerV2;

    address alice = address(0xA11CE);
    address bob = address(0xB0B);
    address carol = address(0xCA5);
    address outsider = address(0xD401);

    function setUp() public {
        vm.etch(PERMIT2, address(new MockPermit2RouterV2()).code);
        usdc = new MockTokenRouterV2();
        wld = new MockTokenRouterV2();
        factory = new TandaBillFactory(address(new TandaBillV2()), address(usdc), address(wld));
        legacyRouter = new TandaRouter(factory, address(usdc), address(wld));
        routerV2 = new TandaRouterV2(factory, address(usdc), address(wld));

        usdc.mint(alice, 1_000_000e6);
        wld.mint(alice, 1_000e18);
    }

    function _seats3() internal view returns (address[] memory s) {
        s = new address[](3);
        s[0] = alice;
        s[1] = bob;
        s[2] = carol;
    }

    function _arm(address payer, address token, address spender, uint256 amount, uint48 ttl) internal {
        vm.startPrank(payer);
        MockTokenRouterV2(token).approve(PERMIT2, amount);
        MockPermit2RouterV2(PERMIT2).approve(token, spender, uint160(amount), uint48(block.timestamp + ttl));
        vm.stopPrank();
    }

    function test_create_addExpense_fund_initiate_confirm_execute_claim_usdc() public {
        vm.prank(alice);
        address bill = routerV2.createBill(IERC20(address(usdc)), _seats3());

        vm.prank(alice);
        routerV2.addExpense(bill, 90e6);

        _arm(alice, address(usdc), address(routerV2), 90e6, 120);
        vm.prank(alice);
        routerV2.fundFrom(bill, IERC20(address(usdc)), 90e6);

        vm.prank(alice);
        routerV2.initiateSettlement(bill);

        vm.prank(alice); routerV2.confirm(bill, 0);
        vm.prank(bob); routerV2.confirm(bill, 0);
        vm.prank(carol); routerV2.confirm(bill, 0);

        vm.warp(block.timestamp + 3601);
        routerV2.execute(bill, 0);

        vm.prank(alice); routerV2.claim(bill, 0);
        vm.prank(bob); routerV2.claim(bill, 0);
        vm.prank(carol); routerV2.claim(bill, 0);

        assertEq(usdc.balanceOf(bill), 0);
        assertEq(usdc.balanceOf(bob), 30e6);
        assertEq(usdc.balanceOf(carol), 30e6);
        assertEq(usdc.balanceOf(address(routerV2)), 0, "A7 zero custody");
    }

    function test_fundAndInitiate_singleTx_18dec_wld_and_zero_custody() public {
        vm.prank(alice);
        address bill = routerV2.createBill(IERC20(address(wld)), _seats3());

        uint256 total = 6e18 + 1;
        vm.prank(alice);
        routerV2.addExpense(bill, total);

        _arm(alice, address(wld), address(routerV2), total, 120);
        vm.prank(alice);
        routerV2.fundAndInitiate(bill, IERC20(address(wld)), total);

        assertTrue(TandaBillV2(payable(bill)).settlementInitiated(), "initiated atomically");
        assertEq(wld.balanceOf(bill), total);
        assertEq(wld.balanceOf(address(routerV2)), 0, "A7 zero custody");

        vm.prank(alice); routerV2.confirm(bill, 0);
        vm.prank(bob); routerV2.confirm(bill, 0);
        vm.prank(carol); routerV2.confirm(bill, 0);
        vm.warp(block.timestamp + 3601);
        routerV2.execute(bill, 0);
        vm.prank(alice); routerV2.claim(bill, 0);
        vm.prank(bob); routerV2.claim(bill, 0);
        vm.prank(carol); routerV2.claim(bill, 0);
        assertEq(wld.balanceOf(bill), 0);
    }

    function test_pauseBlocksNewActivity_and_exitsRemainUnpausable() public {
        vm.prank(alice);
        address bill = routerV2.createBill(IERC20(address(usdc)), _seats3());

        routerV2.pauseNewActivity();

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.DepositsPaused.selector);
        routerV2.addExpense(bill, 30e6);

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.DepositsPaused.selector);
        routerV2.initiateSettlement(bill);

        _arm(alice, address(usdc), address(routerV2), 30e6, 120);
        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.DepositsPaused.selector);
        routerV2.fundAndInitiate(bill, IERC20(address(usdc)), 30e6);

        // Resume, fund, re-pause, and confirm rescue remains unpausable (A10)
        routerV2.resumeNewActivity();
        vm.prank(alice);
        routerV2.fundFrom(bill, IERC20(address(usdc)), 30e6);
        routerV2.pauseNewActivity();

        vm.warp(TandaBillV2(payable(bill)).expiresAt() + 1);
        uint256 beforeBal = usdc.balanceOf(alice);
        vm.prank(outsider);
        routerV2.refundExpired(bill);
        assertEq(usdc.balanceOf(alice) - beforeBal, 30e6, "A10 rescue unpausable");
    }

    function test_notVerifiedClone_and_foreignRouter_reverted_on_new_methods() public {
        vm.prank(alice);
        address foreignBill = legacyRouter.createBill(IERC20(address(usdc)), _seats3());

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.ForeignRouter.selector);
        routerV2.addExpense(foreignBill, 10e6);

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.ForeignRouter.selector);
        routerV2.initiateSettlement(foreignBill);

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.ForeignRouter.selector);
        routerV2.fundAndInitiate(foreignBill, IERC20(address(usdc)), 10e6);

        vm.prank(alice);
        vm.expectRevert(TandaRouterV2.NotVerifiedClone.selector);
        routerV2.addExpense(outsider, 10e6);
    }

    function test_sourceLocks_A7_and_ZeroStub() public view {
        string memory src = vm.readFile("contracts/TandaRouterV2.sol");
        assertGt(bytes(src).length, 0);
        assertFalse(_contains(src, "receive("), "no receive()");
        assertFalse(_contains(src, "fallback("), "no fallback()");
        assertFalse(_contains(src, "tx.origin"), "no tx.origin");
        assertFalse(_contains(src, "extcodesize"), "no extcodesize");
        assertFalse(_contains(src, "0x0000000000000000000000000000000000000000"), "no zero stub");
    }

    function _contains(string memory h, string memory n) internal pure returns (bool) {
        bytes memory hb = bytes(h);
        bytes memory nb = bytes(n);
        if (nb.length > hb.length) return false;
        for (uint256 i = 0; i + nb.length <= hb.length; i++) {
            bool ok = true;
            for (uint256 j = 0; j < nb.length; j++) {
                if (hb[i + j] != nb[j]) { ok = false; break; }
            }
            if (ok) return true;
        }
        return false;
    }
}
