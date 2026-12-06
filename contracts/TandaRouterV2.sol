// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "./TandaBillV2.sol";
import {TandaBillFactory} from "./TandaBillFactory.sol";
import {IPermit2} from "./TandaRouter.sol";

/// @title TandaRouterV2 — Phase 2A+ Portal entrypoint with routed addExpense,
///        initiateSettlement, and single-call fundAndInitiate
/// @notice Preserves all SC1–SC10 and A7 invariants from TandaRouter (zero custody,
///         non-zero constructor immutables, strict factory clone verification, unpausable
///         exits & rescue legs) without modifying frozen TandaRouter.
contract TandaRouterV2 {
    address public constant PERMIT2 = 0x000000000022D473030F116dDEE9F6B43aC78BA3;
    uint48 public constant MAX_TTL = 300;

    TandaBillFactory public immutable factory;
    address public immutable USDC;
    address public immutable WLD;
    address public immutable guardian;

    bool public newActivityPaused;

    event BillRouted(address indexed bill, address indexed creator, address indexed token, uint256 seatCount);
    event FundRouted(address indexed bill, address indexed payer, address indexed token, uint256 amount);
    event RoutedCall(address indexed bill, address indexed actor, bytes4 indexed selector);
    event NewActivityPaused(bool paused);

    error ZeroConfig();
    error NotGuardian();
    error DepositsPaused();
    error NotVerifiedClone();
    error ForeignRouter();
    error TokenMismatch();
    error TokenNotAllowed();
    error ZeroAmount();
    error AmountBeyondUint160();
    error InfiniteApprovalBanned();
    error ZeroFuseRejected();
    error AllowanceStale();
    error TtlTooLong();
    error ExactAmountMismatch();
    error PullDeltaMismatch();
    error RoutedFundingExpired();

    constructor(TandaBillFactory _factory, address _usdc, address _wld) {
        if (address(_factory) == address(0) || _usdc == address(0) || _wld == address(0)) {
            revert ZeroConfig();
        }
        if (_factory.tokenA() != _usdc || _factory.tokenB() != _wld) revert TokenMismatch();
        factory = _factory;
        USDC = _usdc;
        WLD = _wld;
        guardian = msg.sender;
    }

    function pauseNewActivity() external {
        if (msg.sender != guardian) revert NotGuardian();
        newActivityPaused = true;
        emit NewActivityPaused(true);
    }

    function resumeNewActivity() external {
        if (msg.sender != guardian) revert NotGuardian();
        newActivityPaused = false;
        emit NewActivityPaused(false);
    }

    function createBill(IERC20 token, address[] calldata seats) external returns (address bill) {
        if (newActivityPaused) revert DepositsPaused();
        _requireAllowedToken(address(token));
        bill = factory.createBillFor(token, seats, msg.sender, address(this));
        emit BillRouted(bill, msg.sender, address(token), seats.length);
    }

    function fundFrom(address billClone, IERC20 token, uint256 amount) external {
        _fundFrom(billClone, token, amount);
    }

    function addExpense(address billClone, uint256 amount) external {
        if (newActivityPaused) revert DepositsPaused();
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.addExpense, (amount)));
    }

    function initiateSettlement(address billClone) external {
        if (newActivityPaused) revert DepositsPaused();
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.initiateSettlement, ()));
    }

    function fundAndInitiate(address billClone, IERC20 token, uint256 amount) external {
        _fundFrom(billClone, token, amount);
        _forward(billClone, abi.encodeCall(TandaBillV2.initiateSettlement, ()));
    }

    function confirm(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.confirmSettlement, (settlementId)));
    }

    function execute(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.executeSettlement, (settlementId)));
    }

    function claim(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.claimSettlement, (settlementId)));
    }

    function refund(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.refundSettlement, (settlementId)));
    }

    function refundExpired(address billClone) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.refundExpired, ()));
    }

    function _fundFrom(address billClone, IERC20 token, uint256 amount) internal {
        if (newActivityPaused) revert DepositsPaused();

        TandaBillFactory.CloneRecord memory rec = _requireVerifiedClone(billClone);
        address t = address(token);
        _requireAllowedToken(t);
        if (rec.token != t) revert TokenMismatch();
        if (block.timestamp > uint256(TandaBillV2(payable(billClone)).expiresAt())) {
            revert RoutedFundingExpired();
        }
        if (amount == 0) revert ZeroAmount();
        if (amount > type(uint160).max) revert AmountBeyondUint160();
        if (amount == type(uint160).max) revert InfiniteApprovalBanned();

        IPermit2 p2 = IPermit2(PERMIT2);
        IPermit2.PackedAllowance memory a = p2.allowance(msg.sender, t, address(this));
        if (a.expiration == 0) revert ZeroFuseRejected();
        if (uint256(a.expiration) <= block.timestamp) revert AllowanceStale();
        if (uint256(a.expiration) > block.timestamp + uint256(MAX_TTL)) revert TtlTooLong();
        if (a.amount == type(uint160).max) revert InfiniteApprovalBanned();
        if (uint256(a.amount) != amount) revert ExactAmountMismatch();

        uint256 balBefore = token.balanceOf(billClone);
        p2.transferFrom(msg.sender, billClone, uint160(amount), t);
        uint256 balAfter = token.balanceOf(billClone);
        if (balAfter < balBefore || balAfter - balBefore != amount) revert PullDeltaMismatch();

        IPermit2.PackedAllowance memory r = p2.allowance(msg.sender, t, address(this));
        if (r.amount > 0 && uint256(r.expiration) > block.timestamp) {
            p2.transferFrom(msg.sender, msg.sender, r.amount, t);
        }

        TandaBillV2(payable(billClone)).creditRouted(amount, msg.sender);
        emit FundRouted(billClone, msg.sender, t, amount);
    }

    function _requireVerifiedClone(address billClone)
        internal view returns (TandaBillFactory.CloneRecord memory rec)
    {
        if (!factory.isClone(billClone)) revert NotVerifiedClone();
        rec = factory.cloneRecord(billClone);
        if (rec.router != address(this)) revert ForeignRouter();
    }

    function _requireAllowedToken(address t) internal view {
        if (t != USDC && t != WLD) revert TokenNotAllowed();
    }

    function _forward(address billClone, bytes memory data) internal {
        bytes4 sel;
        assembly { sel := mload(add(data, 0x20)) }
        (bool success, bytes memory retdata) =
            billClone.call(abi.encodePacked(data, uint160(msg.sender)));
        if (!success) {
            assembly {
                revert(add(retdata, 0x20), mload(retdata))
            }
        }
        emit RoutedCall(billClone, msg.sender, sel);
    }
}
