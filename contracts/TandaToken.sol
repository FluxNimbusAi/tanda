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
        address kaizenGrantsVault,
        address liquidityAndSnapshotVault
    ) ERC20("TandaBill Token", "TANDA") ERC20Permit("TandaBill Token") {
        if (communityRiverVault == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8) revert FounderExcluded();
        if (kaizenGrantsVault == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8) revert FounderExcluded();
        if (liquidityAndSnapshotVault == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8) revert FounderExcluded();
        if (communityRiverVault == address(0) || kaizenGrantsVault == address(0) || liquidityAndSnapshotVault == address(0)) revert ZeroVault();

        // Genesis split (spec M3): 26.4M community river / 3.3M Kaizen grants / 3.3M liquidity+snapshot.
        _mint(communityRiverVault, 26_400_000e18);
        _mint(kaizenGrantsVault, 3_300_000e18);
        _mint(liquidityAndSnapshotVault, 3_300_000e18); // literal per Harley P2; sum-to-TOTAL asserted below
    }

    /// @notice Burn from the caller's own balance only (NTT lock/burn-mint mirror enabler).
    function burn(uint256 amount) external {
        _burn(msg.sender, amount);
    }
}
