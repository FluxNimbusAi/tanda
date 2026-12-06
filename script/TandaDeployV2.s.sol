// SPDX-License-Identifier: MIT OR Apache-2.0
pragma solidity >=0.8.13 <0.9.0;

import {Script, console} from "../lib/forge-std/src/Script.sol";
import {TandaBillV2} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";

/// @notice Parameterized V2.1 deploy (card t_a480f6c1 outcome 3 / #307): no addresses are
///         hardcoded except the documented 4801 example. Production shape uses the SC10
///         3-arg factory constructor pinning USDC+WLD immutables; legacy (0,0) stays
///         available for testnet single-token lanes.
/// @dev Usage:
///   IMPL_ADDRESS=<0x.. optional reuse> USDC_ADDRESS=<token> WLD_ADDRESS=<0x.. or 0x0> ///   forge script script/TandaDeployV2.s.sol --rpc-url <url> --broadcast
///   World Chain Sepolia (4801) example token: 0x66145f38cBAC35Ca6F1Dfb4914dF98F1614aeA88
///   Pass values explicitly via env; do not rely on comments (SSOT: scripts/ssot.json).
contract TandaDeployV2 is Script {
    function run() external {
        address usdc = vm.envOr("USDC_ADDRESS", address(0));
        require(usdc != address(0), "Set USDC_ADDRESS env var");
        address wld = vm.envOr("WLD_ADDRESS", address(0));
        address implEnv = vm.envOr("IMPL_ADDRESS", address(0));

        vm.startBroadcast();
        TandaBillV2 impl = implEnv == address(0) ? new TandaBillV2() : TandaBillV2(implEnv);
        // SC10 production pair only when BOTH tokens supplied (constructor rejects a
        // half-pair with ZeroConfig); otherwise the canonical legacy W6 shape (0,0).
        TandaBillFactory factory = wld != address(0)
            ? new TandaBillFactory(address(impl), usdc, wld)
            : new TandaBillFactory(address(impl), address(0), address(0));
        vm.stopBroadcast();

        require(address(factory.implementation()) == address(impl), "Impl mismatch");
        console.log("implProd:", address(factory.implementation()));
        console.log("facProd:", address(factory));
        console.log("usdc:", usdc);
        console.log("wld:", wld);
        console.log("Deploy verified (factory lineage). Post receipt to repo + courier lane.");
    }
}
