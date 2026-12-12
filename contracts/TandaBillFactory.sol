// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "./TandaBillV2.sol";

/// @title TandaBillFactory — one-transaction bill creation via minimal proxies (Gap-1 fix)
/// @notice Deploys EIP-1167 clones of a fixed implementation; each bill's owner is the human
///         creator (msg.sender), never the backend. No upgrades, no pause (kill-pass holds).
/// @dev    W6 proposal. Implementation is immutable by design — changing bill logic means a
///         new factory; old bills keep old rules (settled-escrow safety > feature velocity).
/// @dev    Phase 2A (Guru Master Directive 2026-12-03 §3, SC7/SC8/SC10, A5):
///   - SC7: every clone carries an immutable CREATION RECORD (organizer, token, bound router,
///     paramsHash, createdAt) written ONLY by this non-proxy, non-upgradeable factory at deploy
///     time. isClone() is that record proof — bytecode-hash / implementation-equality checks
///     pass for attacker-deployed clones of the same impl (F12), so they were never enough.
///   - SC8: create + initialize happen in the SAME transaction (organizer, token, params and
///     router bound from the creation record) — zero front-run window for organizer takeover.
///   - SC10: the production constructor pins USDC (6 dec) + WLD (18 dec) as IMMUTABLE frozen
///     token-pair constants (no registry, no setter, no upgrade hook). createBillFor admits
///     allowlist tokens only.
///   - The legacy single-argument constructor keeps the historical shape byte-for-byte for the
///     existing W6-era bills/tests (router-less createBill, arbitrary test tokens).
contract TandaBillFactory {
    /// @notice The shared TandaBillV2 implementation every bill clones.
    address public immutable implementation;

    // ─── Phase 2A frozen configuration (SC10 immutables; legacy factory => all zero) ───

    /// @notice Mainnet token pair member A (480: USDC, 6 decimals). Zero = legacy factory.
    address public immutable tokenA;
    /// @notice Mainnet token pair member B (480: WLD, 18 decimals). Zero = legacy factory.
    address public immutable tokenB;
    /// @notice Deployer permitted to perform the optional one-shot canonicalRouter seal (SC-4).
    address public immutable factoryDeployer;
    /// @notice Optional one-shot canonical router pin; once locked, createBillFor rejects all others.
    address public canonicalRouter;

    /// @notice Registry of bills created through this factory (off-chain indexing UX).
    mapping(address => bool) public isBill;

    /// @notice SC7 creation record — the only clone proof TandaRouter trusts. Written exactly
    ///         once per clone inside createBill/createBillFor, never mutated, never removable:
    ///         this contract is non-proxy and has no update path (constructor immutables only).
    struct CloneRecord {
        address organizer;   // human creator (SC4 origin anchor)
        address token;       // frozen single bill token
        address router;      // static TandaRouter bound at deploy (0 = legacy direct bill)
        bytes32 paramsHash;  // keccak(token, organizer, seats) — creation-integrity anchor
        uint64 createdAt;    // deploy timestamp (0 = no record => not a factory clone)
    }
    mapping(address => CloneRecord) private _records;

    event BillCreated(address indexed bill, address indexed creator, address indexed token, uint256 seatCount);
    event CanonicalRouterLocked(address indexed router);

    error CreateFailed();
    error NotBill();
    error NoSeats();
    error TooManySeats();
    error ZeroConfig();
    error TokenNotAllowed();
    error UnauthorizedRouter();
    error NotFactoryDeployer();

    /// @notice Canonical constructor. Legacy W6-era sites (existing tests, deploy scripts)
    ///         deploy with the (0, 0) token pair: no allowlist mode, createBill keeps exact
    ///         historical semantics (arbitrary test tokens, router-less records). The Phase 2A
    ///         PRODUCTION constructor (480) pins the frozen USDC/WLD pair (SC10); a
    ///         half-configured pair is rejected outright (§3.2 zero-placeholder law — the
    ///         TandaRouter constructor additionally refuses to bind to a pair-less factory).
    constructor(address _implementation, address _tokenA, address _tokenB) {
        if (_implementation == address(0)) revert ZeroConfig();
        if ((address(0) == _tokenA) != (address(0) == _tokenB)) revert ZeroConfig();
        implementation = _implementation;
        tokenA = _tokenA;
        tokenB = _tokenB;
        factoryDeployer = msg.sender;
    }

    /// @notice SC-4: optional one-shot canonical router pin after TandaRouter deploys against
    ///         this factory. Once set, cannot be mutated or cleared.
    function lockCanonicalRouter(address _router) external {
        if (msg.sender != factoryDeployer) revert NotFactoryDeployer();
        if (canonicalRouter != address(0) || _router == address(0) || _router.code.length == 0) {
            revert ZeroConfig();
        }
        canonicalRouter = _router;
        emit CanonicalRouterLocked(_router);
    }

    /// @notice Create a bill: clone → initialize(token, msg.sender, seats) — one transaction,
    ///         MiniKit sendTransaction-compatible. Caller must include themselves explicitly
    ///         in `seats` to hold a payout share — no implicit seat.
    /// @dev    Allowlist mode (frozen pair set at construction): even the legacy-shape
    ///         creation admits ONLY the two frozen tokens (SC10).
    function createBill(IERC20 token, address[] calldata seats) external returns (address bill) {
        if (tokenA != address(0) && address(token) != tokenA && address(token) != tokenB) {
            revert TokenNotAllowed();
        }
        bill = _create(token, msg.sender, seats, address(0));
    }

    /// @notice Phase 2A routed creation: same atomic create + initialize shape, but the clone
    ///         is bound to `routerBound` via initializeFor and its record carries the frozen
    ///         allowlist token. SC10: only the factory's immutable pair is admitted.
    /// @dev    SC-4 hardened: msg.sender MUST be `routerBound` itself (a deployed router
    ///         contract), preventing any EOA or third party from spoofing organizer or router
    ///         bindings; if `canonicalRouter` is locked, only that exact router may call.
    function createBillFor(IERC20 token, address[] calldata seats, address organizer, address routerBound)
        external returns (address bill)
    {
        if (address(token) != tokenA && address(token) != tokenB) revert TokenNotAllowed();
        if (routerBound == address(0) || organizer == address(0)) revert ZeroConfig();
        if (msg.sender != routerBound || routerBound.code.length == 0) revert UnauthorizedRouter();
        if (canonicalRouter != address(0) && routerBound != canonicalRouter) revert UnauthorizedRouter();
        bill = _create(token, organizer, seats, routerBound);
    }

    /// @dev SC7+SC8: CREATE the EIP-1167 minimal proxy, seal its creation record, and run its
    ///      initializer — all inside the SAME transaction, before any other actor can observe
    ///      or touch the fresh address (zero front-run window). A5: the proxy carries ZERO
    ///      per-clone immutables (fixed 45-byte runtime; everything is clone storage).
    function _create(IERC20 token, address organizer, address[] calldata seats, address routerBound)
        internal returns (address bill)
    {
        if (seats.length == 0) revert NoSeats();
        if (seats.length > 256) revert TooManySeats();

        address impl = implementation;
        // EIP-1167: 10 B deployer header + runtime (10 B prefix + 20 B addr + 15 B footer) = 55 B.
        // encodePacked guarantees the byte layout — no hand-rolled mstore offsets.
        bytes memory init = abi.encodePacked(
            hex"3d602d80600a3d3981f3363d3d373d3d3d363d73",
            impl,
            hex"5af43d82803e903d91602b57fd5bf3"
        );
        assembly {
            bill := create(0, add(init, 0x20), mload(init))
        }
        if (bill == address(0)) revert CreateFailed();
        isBill[bill] = true;

        // SC7 creation record — written here and only here, at deploy time.
        _records[bill] = CloneRecord({
            organizer: organizer,
            token: address(token),
            router: routerBound,
            paramsHash: keccak256(abi.encode(address(token), organizer, seats)),
            // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
            // forge-lint: disable-next-line(unsafe-typecast)
            createdAt: uint64(block.timestamp)
        });

        if (routerBound == address(0)) {
            // Seats are established atomically inside initialize: the factory is msg.sender of
            // initialize(), not the bill owner, so the public addSeat owner gate cannot apply there.
            TandaBillV2(payable(bill)).initialize(token, organizer, seats);
        } else {
            // Phase 2A lineage: identical atomic create+initialize, plus the frozen router bind
            // and bill-level MAX_HOLD rescue clock (expiresAt) — same tx, zero front-run (SC8).
            TandaBillV2(payable(bill)).initializeFor(token, organizer, seats, routerBound);
        }
        emit BillCreated(bill, organizer, address(token), seats.length);
    }

    /// @notice SC7 clone proof: true iff this factory DEPLOYED the address (creation record
    ///         exists). Never writable by any other path; no setter exists (§3.3).
    function isClone(address bill) external view returns (bool) {
        return _records[bill].createdAt != 0;
    }

    /// @notice Full creation record (indexers + TandaRouter authorization read this).
    function cloneRecord(address bill) external view returns (CloneRecord memory) {
        return _records[bill];
    }

    /// @notice Trusted forwarder (MiniKit entrypoint-gate remediation): the static
    ///         factory is the single Contract Entrypoint; bill logic runs in the clone,
    ///         so per-clone escrow isolation and approve-to-clone semantics are intact.
    ///         The caller address is appended to calldata; the clone's _caller() decodes
    ///         it (msg.sender == factory proves this path). Revert data bubbles unchanged.
    function callBill(address bill, bytes calldata data) external {
        if (!isBill[bill]) revert NotBill();
        (bool success, bytes memory retdata) =
            bill.call(abi.encodePacked(data, uint160(msg.sender)));
        if (!success) {
            assembly {
                revert(add(retdata, 0x20), mload(retdata))
            }
        }
    }
}
