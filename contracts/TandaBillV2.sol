// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {SafeERC20Minimal} from "./SafeERC20Minimal.sol";

/// @notice Minimal ERC-20 interface (USDC on World Chain).
interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

/// @notice Minimal Permit2 AllowanceTransfer pull surface (ADR-0010). Canonical deployment
///         0x000000000022D473030F116dDEE9F6B43aC78BA3 — same address on every chain.
interface IPermit2Transfer {
    function transferFrom(address from, address to, uint160 amount, address token) external;
}

/// @title TandaBillV2 — split-bill expense ledger with short-hold settlement escrow (clonable)
/// @notice W6 revision of TandaBill (W5, verified @0x8644…b12). Design invariants (kill-pass):
///   1. No key custody: no upgrade, no pause, no recovery. Settlement is logic-only.
///   2. No ROSCA pots: this contract is split-bill only.
///   3. Fee-free MVP: no protocol fee.
///   4. World ID soft gate: seats are verified humans (off-chain IDKit), formation is not orb-gated.
///   5. Short-hold escrow: funds held only for the settlement window after ALL invited seats
///      confirm; if confirmation never completes, funds MUST NOT sit forever — MAX_HOLD
///      refund escape (Gap-5 fix, v2).
/// @dev v2 changes vs W5:
///   - initialize() instead of constructor immutables → minimal-proxy clone compatible (Gap-1 fix).
///   - seat-confirmation bitmap per settlement; execute gated on fullyConfirmedAt + WINDOW (Gap-2 fix).
///   - MAX_HOLD (72h) refund escape to funder when not all seats confirm (invariant-5 completion).
///   - seat roster cap 256 (uint256 mask); duplicate-seat guard via seatIdOf (documented design).
///   - Gap-3 ruling (pending Flux sign-off): MVP stays owner-fronted — addExpense/fundEscrow are
///     owner-only by design; Expense.paidBy records the funder == owner. Refund returns to owner.
/// @dev v2.1 (P0.1a pull-claim): settlement leg switched push-loop → per-seat pull
///      (PaymentSplitter pattern, backlog option (a), TANDA_W10_BACKLOG_20261116.md).
///      executeSettlement now only OPENS claims; each seat pulls its payout via
///      claimSettlement(). Removes the reverting/blacklisted-receiver escrow deadlock:
///      one bad receiver can no longer block the whole settlement leg.
contract TandaBillV2 {
    // ─── Types ────────────────────────────────────────────────────────────

    struct Seat {
        address wallet;      // World App wallet address
        uint64  joinedAt;    // unix timestamp
        bool    active;      // seat is active in this bill
    }

    struct Expense {
        uint256 amount;      // in the bill's token units (USDC = 6 decimals)
        address paidBy;      // wallet that paid (v2 MVP: always owner — Gap-3 ruling)
        uint64  addedAt;     // unix timestamp
        bool    settled;     // included in a settlement
    }

    struct Settlement {
        uint256 totalAmount;    // total distributed
        uint256[] payouts;      // per-seat payout amounts (dense over active seats at initiation)
        uint64  settledAt;      // unix timestamp when funds released (0 = pending)
        uint64  initiatedAt;    // unix timestamp when settlement was initiated
        uint256 expectedMask;   // snapshot: bit i set = seat i invited to confirm
        uint256 confirmedMask;  // bit i set = seat i confirmed
        uint256 claimedMask;    // P0.1a: bit i set = seat i pulled its payout (post-execute)
        uint64  fullyConfirmedAt; // 0 until every expected seat confirmed
        bool    refunded;       // escrow returned to funder via refundSettlement
    }

    // ─── State ────────────────────────────────────────────────────────────

    IERC20 public token;        // v2: storage slot (was immutable) — clone-compatible
    address public owner;       // bill creator (set via initialize by the factory)
    bool private _initialized;  // clone-guard: initialize() exactly once

    Seat[] public seats;
    /// @notice wallet -> seat id + 1 (0 = not a seat). Duplicate-seat guard + O(1) confirm lookup.
    mapping(address => uint256) public seatIdOf;

    Expense[] public expenses;
    Settlement[] public settlements;

    uint256 public escrowBalance;
    bool public settlementInitiated;
    /// @notice Creator factory; enables the trusted-forwarder _caller() path (MiniKit
    ///         entrypoint gate). Zero = legacy direct deploy -> _caller falls back to
    ///         msg.sender, so W5-era bills keep exact semantics.
    address public factory;

    // V2.1/H3 (#306): rescue page cursor state + caps. One Rescue per bill; the page
    // machine bounds refundExpired() work per call independent of payer count N.
    struct Rescue { uint256 scanCursor; uint256 payCursor; uint256 markCursor; uint256 paidTotal; bool done; }
    Rescue internal _rescue;

    // ─── UGLY-2 seat gate (World ID Sybil defense) ──────────────────────────
    /// @notice Per-bill nullifier burn ledger: a World ID nullifier used for a seat is
    ///         permanently un-reusable on this bill. The nullifier is deterministic per
    ///         (rp_id, action), so a per-bill ledger is the right scope - one human
    ///         holds at most one seat per bill, and may still join other bills. Zero
    ///         address = unused. Declared after `factory` so existing clone storage
    ///         slots keep their layout (append-only).
    mapping(bytes32 => address) public seatNullifierOf;
    /// @notice keccak256(signal) recorded at grant time - forensic binding of the
    ///         proof signal ("0x<bill>:0x<wallet>" lowercase, canonical) to the grant.
    ///         The contract stores the hash and never re-checks the format; the
    ///         verifier route enforces exact-match law (indexer seat_grants precedent).
    mapping(bytes32 => bytes32) public seatNullifierSignalHash;

    // ─── Phase 2A (TandaRouter) — APPEND-ONLY storage slots (A5: clone values live in
    //     storage, never in per-clone immutables; existing slot layout is untouched) ───

    /// @notice Static portal entrypoint this clone is bound to (set by initializeFor, only
    ///         via the factory, same tx as creation — SC7/SC8). Zero = legacy bill.
    address public router;
    /// @notice A10 rescue clock: bill-level MAX_HOLD horizon. Seeded at initialization and
    ///         refreshed at every initiateSettlement so refundExpired() tracks exactly the
    ///         lineage refund clock (block.timestamp > expiresAt ⇒ self-rescue is open).
    uint64 public expiresAt;
    /// @notice A8/SC3 per-payer pulled accumulator (bill is single-token, so the (payer,
    ///         token) accumulator ≡ this slot). sum(pulled) == token.balanceOf(this) holds
    ///         across all state transitions under the funded-seat invariant; refunds return
    ///         EXACT stored amounts — never a recomputed split (6-dec USDC / 18-dec WLD dust
    ///         deterministic).
    mapping(address => uint256) public pulled;
    /// @notice payer => index + 1 into _payers (enumerable roster for the refundExpired sweep).
    mapping(address => uint256) private _payerSlot;
    address[] private _payers;


    uint64 public constant SETTLEMENT_WINDOW = 1 hours; // hold after full confirmation
    uint64 public constant MAX_HOLD = 72 hours;         // refund escape if never confirmed
    uint256 public constant MAX_SEATS = 256;            // roster cap = uint256 mask width
    uint256 public constant MAX_PAYERS = 512;           // H3 (#306): payer roster push cap
    uint256 public constant REFUND_PAGE = 48;           // H3 (#306): max slots touched per refundExpired page

    // ─── Events ───────────────────────────────────────────────────────────

    event BillInitialized(address indexed token, address indexed owner);
    event SeatAdded(uint256 indexed seatId, address indexed wallet, uint64 joinedAt);
    event SeatRemoved(uint256 indexed seatId, address indexed wallet);
    event SeatWalletRotated(uint256 indexed seatId, address indexed from, address indexed to);
    /// @notice Emitted by registerSeat when a World ID nullifier is burned into a seat.
    event SeatGranted(uint256 indexed seatId, address indexed wallet, bytes32 indexed nullifier,
                      bytes32 signalHash);

    event ExpenseAdded(uint256 indexed expenseId, address indexed paidBy, uint256 amount);
    event EscrowFunded(address indexed funder, uint256 amount);
    event SettlementInitiated(uint256 indexed settlementId, uint256 totalAmount, uint256 expectedSeats);
    event SeatConfirmed(uint256 indexed settlementId, uint256 indexed seatId);
    event SettlementFullyConfirmed(uint256 indexed settlementId, uint64 at);
    event SettlementExecuted(uint256 indexed settlementId, uint256 totalAmount, uint64 settledAt);
    event SeatPayoutClaimed(uint256 indexed settlementId, uint256 indexed seatId, address indexed wallet, uint256 amount);
    event SettlementRefunded(uint256 indexed settlementId, uint256 amount);

    // ─── Phase 2A events (additive; lineage schemas untouched — Engine92 pin holds) ───

    /// @notice refundExpired() returned a payer's EXACT stored pulled amount (A8).
    event PulledRefunded(address indexed payer, uint256 amount);
    /// @notice Post-expiry self-rescue sweep completed (A10).
    event ExpiredRescueCompleted(address indexed triggerer, uint256 total);

    // ─── Errors ────────────────────────────────────────────────────────────

    error NotOwner();
    error AlreadyInitialized();
    error SeatNotFound(uint256 seatId);
    error SeatInactive(uint256 seatId);
    error DuplicateSeat(address wallet);
    error ZeroWallet();
    error NotSeatOrOwner();
    error SeatRotationClosed();
    error RotationWindowLocked();
    error TooManySeats();
    error SettlementNotFound();
    error AlreadySettled();
    error NotAwaitingConfirmations();
    error NotAnExpectedSeat();
    error AlreadyConfirmed();
    error NotFullyConfirmed();
    error WindowNotElapsed();
    error NotYetClaimable();
    error PayoutAlreadyClaimed();
    error RefundNotAvailable();
    error EscrowEmpty();
    error NoActiveSeats();
    error TokenTransferFailed();
    error SettlementInitiatedAlready();

    // ─── Phase 2A errors (TandaRouter lane) ───

    error ZeroRouter();               ///< initializeFor with a zero entrypoint bind
    error NotRouter();                ///< creditRouted: only the bound TandaRouter credits escrow
    error RoutedFundingExpired();     ///< routed deposits close at expiresAt (rescue lane only)
    error RefundNotExpired();         ///< refundExpired before block.timestamp > expiresAt
    error NotFundedParticipant();     ///< direct refundExpired caller holds no pulled credit
    error SettlementCommitted();      ///< a fully-confirmed open settlement is payout-committed
    error LedgerDesync();             ///< sum(pulled) != token.balanceOf(this): sweep would not be exact
    error PayerRosterFull();          ///< H3: _payers.push bounded at MAX_PAYERS
    error RescueAlreadyCompleted();   ///< H3: terminal rescue page is idempotent-proof
    error ZeroNullifier();
    error NullifierUsed(bytes32 nullifier);


    // ─── Initializer (clone-compatible; replaces constructor) ─────────────

    /// @notice SC-11: lock the bare implementation contract at deployment so it can never be
    ///         initialized directly; EIP-1167 clones start with zeroed storage (_initialized == false).
    constructor() {
        _initialized = true;
    }

    /// @notice Set token + creator + initial roster exactly once. Only the factory calls this
    ///         (during createBill) — seats are established atomically inside initialization.
    function initialize(IERC20 _token, address creator, address[] calldata initialSeats) external {
        if (!(!_initialized)) revert AlreadyInitialized();
        _initialized = true;
        factory = msg.sender; // trusted-forwarder anchor (direct call: msg.sender == factory)
        token = _token;
        owner = creator;
        for (uint256 i = 0; i < initialSeats.length; i++) {
            if (seatIdOf[initialSeats[i]] != 0) revert DuplicateSeat(initialSeats[i]);
            if (seats.length >= MAX_SEATS) revert TooManySeats();
            // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
            // forge-lint: disable-next-line(unsafe-typecast)
            seats.push(Seat({wallet: initialSeats[i], joinedAt: uint64(block.timestamp), active: true}));
            seatIdOf[initialSeats[i]] = seats.length;
            // forge-lint: disable-next-line(unsafe-typecast)
            emit SeatAdded(seats.length - 1, initialSeats[i], uint64(block.timestamp));
        }
        // Phase 2A: seed the A10 rescue clock (bill-level MAX_HOLD horizon).
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        expiresAt = uint64(block.timestamp) + MAX_HOLD;
        emit BillInitialized(address(_token), creator);
    }

    /// @notice Phase 2A routed initializer — called by the non-proxy factory ONLY in the same
    ///         transaction as the clone CREATE (factory.createBillFor; SC8 zero front-run window).
    ///         Byte-identical lineage behavior (token, owner, roster, factory anchor, rescue
    ///         clock) plus the static TandaRouter bind. Everything lives in clone storage —
    ///         EIP-1167 proxies carry no per-clone immutables (A5).
    function initializeFor(IERC20 _token, address creator, address[] calldata initialSeats, address _router)
        external
    {
        if (!(!_initialized)) revert AlreadyInitialized();
        if (_router == address(0)) revert ZeroRouter();
        _initialized = true;
        factory = msg.sender; // trusted-forwarder anchor (the deploying factory IS msg.sender here)
        router = _router;     // static Portal entrypoint bound at creation
        token = _token;
        owner = creator;
        // forge-lint: disable-next-line(unsafe-typecast)
        expiresAt = uint64(block.timestamp) + MAX_HOLD;
        for (uint256 i = 0; i < initialSeats.length; i++) {
            if (seatIdOf[initialSeats[i]] != 0) revert DuplicateSeat(initialSeats[i]);
            if (seats.length >= MAX_SEATS) revert TooManySeats();
            // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
            // forge-lint: disable-next-line(unsafe-typecast)
            seats.push(Seat({wallet: initialSeats[i], joinedAt: uint64(block.timestamp), active: true}));
            seatIdOf[initialSeats[i]] = seats.length;
            // forge-lint: disable-next-line(unsafe-typecast)
            emit SeatAdded(seats.length - 1, initialSeats[i], uint64(block.timestamp));
        }
        emit BillInitialized(address(_token), creator);
    }

    /// @notice Recovers the original sender for factory/router-forwarded calls: the canonical
    ///         factory's callBill (and the Phase 2A TandaRouter legs) append the caller's
    ///         20-byte address to calldata.
    ///         Direct EOA/script calls (msg.sender != factory && != router) fall back to
    ///         msg.sender, and a forged trailing tail cannot spoof (fallback branch ignores it).
    function _caller() internal view returns (address forwarded) {
        if ((msg.sender == factory || msg.sender == router) && msg.data.length >= 20) {
            assembly {
                forwarded := shr(96, calldataload(sub(calldatasize(), 20)))
            }
        } else {
            forwarded = msg.sender;
        }
    }

    // ─── Seat management (owner only, pre-settlement) ─────────────────────

    function addSeat(address wallet) external {
        if (!(_caller() == owner)) revert NotOwner();
        // H-01/BS-3.2 (#185): roster freeze applies to ALL seat-mutation legs.
        // Symmetric with registerSeat/removeSeat.
        if (!(!settlementInitiated)) revert SettlementInitiatedAlready();
        if (seatIdOf[wallet] != 0) revert DuplicateSeat(wallet);
        if (seats.length >= MAX_SEATS) revert TooManySeats();
        uint256 seatId = seats.length;
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        seats.push(Seat({wallet: wallet, joinedAt: uint64(block.timestamp), active: true}));
        seatIdOf[wallet] = seatId + 1;
        // forge-lint: disable-next-line(unsafe-typecast)
        emit SeatAdded(seatId, wallet, uint64(block.timestamp));
    }

    /// @notice World ID Sybil gate (UGLY-2): grants a seat only to a human whose proof
    ///         nullifier has never been used on this bill - one human, one seat,
    ///         enforced by contract. Off-chain (WorldIDVerifier proxy + verify route)
    ///         authenticates the proof; the burn ledger ensures even a malicious or
    ///         compromised grant path can never double-seat the same human here.
    /// @dev    Owner-gated like every seat mutation (addSeat/removeSeat precedent,
    ///         Gap-3 MVP ruling). Roster freezes after settlement initiation exactly as
    ///         removeSeat does. signal = exact proof signal bytes; storage binds
    ///         keccak256(signal). Revert order pinned by goldens:
    ///         owner -> freeze -> zero nullifier -> zero wallet -> replay -> duplicate -> capacity.
    function registerSeat(bytes32 nullifier, address wallet, bytes calldata signal) external {
        if (!(_caller() == owner)) revert NotOwner();
        if (!(!settlementInitiated)) revert SettlementInitiatedAlready();
        if (nullifier == bytes32(0)) revert ZeroNullifier();
        if (wallet == address(0)) revert ZeroWallet();
        if (seatNullifierOf[nullifier] != address(0)) revert NullifierUsed(nullifier);
        if (seatIdOf[wallet] != 0) revert DuplicateSeat(wallet);
        if (seats.length >= MAX_SEATS) revert TooManySeats();
        bytes32 signalHash = keccak256(signal);
        // CEI: burn-ledger writes complete before any roster mutation
        seatNullifierOf[nullifier] = wallet;
        seatNullifierSignalHash[nullifier] = signalHash;
        uint256 seatId = seats.length;
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        seats.push(Seat({wallet: wallet, joinedAt: uint64(block.timestamp), active: true}));
        seatIdOf[wallet] = seatId + 1;
        // forge-lint: disable-next-line(unsafe-typecast)
        emit SeatAdded(seatId, wallet, uint64(block.timestamp));
        emit SeatGranted(seatId, wallet, nullifier, signalHash);
    }

    /// @dev Forbidden after any settlement initiation (roster freeze — W5 ruling stands).
    function removeSeat(uint256 seatId) external {
        if (!(_caller() == owner)) revert NotOwner();
        if (!(!settlementInitiated)) revert SettlementInitiatedAlready();
        if (seatId >= seats.length) revert SeatNotFound(seatId);
        if (!seats[seatId].active) revert SeatInactive(seatId);
        seats[seatId].active = false;
        seatIdOf[seats[seatId].wallet] = 0; // re-invitable at a new id (mask snapshot stays)
        emit SeatRemoved(seatId, seats[seatId].wallet);
    }

    /// @notice Rotate a seat's payout wallet. Confirm/payout state is seat-indexed, so
    ///         rotation preserves it exactly. P0.1: un-dead-locks confirmed escrow when a
    ///         seat wallet rejects inbound USDC (reverting receiver / blacklisted address).
    /// @dev    SC-2 hardened: callable ONLY by the current seat wallet holder itself
    ///         (an owner may rotate only a seat whose wallet IS owner). Allowed while the
    ///         latest settlement is open (and pre-initiation). Seat-gate policy (W8): frontend
    ///         must collect a fresh World ID proof from newWallet before exposing this action.
    function rotateSeatWallet(uint256 seatId, address newWallet) external {
        if (seatId >= seats.length) revert SeatNotFound(seatId);
        if (!seats[seatId].active) revert SeatInactive(seatId);
        if (newWallet == address(0)) revert ZeroWallet();
        address caller = _caller();
        if (caller != seats[seatId].wallet) revert NotSeatOrOwner();
        if (settlements.length > 0) {
            Settlement storage last = settlements[settlements.length - 1];
            if (last.settledAt != 0 || last.refunded) revert SeatRotationClosed();
            // Ratified split-lock + SC-2 self-only hardening:
            //  - confirmed seat-self rotation locked inside the settlement window;
            //    unconfirmed seats may always fix their own payout wallet
            if (last.fullyConfirmedAt != 0) {
                bool inWindow = block.timestamp < uint256(last.fullyConfirmedAt) + SETTLEMENT_WINDOW;
                if (inWindow && (last.confirmedMask & (uint256(1) << seatId)) != 0) revert RotationWindowLocked();
            }
        }
        if (seatIdOf[newWallet] != 0) revert DuplicateSeat(newWallet);
        address old = seats[seatId].wallet;
        seatIdOf[old] = 0; // CEI: fixup mappings before emit
        seats[seatId].wallet = newWallet;
        seatIdOf[newWallet] = seatId + 1;
        emit SeatWalletRotated(seatId, old, newWallet);
    }

    // ─── Expense + escrow (owner-fronted MVP — Gap-3 ruling) ──────────────

    function addExpense(uint256 amount) external {
        if (!(_caller() == owner)) revert NotOwner();
        uint256 expenseId = expenses.length;
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        expenses.push(Expense({amount: amount, paidBy: _caller(), addedAt: uint64(block.timestamp), settled: false}));
        emit ExpenseAdded(expenseId, _caller(), amount);
    }

    function fundEscrow(uint256 amount) external {
        // HIGH-2 (XIXI-DESIGN-02): hardened pull - no-return-data tokens no longer DoS funding.
        SafeERC20Minimal.safeTransferFrom(address(token), _caller(), address(this), amount);
        _creditPulled(_caller(), amount);
    }

    // ─── Permit2 single-tap funding (ADR-0010 · W2.5-1) ──────────────────

    /// @notice Canonical Uniswap Permit2 — identical CREATE2 address on every chain
    ///         (runtime verified live 2026-11-19, 9152 B; ADR-0010).
    address public constant PERMIT2 = 0x000000000022D473030F116dDEE9F6B43aC78BA3;

    /// @notice Amount exceeds Permit2's uint160 allowance domain: the explicit downcast
    ///         below would silently TRUNCATE instead of reverting (ADR-0010 E5). Guard it.
    error Permit2AmountTooLarge();

    /// @notice Single-tap escrow funding via Permit2 AllowanceTransfer (MiniKit v2 bundle
    ///         step 3; ADR-0010). Pulls `amount` of the bill token from the payer's
    ///         Permit2 allowance to THIS clone — no token-layer approval to the bill needed.
    ///         payer = _caller() so the factory forwarder path attributes funds to the human
    ///         wallet (E8); the allowance is keyed [payer][token][clone], preserving per-bill
    ///         escrow isolation. Legacy fundEscrow() stays byte-intact (both paths coexist).
    function fundEscrowFromPermit2(uint256 amount) external {
        address payer = _caller();
        if (amount > type(uint160).max) revert Permit2AmountTooLarge();
        IPermit2Transfer(PERMIT2).transferFrom(payer, address(this), uint160(amount), address(token));
        _creditPulled(payer, amount);
    }

    // ─── Phase 2A: TandaRouter credit + A10 structural self-rescue ──────────────

    /// @notice Records a routed Permit2 pull AFTER the router's SC9 balance-delta proof.
    ///         Only the bound router may credit: actor := the router's OWN msg.sender (SC4 —
    ///         the clone-side msg.sender is always the router, so an unverified actor arg
    ///         would be full member impersonation, F5; the msg.sender == router gate closes
    ///         that vector because only TandaRouter can pass it).
    function creditRouted(uint256 amount, address payer) external {
        if (msg.sender != router) revert NotRouter();
        if (payer == address(0)) revert ZeroWallet();
        // forge-lint: disable-next-line(block-timestamp)
        if (block.timestamp > uint256(expiresAt)) revert RoutedFundingExpired();
        _creditPulled(payer, amount);
    }

    /// @notice A10 (Guru catch #2): permissionless post-expiry self-rescue. Once
    ///         block.timestamp > expiresAt (MAX_HOLD horizon), ANY funded participant invokes
    ///         this DIRECTLY on the clone — the msg.sender == router gate is bypassed for
    ///         this post-expiry path only, with zero dependency on TandaRouter — or routed
    ///         through the (unpausable) router lane. Refunds pay EXACT stored pulled amounts
    ///         per payer (A8): never a recomputed split, so 6-dec USDC and 18-dec WLD dust
    ///         return deterministically.
    /// @dev    CEI: every accumulator zeroes BEFORE its transfer (a reverting/hooked token
    ///         cannot double-pay). A fully-confirmed open settlement blocks the sweep — that
    ///         escrow is payout-committed and its claim lane can never be paused either.
    ///         The custody equality check makes the sweep exact or a typed no-op revert.
    /// @notice V2.1/H3 test surface: rescue page machine state.
    function rescueState() external view returns (uint256 scanCursor, uint256 payCursor, uint256 markCursor, uint256 paidTotal, bool done) {
        Rescue storage rs = _rescue;
        return (rs.scanCursor, rs.payCursor, rs.markCursor, rs.paidTotal, rs.done);
    }

    function refundExpired() external {
        address actor = _caller();
        Rescue storage rs = _rescue;
        if (rs.done) revert RescueAlreadyCompleted();
        // A10 gate binds the FIRST page of a rescue only (funded participant or bound
        // router); later pages are permissionless page drivers (H3) - the money must keep
        // flowing out of the expired bill regardless of who pushes the cursor.
        if (rs.scanCursor == 0 && rs.payCursor == 0 && rs.markCursor == 0
            && msg.sender != router && pulled[actor] == 0) revert NotFundedParticipant();
        // forge-lint: disable-next-line(block-timestamp)
        if (!(block.timestamp > uint256(expiresAt))) revert RefundNotExpired();

        uint256 m = settlements.length;
        // P0 commit guard (H3-bounded): up to REFUND_PAGE settlements scanned per call.
        while (rs.scanCursor < m) {
            uint256 end = rs.scanCursor + REFUND_PAGE;
            if (end > m) end = m;
            for (uint256 i = rs.scanCursor; i < end; i++) {
                Settlement storage st = settlements[i];
                if (st.settledAt == 0 && !st.refunded && st.fullyConfirmedAt != 0) revert SettlementCommitted();
            }
            rs.scanCursor = end;
        }
        // H1 custody precheck, ONCE per rescue: strict equality replaced by an under-balance
        // tripwire. sum(pulled) == escrowBalance holds at every transition (credit +/settle -
        // in lockstep, A8/SC9), so the precheck is O(1) - the old O(N) total loop is gone.
        // Surplus custody (dust) is now skimmable, never a life-brick: it stays in the bill,
        // and LedgerDesync remains a genuine bug tripwire for UNDER-custody only.
        if (rs.payCursor == 0 && token.balanceOf(address(this)) < escrowBalance) revert LedgerDesync();
        // P1 refund sweep (H3-bounded + H1 min()-drawdown inherited from _settlePulled):
        // pay EXACT stored pulled, capped by live available balance; zero BEFORE the call.
        uint256 n = _payers.length;
        if (rs.payCursor < n) {
            uint256 avail = token.balanceOf(address(this));
            uint256 end = rs.payCursor + REFUND_PAGE;
            if (end > n) end = n;
            for (uint256 i = rs.payCursor; i < end; i++) {
                address p = _payers[i];
                uint256 pq = pulled[p];
                if (pq == 0) { rs.payCursor = i + 1; continue; }
                uint256 amt = pq < avail ? pq : avail;
                // avail exhausted with pulled remaining = genuine under-custody: tripwire,
                // not a silent stall (precheck proved custody sufficient at sweep start).
                if (amt == 0) revert LedgerDesync();
                unchecked { pulled[p] = pq - amt; avail -= amt; rs.paidTotal += amt; }
                SafeERC20Minimal.safeTransfer(address(token), p, amt);
                emit PulledRefunded(p, amt);
                rs.payCursor = i + 1;
            }
        }
        // P2 terminal marking (H3-bounded; M1 parity: rescue is terminal for EVERY
        // settlement, roster freeze lifts, recurring bill reopens for its next ritual).
        if (rs.payCursor >= n && rs.markCursor < m) {
            uint256 end = rs.markCursor + REFUND_PAGE;
            if (end > m) end = m;
            for (uint256 i = rs.markCursor; i < end; i++) {
                if (!settlements[i].refunded) settlements[i].refunded = true;
            }
            rs.markCursor = end;
        }
        if (rs.payCursor >= n && rs.markCursor >= m) {
            rs.done = true;
            if (_allSettlementsDrained()) settlementInitiated = false;
            escrowBalance = 0;
            emit ExpiredRescueCompleted(actor, rs.paidTotal);
        }
    }

    /// @dev Shared credit tail for EVERY fund path (legacy fundEscrow, ADR-0010
    ///      fundEscrowFromPermit2, routed creditRouted): sum(pulled) keeps pace with
    ///      token.balanceOf(this) across all state transitions (A8/SC9).
    function _creditPulled(address payer, uint256 amount) internal {
        if (_rescue.done) _rescue = Rescue(0, 0, 0, 0, false); // recurring bill: fresh funds re-open the rescue lane
        // SC-3: re-seed an expired horizon ONLY when starting a fresh recurring round on a
        // 100% drained bill (zero unallocated escrow and all prior settlements drained).
        if (escrowBalance == 0 && settlements.length > 0 && _allSettlementsDrained()
            && block.timestamp > uint256(expiresAt)) {
            // forge-lint: disable-next-line(block-timestamp, unsafe-typecast)
            expiresAt = uint64(block.timestamp) + MAX_HOLD;
        }
        if (_payerSlot[payer] == 0) {
            if (_payers.length >= MAX_PAYERS) revert PayerRosterFull(); // H3 defense-in-depth
            _payerSlot[payer] = _payers.length + 1;
            _payers.push(payer);
        }
        pulled[payer] += amount;
        escrowBalance += amount;
        emit EscrowFunded(payer, amount);
    }

    function _allSettlementsResolved() internal view returns (bool) {
        for (uint256 i = 0; i < settlements.length; i++) {
            Settlement storage prev = settlements[i];
            if (prev.settledAt == 0 && !prev.refunded) return false;
        }
        return true;
    }

    /// @dev Offsets an outbound settlement payment (pull-claim / lineage refund) against the
    ///      recipient's pulled accumulator, capped at its stored amount: a wallet claiming
    ///      beyond its own funding leaves the residual on the ledger, and the refundExpired
    ///      custody equality keeps the rescue sweep honest instead of overpaying. Under the
    ///      funded-seat invariant (payer == payee) sum(pulled) == balanceOf(this) holds at
    ///      every transition.
    function _settlePulled(address who, uint256 amount) internal {
        // H2 (qwen4-max audit @459aa500): an outbound payout MUST reduce sum(pulled) by
        // EXACTLY the amount leaving the contract, even when the recipient under-funded it
        // (co-pay / owner-fronted split). The old recipient-only cap dropped the residual on
        // the ledger -> sum(pulled) > balanceOf(this) permanently -> refundExpired bricked for
        // the bill's whole life. Draw the recipient's own accumulator first, then the pooled
        // payers, so the A8/SC9 custody equality stays TRUE on every honest transition and
        // LedgerDesync remains a genuine bug tripwire rather than a life-brick.
        uint256 p = pulled[who];
        uint256 take = p < amount ? p : amount;
        if (take != 0) pulled[who] = p - take;
        uint256 residual = amount - take;
        for (uint256 i = 0; i < _payers.length && residual != 0; i++) {
            address q = _payers[i];
            uint256 pq = pulled[q];
            if (pq == 0) continue;
            uint256 t = pq < residual ? pq : residual;
            unchecked { pulled[q] = pq - t; }
            residual -= t;
        }
    }

    // ─── Settlement ───────────────────────────────────────────────────────

    /// @notice Split all unsettled expenses equally among active seats; snapshot confirmation roster.
    function initiateSettlement() external {
        if (!(_caller() == owner)) revert NotOwner();
        uint256 unsettled = _unsettledTotal();
        if (!(unsettled > 0)) revert EscrowEmpty();
        if (!(escrowBalance >= unsettled)) revert EscrowEmpty();

        uint256[] memory payouts = new uint256[](_activeSeatCount());
        uint256 activeCount = payouts.length;
        if (!(activeCount > 0)) revert NoActiveSeats();
        uint256 base = unsettled / activeCount;
        uint256 remainder = unsettled % activeCount;

        uint256 idx = 0;
        uint256 mask;
        for (uint256 i = 0; i < seats.length; i++) {
            if (seats[i].active) {
                payouts[idx] = base + (idx < remainder ? 1 : 0);
                mask |= (1 << i);
                idx++;
            }
        }

        // SC-3: prevent owner from extending expiresAt to block refundExpired while any
        // prior settlement is unresolved or after expiresAt has already elapsed.
        bool canRefreshExpiry = _allSettlementsResolved() && block.timestamp <= uint256(expiresAt);

        uint256 settlementId = settlements.length;
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        settlements.push(Settlement({
            totalAmount: unsettled,
            payouts: payouts,
            settledAt: 0,
            // forge-lint: disable-next-line(unsafe-typecast)
            initiatedAt: uint64(block.timestamp),
            expectedMask: mask,
            confirmedMask: 0,
            claimedMask: 0,
            fullyConfirmedAt: 0,
            refunded: false
        }));
        escrowBalance -= unsettled;
        settlementInitiated = true;
        if (canRefreshExpiry) {
            // forge-lint: disable-next-line(block-timestamp, unsafe-typecast)
            expiresAt = uint64(block.timestamp) + MAX_HOLD;
        }

        for (uint256 i = 0; i < expenses.length; i++) {
            if (!expenses[i].settled) expenses[i].settled = true;
        }

        // Auto-full-confirm edge: single-seat bill whose sole seat is the owner —
        // still requires explicit confirm (or MAX_HOLD refund); no silent release.
        emit SettlementInitiated(settlementId, unsettled, activeCount);
    }

    /// @notice Expected seat confirms its share. When the last one confirms, the window starts.
    function confirmSettlement(uint256 settlementId) external {
        if (settlementId >= settlements.length) revert SettlementNotFound();
        Settlement storage s = settlements[settlementId];
        if (s.settledAt != 0 || s.refunded) revert AlreadySettled();
        if (s.fullyConfirmedAt != 0) revert NotAwaitingConfirmations();

        uint256 raw = seatIdOf[_caller()];
        if (raw == 0) revert NotAnExpectedSeat();
        uint256 seatId = raw - 1;
        uint256 bit = 1 << seatId;
        if ((s.expectedMask & bit) == 0 || !seats[seatId].active) revert NotAnExpectedSeat();
        if ((s.confirmedMask & bit) != 0) revert AlreadyConfirmed();

        s.confirmedMask |= bit;
        emit SeatConfirmed(settlementId, seatId);

        if ((s.confirmedMask & s.expectedMask) == s.expectedMask) {
            // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
            // forge-lint: disable-next-line(unsafe-typecast)
            s.fullyConfirmedAt = uint64(block.timestamp);
            emit SettlementFullyConfirmed(settlementId, uint64(block.timestamp));
        }
    }

    /// @notice Open per-seat payout claims. Requires ALL expected seats confirmed + window
    ///         since last confirm. P0.1a: no longer pushes transfers — escrow stays intact and
    ///         each seat pulls its payout via claimSettlement(). The W1-era assumption that
    ///         "per-seat failure is not a concern" (one reverting/blacklisted receiver
    ///         deadlocks the whole leg) is removed.
    /// @dev  v2: callable by ANYONE — claim-open is fully determined by the confirmed roster,
    ///         so gating on owner would let owner inaction freeze confirmed funds (execute-
    ///         after-full-confirm cannot be blocked by the refund path by design). Incentive-
    ///         neutral: the caller only spends gas; value moves only seat → same seat.
    ///         (Gap-2 addendum, P0.1a revision)
    function executeSettlement(uint256 settlementId) external {
        if (settlementId >= settlements.length) revert SettlementNotFound();
        Settlement storage s = settlements[settlementId];
        if (s.settledAt != 0 || s.refunded) revert AlreadySettled();
        if (s.fullyConfirmedAt == 0) revert NotFullyConfirmed();
        // forge-lint: disable-next-line(block-timestamp)
        if (!(block.timestamp >= uint256(s.fullyConfirmedAt) + SETTLEMENT_WINDOW)) revert WindowNotElapsed();

        // P0.1a: claims-open only — no transfers here (pull leg = claimSettlement below).
        // casting to 'uint64' is safe because block.timestamp < 2^64 until year 584 billion
        // forge-lint: disable-next-line(unsafe-typecast)
        s.settledAt = uint64(block.timestamp);
        // forge-lint: disable-next-line(unsafe-typecast, reentrancy-events)
        emit SettlementExecuted(settlementId, s.totalAmount, uint64(block.timestamp));
    }

    /// @notice Pull one seat's payout from an executed settlement (P0.1a pull-claim,
    ///         peanutsplit / OZ PaymentSplitter pattern). A seat whose wallet reverts on
    ///         inbound ERC-20 (mis-set Safe / USDC-blacklisted) can no longer block anyone
    ///         else: every other seat drains independently. The affected seat rotates its
    ///         payout wallet before execute (P0.1b self-rotation) and claims with the new
    ///         wallet; an unclaimed share stays in escrow, pullable only by that seat —
    ///         never by anyone else.
    /// @dev    Callable by the seat itself (or its forwarder-identity caller). The payout
    ///         vector is dense over expectedMask; seat i's share sits at rank
    ///         popcount(expectedMask bits below i) — see _payoutAt.
    function claimSettlement(uint256 settlementId) external {
        if (settlementId >= settlements.length) revert SettlementNotFound();
        Settlement storage s = settlements[settlementId];
        if (s.settledAt == 0) revert NotYetClaimable(); // still pending confirmations, or refunded
        // #264 LATCH-2 fold (rescue audit): the refundExpired M1 pass marks EXECUTED rounds
        // refunded (settledAt != 0), which the branch above alone cannot see. A swept round
        // pays nobody ever again: without this disjunct an old-round unclaimed share could
        // replay against the NEXT ritual's escrow — a post-reopen double-spend. Placed after
        // NotYetClaimable so the refundSettlement path keeps its pinned R1 terminal answer
        // (Engine84), and before membership checks so every caller gets the same law.
        if (s.refunded) revert AlreadySettled(); // same typed terminal answer as confirm/execute legs

        uint256 raw = seatIdOf[_caller()];
        if (raw == 0) revert NotAnExpectedSeat();
        uint256 seatId = raw - 1;
        uint256 bit = 1 << seatId;
        if ((s.expectedMask & bit) == 0 || !seats[seatId].active) revert NotAnExpectedSeat();
        if ((s.claimedMask & bit) != 0) revert PayoutAlreadyClaimed();

        uint256 amount = _payoutAt(s, seatId);
        s.claimedMask |= bit; // CEI: flag before external call; a failed transfer reverts the flag too → claim stays retryable
        // Phase 2A/A8: offset the claim against the payer ledger (exact-amount conservation).
        _settlePulled(seats[seatId].wallet, amount);
        // HIGH-2 (XIXI-DESIGN-02): hardened payout - empty-returndata tokens succeed, false/explicit revert surfaces typed.
        SafeERC20Minimal.safeTransfer(address(token), seats[seatId].wallet, amount);
        // forge-lint: disable-next-line(reentrancy-events)
        emit SeatPayoutClaimed(settlementId, seatId, seats[seatId].wallet, amount);
        // BS-3.2/#185 LATCH-2: roster freeze is per-round, not per-life. Once every
        // settlement is terminal AND fully drained, the bill reopens for the next
        // ritual (README: "recurring, non-terminal"). Unclaimed shares keep the
        // freeze — no removal/addition can shift a live expectedMask's value.
        if (_allSettlementsDrained()) settlementInitiated = false;
    }

    /// @dev SC-1: refunds `amount` back to the actual payers according to `pulled[p]`
    ///      (paying `owner`'s own `pulled[owner]` contribution first if present, then each
    ///      co-payer `q` in `_payers` bounded by `MAX_PAYERS`), decrementing `pulled` in
    ///      lockstep BEFORE each external transfer (CEI) so `sum(pulled) == token.balanceOf(this)`
    ///      holds across every transition.
    function _refundToPayers(uint256 amount) internal {
        uint256 remaining = amount;
        uint256 ownerPulled = pulled[owner];
        if (ownerPulled != 0 && remaining != 0) {
            uint256 ownerTake = ownerPulled < remaining ? ownerPulled : remaining;
            unchecked {
                pulled[owner] = ownerPulled - ownerTake;
                remaining -= ownerTake;
            }
            SafeERC20Minimal.safeTransfer(address(token), owner, ownerTake);
        }
        uint256 n = _payers.length;
        for (uint256 i = 0; i < n && remaining != 0; i++) {
            address q = _payers[i];
            uint256 pq = pulled[q];
            if (pq == 0) continue;
            uint256 take = pq < remaining ? pq : remaining;
            unchecked {
                pulled[q] = pq - take;
                remaining -= take;
            }
            // forge-lint: disable-next-line(calls-loop)
            SafeERC20Minimal.safeTransfer(address(token), q, take);
        }
        if (remaining != 0) {
            SafeERC20Minimal.safeTransfer(address(token), owner, remaining);
        }
    }

    /// @notice Short-hold guarantee, other leg: if the roster never fully confirms within
    ///         MAX_HOLD of initiation, escrow returns to the actual payers via `pulled[p]`
    ///         (SC-1 hardened). Funds can never sit frozen indefinitely.
    function refundSettlement(uint256 settlementId) external {
        if (!(_caller() == owner)) revert NotOwner();
        if (settlementId >= settlements.length) revert SettlementNotFound();
        Settlement storage s = settlements[settlementId];
        if (s.settledAt != 0 || s.refunded) revert AlreadySettled();
        // forge-lint: disable-next-line(block-timestamp)
        if (!(s.fullyConfirmedAt == 0 && block.timestamp >= uint256(s.initiatedAt) + MAX_HOLD)) revert RefundNotAvailable();
        s.refunded = true;
        // SC-1 + CEI: flag set before transfers; refund s.totalAmount directly to actual payers.
        _refundToPayers(s.totalAmount);
        // forge-lint: disable-next-line(reentrancy-events)
        emit SettlementRefunded(settlementId, s.totalAmount);
        // BS-3.2/#185 LATCH-2 (refund leg): refunded counts as drained (shares never left escrow).
        if (_allSettlementsDrained()) settlementInitiated = false;
    }

    // ─── Views ────────────────────────────────────────────────────────────

    /// @notice BS-3.2/#185 LATCH-2 support: true when every settlement in history is
    ///         terminal AND fully drained — refunded, or executed with all expected
    ///         shares claimed. This is the moment the roster freeze lifts for the next
    ///         round. Complexity O(settlements × mask) is bounded by MAX_SEATS and the
    ///         one-initiate-per-expense-cycle invariant; gas-tested in goldens (H8).
    function _allSettlementsDrained() internal view returns (bool) {
        for (uint256 i = 0; i < settlements.length; i++) {
            Settlement storage s = settlements[i];
            if (!s.refunded) {
                if (s.settledAt == 0) return false;                 // still in confirm/execute phase
                if (s.claimedMask != s.expectedMask) return false; // live settlement with unclaimed shares
            }
        }
        return true;
    }

    function _unsettledTotal() internal view returns (uint256 total) {
        for (uint256 i = 0; i < expenses.length; i++) {
            if (!expenses[i].settled) total += expenses[i].amount;
        }
    }

    function _activeSeatCount() internal view returns (uint256 count) {
        for (uint256 i = 0; i < seats.length; i++) {
            if (seats[i].active) count++;
        }
    }

    /// @notice Payout vector of a settlement is dense over expectedMask (initiate-time
    ///         snapshot): seat i's share sits at rank = number of expected bits below i.
    function _payoutAt(Settlement storage s, uint256 seatId) internal view returns (uint256) {
        uint256 rank;
        for (uint256 i = 0; i < seatId; i++) {
            if ((s.expectedMask & (1 << i)) != 0) rank++;
        }
        return s.payouts[rank];
    }

    /// @notice P0.1a frontend view: amount `wallet` can pull right now (0 = nothing claimable:
    ///         settlement not executed, wallet holds no unclaimed expected seat, or already claimed).
    function claimablePayout(uint256 settlementId, address wallet) external view returns (uint256) {
        if (settlementId >= settlements.length) return 0;
        Settlement storage s = settlements[settlementId];
        if (s.settledAt == 0) return 0;
        if (s.refunded) return 0; // #264: rescue-marked rounds pay nobody, ever (claim-law mirror)
        uint256 raw = seatIdOf[wallet];
        if (raw == 0) return 0;
        uint256 seatId = raw - 1;
        uint256 bit = 1 << seatId;
        if ((s.expectedMask & bit) == 0 || !seats[seatId].active) return 0;
        if ((s.claimedMask & bit) != 0) return 0;
        return _payoutAt(s, seatId);
    }

    function totalExpenses() external view returns (uint256 total) {
        for (uint256 i = 0; i < expenses.length; i++) total += expenses[i].amount;
    }

    function activeSeatCount() external view returns (uint256) { return _activeSeatCount(); }

    /// @notice ENGINE-35 bounds guard, mirroring the claimablePayout convention above:
    ///         OOB settlementId returns false instead of Panic(0x32). The raw==0
    ///         short-circuit order is preserved (pinned by golden legs g3/g8).
    function isSeatConfirmed(uint256 settlementId, address wallet) external view returns (bool) {
        if (settlementId >= settlements.length) return false;
        uint256 raw = seatIdOf[wallet];
        if (raw == 0) return false;
        return (settlements[settlementId].confirmedMask & (1 << (raw - 1))) != 0;
    }

    /// @notice Explicit accessor: Solidity's auto-generated struct getter OMITS dynamic
    ///         arrays (payouts), so callers must use this to read the per-seat payout vector.
    ///         ENGINE-35 bounds guard: OOB settlementId returns an empty vector, not Panic(0x32).
    function settlementPayouts(uint256 settlementId) external view returns (uint256[] memory) {
        if (settlementId >= settlements.length) return new uint256[](0);
        return settlements[settlementId].payouts;
    }
}
