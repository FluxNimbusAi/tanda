// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test, console} from "forge-std/Test.sol";
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter} from "../contracts/TandaRouter.sol";

/// @notice DRY-RUN (zero broadcast) of the pair-pinned Mainnet-480 deploy on a LIVE 480 fork.
///         Proves the exact constructor sequence + post-deploy assertions against the real
///         USDC/WLD/PERMIT2 bytecode, and captures deploy gas. Gated by RUN_480_FORK=1 so the
///         default CI lane stays network-independent (mirrors Mainnet480Fork.t.sol).
contract DeployPairPinned480ForkTest is Test {
    address constant USDC_480 = 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1;
    address constant WLD_480  = 0x2cFc85d8E48F8EAB294be644d9E25C3030863003;
    address constant PERMIT2  = 0x000000000022D473030F116dDEE9F6B43aC78BA3;
    string  constant RPC_DEFAULT = "https://worldchain-mainnet.g.alchemy.com/public";
    address deployer = address(0xD3011000); // synthetic; funded on the fork only

    function setUp() public {
        if (!vm.envOr("RUN_480_FORK", false)) vm.skip(true);
        vm.createSelectFork(vm.envOr("WORLDCHAIN_480_RPC_URL", RPC_DEFAULT));
        assertEq(block.chainid, 480, "fork must be World Chain Mainnet 480");
        assertTrue(USDC_480.code.length > 0, "USDC real on 480");
        assertTrue(WLD_480.code.length > 0, "WLD real on 480");
        vm.deal(deployer, 1 ether);
    }

    function test_pair_pinned_deploy_gas_and_assertions() public {
        uint256 g0 = gasleft();
        vm.startPrank(deployer);
        TandaBillV2 impl = new TandaBillV2();
        uint256 gImpl = g0 - gasleft(); g0 = gasleft();
        TandaBillFactory factory = new TandaBillFactory(address(impl), USDC_480, WLD_480);
        uint256 gFac = g0 - gasleft(); g0 = gasleft();
        TandaRouter router = new TandaRouter(factory, USDC_480, WLD_480);
        uint256 gRouter = g0 - gasleft();
        // routed createBill smoke (no token transfer — clone + initialize + creation record)
        address[] memory s = new address[](2); s[0] = deployer; s[1] = address(0xB0B);
        address bill = router.createBill(IERC20(USDC_480), s);
        vm.stopPrank();
        uint256 totalDeployGas = gImpl + gFac + gRouter;

        // ── post-deploy assertions ──
        assertEq(factory.tokenA(), USDC_480);
        assertEq(factory.tokenB(), WLD_480);
        assertEq(address(router.factory()), address(factory));
        assertEq(router.USDC(), USDC_480);
        assertEq(router.WLD(), WLD_480);
        assertEq(router.PERMIT2(), PERMIT2);
        assertEq(uint256(router.MAX_TTL()), 300);
        assertTrue(factory.isClone(bill), "bill is factory-verified clone");
        assertEq(TandaBillV2(payable(bill)).router(), address(router), "clone bound to router");
        // owner() lives on the CLONE (factory/router are non-Ownable): SC4 binds the human organizer.
        assertEq(TandaBillV2(payable(bill)).owner(), deployer, "clone owner == deployer/organizer (SC4)");
        assertFalse(factory.isClone(address(impl)), "impl itself is not a clone");
        // A10: a fresh deploy MUST be live — pauseNewActivity blocks only createBill/fundFrom; initial flag false.
        assertFalse(router.newActivityPaused(), "A10: router live at deploy (newActivityPaused==false)");

        uint256 basefee = block.basefee;
        if (basefee < 1) basefee = 1;
        console.log("DEPLOY GAS impl", gImpl);
        console.log("DEPLOY GAS factory", gFac);
        console.log("DEPLOY GAS router", gRouter);
        console.log("DEPLOY GAS total", totalDeployGas);
        console.log("fork basefee wei", basefee);
        console.log("est ETH wei (totalGas * basefee)", uint256(totalDeployGas) * basefee);
    }
}
