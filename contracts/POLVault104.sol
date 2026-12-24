// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract POLVault104 {
    using SafeERC20 for IERC20;

    address public immutable token;
    address public immutable recipient;
    address public immutable polRouter;

    uint256 public constant TOTAL_POL_WEI = 660_000e18;
    uint256 public constant VESTING_EPOCHS = 104;
    uint256 public constant EPOCH_DURATION = 7 days;

    uint256 public immutable genesisTimestamp;
    uint256 public released;

    error ZeroAddress();
    error ZeroPinnedAddress(address account);

    event POLReleased(address indexed recipient, uint256 amount, uint256 totalReleased);

    constructor(address _token, address _recipient, address _polRouter) {
        if (_token == address(0) || _recipient == address(0) || _polRouter == address(0)) {
            revert ZeroAddress();
        }
        
        // Reject zero-pinned addresses on recipient (Founder OG, Nimbus, Flux, ValorCorp, MasterDeploy, Epoch1Attester)
        if (_isZeroPinned(_recipient)) {
            revert ZeroPinnedAddress(_recipient);
        }

        token = _token;
        recipient = _recipient;
        polRouter = _polRouter;
        genesisTimestamp = block.timestamp;
    }

    /// @notice Returns true for permanently zero-pinned founder, torch, and treasury addresses.
    function isZeroPinned(address account) public pure returns (bool) {
        return account == 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8 // FOUNDER_EXCLUDED
            || account == 0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1 // NIMBUS_TORCH_1
            || account == 0x3339c511143da4c1654d6a5210A1BBACFa10e1f3 // FLUX_TORCH_2
            || account == 0xFBF30eB4998048d17321Fb916366469bc6308aCC // VALORCORP_ZERO_PIN
            || account == 0x881D8EF5174CC57393120a9B798462F96d107975 // MASTER_DEPLOY_BLOCKED
            || account == 0x9a59fD7274084429fA11EA5575C509a7682062B3; // EPOCH1_HOT_ATTESTER
    }

    function _isZeroPinned(address account) internal pure returns (bool) {
        return isZeroPinned(account);
    }

    function vested(uint256 epochsElapsed) public pure returns (uint256) {
        uint256 elapsed = epochsElapsed > VESTING_EPOCHS ? VESTING_EPOCHS : epochsElapsed;
        return (TOTAL_POL_WEI * elapsed) / VESTING_EPOCHS;
    }

    function release() external {
        uint256 epochsElapsed = (block.timestamp - genesisTimestamp) / EPOCH_DURATION;
        uint256 vestedAmount = vested(epochsElapsed);
        require(vestedAmount > released, "No funds to release");

        uint256 due = vestedAmount - released;
        released += due;

        IERC20(token).safeTransfer(recipient, due);
        
        emit POLReleased(recipient, due, released);
    }

    function owner() external pure returns (address) {
        return address(0);
    }
}
