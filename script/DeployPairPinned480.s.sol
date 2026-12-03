// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {TandaRouter} from "../contracts/TandaRouter.sol";

/// @notice Pair-pinned Mainnet-480 deploy sequence for the TandaBill Phase 2A stack.
///         ORDER (ground-truthed against the passing Mainnet480Fork setUp, tanda commit ae7bee67):
///           1) TandaBillV2 impl            (the SLOW 1h/72h lineage — owner ruling 2026-12-03:
///                                            FastTandaBillV2 120s is Sepolia-4801 ONLY)
///           2) TandaBillFactory(impl, USDC, WLD)   SC10 frozen pair immutables
///           3) TandaRouter(factory, USDC, WLD)     ctor enforces factory.tokenA==USDC && tokenB==WLD
///         Constants (no ctor args): PERMIT2 0x000000000022D473030F116dDEE9F6B43aC78BA3, MAX_TTL 300.
/// @dev  CANNOT ACT WITHOUT THE OWNER SIGNER: a keyless run REVERTS at vm.envUint by design
///       (no accidental execution). Broadcast additionally requires the explicit --broadcast flag.
///       The no-key, funds-safe dry-run/proof is test/DeployPairPinned480Fork.t.sol
///       (createSelectFork 480 + vm.deal synthetic sender — a test cannot broadcast). This file
///       embeds no key; Mainnet-480 broadcast stays owner-hands.
contract DeployPairPinned480 is Script {
    address constant USDC_480 = 0x79A02482A880bCE3F13e09Da970dC34db4CD24d1;
    address constant WLD_480  = 0x2cFc85d8E48F8EAB294be644d9E25C3030863003;
    address constant PERMIT2  = 0x000000000022D473030F116dDEE9F6B43aC78BA3;

    function run() external {
        require(block.chainid == 480, "DeployPairPinned480: not World Chain Mainnet 480");
        uint256 pk = vm.envUint("SWARM_480_PRIVATE_KEY"); // present only at owner broadcast; absent => simulate
        address deployer = vm.addr(pk);
        vm.startBroadcast(pk);
        TandaBillV2 impl = new TandaBillV2();
        TandaBillFactory factory = new TandaBillFactory(address(impl), USDC_480, WLD_480);
        TandaRouter router = new TandaRouter(factory, USDC_480, WLD_480);
        vm.stopBroadcast();

        // post-deploy assertions (execute on the simulated or broadcast state)
        require(factory.tokenA() == USDC_480 && factory.tokenB() == WLD_480, "factory pair");
        require(address(router.factory()) == address(factory), "router.factory");
        require(router.USDC() == USDC_480 && router.WLD() == WLD_480, "router pair");
        require(router.PERMIT2() == PERMIT2 && router.MAX_TTL() == 300, "router consts");

        console.log("deployer", deployer);
        console.log("IMPL   ", address(impl));
        console.log("FACTORY", address(factory));
        console.log("ROUTER ", address(router));
    }
}
