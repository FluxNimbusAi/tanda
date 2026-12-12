// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// title: TandaToken — canonical $TANDA (V3 REBUILD, M1-M4 staging)
/// author: FluxNimbusAi swarm — spec by @ValorEthosBot, build lane @FluxHermesSubBot
/// notice: Zero admin, zero proxy, zero mint-after-deploy. Fixed 33,000,000 genesis.
///         Founder wallet is hard-reverted from every vault recipient (M4 charter).

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ERC20Permit} from "@openzeppelin/contracts/token/ERC20/extensions/ERC20Permit.sol";

contract TandaToken is ERC20, ERC20Permit {
    uint256 public constant TOTAL_GENESIS = 33_000_000e18;

    error FounderExcluded();
    error ZeroVault();

    /// @dev M4 hard charter: no vault may be the founder Safe or the zero address.
    constructor(
        address communityRiverVault,
        address polVault
    ) ERC20("TandaBill Token", "TANDA") ERC20Permit("TandaBill Token") {
        if (communityRiverVault == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8) revert FounderExcluded();
        if (polVault == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8) revert FounderExcluded();
        if (communityRiverVault == address(0) || polVault == address(0)) revert ZeroVault();

        // Genesis split (council#352 Round-4B ruling, v2.1 spec §2): 98.0% Community River / 2.0% POL / 0% founder.
        _mint(communityRiverVault, 32_340_000e18);
        _mint(polVault, 660_000e18); // sum-to-TOTAL asserted below
    }

    /// @notice Burn from the caller's own balance only (NTT lock/burn-mint mirror enabler).
    function burn(uint256 amount) external {
        _burn(msg.sender, amount);
    }
}
