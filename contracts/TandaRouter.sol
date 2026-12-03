// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20, IPermit2Transfer} from "./TandaBillV2.sol";
import {TandaBillFactory} from "./TandaBillFactory.sol";

/// @notice Full Permit2 AllowanceTransfer surface the Phase 2A bundle legs exercise.
///         Extends the lineage's pull-only IPermit2Transfer (TandaBillV2.sol) — same
///         canonical deployment, no new external dependency. AllowanceTransfer semantics
///         pinned by the production runtime fixture (test/lib/permit2-4801.hex, ADR-0010):
///         an approve() with expiration==0 stores a same-block fuse (never a live
///         unlimited slot), and transferFrom validates `expiration >= block.timestamp`.
interface IPermit2 is IPermit2Transfer {
    struct PackedAllowance {
        uint160 amount;
        uint48 expiration;
        uint48 nonce;
    }

    function allowance(address owner, address token, address spender)
        external view returns (PackedAllowance memory);

    function approve(address token, address spender, uint160 amount, uint48 expiration) external;
}

/// @title TandaRouter — Phase 2A SINGLE static World App Portal entrypoint
/// @notice Gates (Guru Master Directive 2026-12-03 §3, PR #259/261 SC1–SC10 + A3/A5/A7/A8/A10):
///   - Routes createBill, fundFrom, confirm, execute, claim and refund ONLY to factory-verified
///     clones (SC7 creation-record proof; spoof clones with no record never touch funds).
///   - The router is BOTH the approved Permit2 spender AND the sole caller of
///     IPermit2(PERMIT2).transferFrom(msg.sender, billClone, uint160(amount), token): funds move
///     user -> billClone atomically with ZERO custody here (A7 — no payable entrypoint, no
///     catch-all entrypoint,
///     no token-holding code path anywhere in this contract).
///   - SC1: rejects a zero/unarmed expiration and any stored ttl > MAX_TTL (300 s).
///   - SC2: rejects uint160.max (infinite-approval sentinel) on BOTH the amount and the armed
///     slot; after the exact pull, any residual allowance is consumed-and-cleared in the same
///     tx (client bundle additionally ends with the literal permit2.approve(token, router, 0, 0)
///     lockdown leg — exercised in test/TandaRouterPhase2A.t.sol + Mainnet 480 fork suite).
///   - SC3: approved == pulled == credited, enforced via on-chain allowance read, exact-amount
///     binding and the SC9 balance-delta proof before the clone credit.
///   - SC4/A3: actor := msg.sender AT THE ROUTER — no fund/confirm/execute/claim/refund call
///     accepts an actor or payer calldata argument; no tx.origin, no EOA-only checks, no
///     extcodesize checks (World App wallets are ERC-4337 smart accounts).
///   - SC9: snapshot balanceOf(token, clone) before AND after the single transferFrom; the
///     delta must equal the amount BEFORE any state write or clone callback (checks-effects-
///     interactions; a fee-on-transfer / short-pull token can never forge a credit).
///   - A10 (Guru catch #2): pauseNewActivity() can block ONLY createBill and fundFrom.
///     confirm, execute, claim, refund and refundExpired are structurally unpausable — they
///     contain no reference to the pause flag. refundExpired additionally runs DIRECTLY on the
///     clone (zero dependency on this router) once block.timestamp > expiresAt.
/// @dev  Zero 0x0000 placeholder anywhere: USDC/WLD/factory are constructor-pinned immutables
///     (SC10, frozen token pair — no registry, no setter, no upgrade hook) and the constructor
///     rejects zero addresses outright.
contract TandaRouter {
    // ─── Canonical constants (§3.3 — same address on 480 and 4801, byte-verified 9,152 B) ───

    address public constant PERMIT2 = 0x000000000022D473030F116dDEE9F6B43aC78BA3;

    /// @notice SC1: the router accepts a Permit2 slot only while it was armed for a window
    ///         of at most 300 seconds from the current block.
    uint48 public constant MAX_TTL = 300;

    // ─── SC10 frozen configuration (immutables; constructor-rejected zeros) ───

    TandaBillFactory public immutable factory;
    /// @notice World Chain Mainnet (480) Circle-native USDC, 6 decimals.
    address public immutable USDC;
    /// @notice World Chain Mainnet (480) WLD, 18 decimals.
    address public immutable WLD;
    /// @notice Sole key able to pause/resume NEW ACTIVITY ONLY (A10 — never lifecycle exits).
    address public immutable guardian;

    /// @notice A10 deposit-only pause flag. Read ONLY by createBill and fundFrom below.
    bool public newActivityPaused;

    // ─── Events ───

    event BillRouted(address indexed bill, address indexed creator, address indexed token, uint256 seatCount);
    event FundRouted(address indexed bill, address indexed payer, address indexed token, uint256 amount);
    event RoutedCall(address indexed bill, address indexed actor, bytes4 indexed selector);
    event NewActivityPaused(bool paused);

    // ─── Errors ───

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
        // Single frozen token pair across the whole stack (§3.3 / SC10): the factory's
        // deploy-time immutables must name the SAME tokens this router will pull.
        if (_factory.tokenA() != _usdc || _factory.tokenB() != _wld) revert TokenMismatch();
        factory = _factory;
        USDC = _usdc;
        WLD = _wld;
        guardian = msg.sender;
    }

    // ─── A10 deposit-only pause ───

    /// @notice Blocks ONLY new bills and new deposits. Structurally impossible to block
    ///         confirm / execute / claim / refund / refundExpired (A10 catch #2).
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

    // ─── Routed lifecycle ───

    /// @notice Create a factory-recorded clone bound to THIS router. createBill leg: pausable.
    /// @dev    SC4: organizer := msg.sender (the human behind the router); never calldata.
    ///         SC8: the factory runs create + initializeFor + record in the SAME transaction,
    ///         so there is zero front-run window on the fresh clone.
    function createBill(IERC20 token, address[] calldata seats) external returns (address bill) {
        if (newActivityPaused) revert DepositsPaused();
        _requireAllowedToken(address(token));
        // createBillFor derives no authority from its caller beyond gas: organizer and router
        // binding are recorded verbatim from THIS contract's msg.sender, and only this router
        // can ever credit or drive the clone (initializeFor binds it; fundFrom re-checks).
        bill = factory.createBillFor(token, seats, msg.sender, address(this));
        emit BillRouted(bill, msg.sender, address(token), seats.length);
    }

    /// @notice The ONLY fund path: pulls `amount` of `token` from msg.sender's Permit2 slot
    ///         (armed by the client bundle as spender == this router) straight into the clone.
    /// @dev    Bundle shape per §3.1: [1] conditional erc20.approve(PERMIT2, amount) targeting
    ///         the TOKEN (virgin wallets), [2] PERMIT2.approve(token, router, amount,
    ///         uint48(block.timestamp + ttl<=300)), [3] fundFrom here, [4] residual-clear
    ///         permit2.approve(token, router, 0, 0) — same tx, zero standing allowance.
    ///         SC1–SC4 + SC9 + SC10 enforced below, in checks-effects-interactions order.
    function fundFrom(address billClone, IERC20 token, uint256 amount) external {
        if (newActivityPaused) revert DepositsPaused();

        // ── checks (no token movement, no state, no callbacks yet) ──
        TandaBillFactory.CloneRecord memory rec = _requireVerifiedClone(billClone); // SC7/A10
        address t = address(token);
        _requireAllowedToken(t);                                  // SC10 — before any pull
        if (rec.token != t) revert TokenMismatch();                // clone is single-token; no cross-route
        if (block.timestamp > uint256(TandaBillV2(payable(billClone)).expiresAt())) {
            revert RoutedFundingExpired();                         // A10: expired bills take rescue traffic only
        }
        if (amount == 0) revert ZeroAmount();
        if (amount > type(uint160).max) revert AmountBeyondUint160();
        if (amount == type(uint160).max) revert InfiniteApprovalBanned();           // SC2

        IPermit2 p2 = IPermit2(PERMIT2);
        IPermit2.PackedAllowance memory a = p2.allowance(msg.sender, t, address(this));
        if (a.expiration == 0) revert ZeroFuseRejected();                            // SC1
        if (uint256(a.expiration) <= block.timestamp) revert AllowanceStale();       // SC1 (stale/expired slot)
        if (uint256(a.expiration) > block.timestamp + uint256(MAX_TTL)) revert TtlTooLong(); // SC1 ttl<=300s
        if (a.amount == type(uint160).max) revert InfiniteApprovalBanned();          // SC2 (armed side)
        if (uint256(a.amount) != amount) revert ExactAmountMismatch();               // SC3 exact binding

        // ── the single pull + SC9 delta proof ──
        // actor := msg.sender (SC4). Funds move user -> billClone directly; this contract
        // never holds or routes them (A7 zero custody).
        uint256 balBefore = token.balanceOf(billClone);
        p2.transferFrom(msg.sender, billClone, uint160(amount), t);
        uint256 balAfter = token.balanceOf(billClone);
        if (balAfter < balBefore || balAfter - balBefore != amount) revert PullDeltaMismatch(); // SC9/SC3

        // ── SC2 consume-and-clear: a compliant Permit2 slot is now zero (exact binding made
        //    approval == pull), but any residual (short-pull accounting, repeated stale arm)
        //    is burned back to the payer in the SAME tx — zero standing allowance left as a
        //    drain vector, zero value moved away from the payer. ──
        IPermit2.PackedAllowance memory r = p2.allowance(msg.sender, t, address(this));
        if (r.amount > 0 && uint256(r.expiration) > block.timestamp) {
            p2.transferFrom(msg.sender, msg.sender, r.amount, t);
        }

        // ── effects (clone credit only AFTER custody proof) ──
        // SC4: payer passed to the clone is the router's OWN msg.sender, never calldata.
        // The clone gate (msg.sender == router) plus this call-site makes the credit
        // attributable exactly to the human whose tokens moved (F5 closed).
        TandaBillV2(payable(billClone)).creditRouted(amount, msg.sender);            // SC3 credited
        emit FundRouted(billClone, msg.sender, t, amount);
    }

    /// @notice Route a seat confirmation. NOT pausable (A10). SC4: actor := msg.sender.
    function confirm(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.confirmSettlement, (settlementId)));
    }

    /// @notice Route settlement execution. NOT pausable (A10).
    function execute(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.executeSettlement, (settlementId)));
    }

    /// @notice Route a pull-claim. NOT pausable (A10).
    function claim(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.claimSettlement, (settlementId)));
    }

    /// @notice Route a MAX_HOLD settlement refund. NOT pausable (A10).
    function refund(address billClone, uint256 settlementId) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.refundSettlement, (settlementId)));
    }

    /// @notice Convenience route to the clone's self-rescue. NOT pausable (A10) — and the
    ///         same rescue works directly on the clone with this router paused or gone.
    function refundExpired(address billClone) external {
        _requireVerifiedClone(billClone);
        _forward(billClone, abi.encodeCall(TandaBillV2.refundExpired, ()));
    }

    // ─── Internals ───

    /// @dev SC7: the immutable creation record is the clone proof. The clone must also be
    ///      bound to THIS router (initializeFor sealed it at deploy time) — a same-impl
    ///      attacker clone of the same impl, or a foreign-router clone, never passes.
    function _requireVerifiedClone(address billClone)
        internal view returns (TandaBillFactory.CloneRecord memory rec)
    {
        if (!factory.isClone(billClone)) revert NotVerifiedClone();
        rec = factory.cloneRecord(billClone);
        if (rec.router != address(this)) revert ForeignRouter();
    }

    function _requireAllowedToken(address t) internal view {
        // SC10: frozen pair only — no registry, no fallback branch.
        if (t != USDC && t != WLD) revert TokenNotAllowed();
    }

    /// @notice Trusted-forwarder leg (lineage-proven factory.callBill pattern): the appended
    ///         uint160 tail is readable by the clone ONLY when msg.sender == clone.router(),
    ///         so a forged tail from any other caller is inert (TandaBillV2._caller fallback).
    function _forward(address billClone, bytes memory data) internal {
        bytes4 sel;
        assembly { sel := mload(add(data, 0x20)) } // encodeCall sites are always >= 4 bytes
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
