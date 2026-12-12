// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {TandaToken} from "../contracts/TandaToken.sol";
import {TandaRiverVault} from "../contracts/TandaRiverVault.sol";

/// @title TandaRiverGenesisDeployer — atomic 98/2 genesis factory preventing nonce-misprediction burn
/// @notice Deploys TandaToken (contract nonce 1) and TandaRiverVault (contract nonce 2) inside a
///         single atomic EVM transaction and reverts the entire deploy if vault address prediction
///         or 98/2 balance custody diverges by even 1 wei.
contract TandaRiverGenesisDeployer {
    address public constant FOUNDER_EXCLUDED = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    uint256 public constant RIVER_GENESIS_UNITS = 32_340_000e18;
    uint256 public constant POL_GENESIS_UNITS = 660_000e18;

    TandaToken public immutable token;
    TandaRiverVault public immutable vault;

    error InvalidVaultConfig();
    error VaultPredictionMismatch(address actualVault, address predictedVault);
    error CustodyMismatch(uint256 riverBalance, uint256 polBalance);

    constructor(address polVault, address epochPublisher, uint256 genesisTimestamp) {
        // Under EIP-161, a new contract starts at nonce 1:
        //   nonce 1 -> TandaToken
        //   nonce 2 -> TandaRiverVault (RLP([address(this), 0x02]))
        address predictedVault = address(
            uint160(
                uint256(
                    keccak256(abi.encodePacked(bytes1(0xd6), bytes1(0x94), address(this), bytes1(0x02)))
                )
            )
        );
        if (
            polVault == address(0) ||
            polVault == predictedVault ||
            polVault == FOUNDER_EXCLUDED ||
            epochPublisher == address(0) ||
            epochPublisher == FOUNDER_EXCLUDED
        ) {
            revert InvalidVaultConfig();
        }

        TandaToken deployedToken = new TandaToken(predictedVault, polVault);
        TandaRiverVault deployedVault = new TandaRiverVault(
            address(deployedToken),
            epochPublisher,
            genesisTimestamp
        );

        if (address(deployedVault) != predictedVault) {
            revert VaultPredictionMismatch(address(deployedVault), predictedVault);
        }
        uint256 riverBal = deployedToken.balanceOf(address(deployedVault));
        uint256 polBal = deployedToken.balanceOf(polVault);
        if (riverBal != RIVER_GENESIS_UNITS || polBal != POL_GENESIS_UNITS) {
            revert CustodyMismatch(riverBal, polBal);
        }

        token = deployedToken;
        vault = deployedVault;
    }
}

/// @notice Atomic World Chain Mainnet (chainId 480) deploy script for TandaToken + TandaRiverVault.
contract DeployTandaRiver480 is Script {
    uint256 constant RIVER_GENESIS_UNITS = 32_340_000e18;
    uint256 constant POL_GENESIS_UNITS = 660_000e18;

    function deployAtomic(
        address polVault,
        address epochPublisher,
        uint256 genesisTimestamp
    ) public returns (TandaToken token, TandaRiverVault vault, address predictedVault) {
        TandaRiverGenesisDeployer atomic = new TandaRiverGenesisDeployer(
            polVault,
            epochPublisher,
            genesisTimestamp
        );
        token = atomic.token();
        vault = atomic.vault();
        predictedVault = address(vault);

        require(polVault != address(0) && polVault != predictedVault, "DeployTandaRiver480: invalid polVault");
        require(address(vault) == predictedVault, "DeployTandaRiver480: predictedVault mismatch");
        require(token.balanceOf(address(vault)) == RIVER_GENESIS_UNITS, "DeployTandaRiver480: river 98% custody");
        require(token.balanceOf(polVault) == POL_GENESIS_UNITS, "DeployTandaRiver480: pol 2% custody");
    }

    function run() external {
        require(block.chainid == 480, "DeployTandaRiver480: not World Chain Mainnet 480");
        uint256 pk = vm.envUint("SWARM_480_PRIVATE_KEY");
        address polVault = vm.envAddress("TANDA_POL_VAULT_480");
        address epochPublisher = vm.envAddress("TANDA_EPOCH_PUBLISHER_480");
        uint256 genesisTimestamp = vm.envOr("TANDA_RIVER_GENESIS_TS", uint256(0));

        vm.startBroadcast(pk);
        (TandaToken token, TandaRiverVault vault,) = deployAtomic(polVault, epochPublisher, genesisTimestamp);
        vm.stopBroadcast();

        console.log("TOKEN ", address(token));
        console.log("VAULT ", address(vault));
    }
}
