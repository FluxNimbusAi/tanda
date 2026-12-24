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

    constructor(address _token, address _recipient, address _polRouter) {
        token = _token;
        recipient = _recipient;
        polRouter = _polRouter;
        genesisTimestamp = block.timestamp;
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
    }

    function owner() external pure returns (address) {
        return address(0);
    }
}
