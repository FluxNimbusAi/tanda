// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {FastTandaBillV2} from "../contracts/FastTandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";
import {Test} from "forge-std/Test.sol";

/// @dev Identical mock semantics to Permit2Funding.t.sol TestToken (6-decimal USDC shape).
///      require strings pinned so full-tx atomicity probes are deterministic.
contract TestToken103 {
    uint8 public decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount, "insufficient");
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        require(balanceOf[from] >= amount, "insufficient");
        require(allowance[from][msg.sender] >= amount, "allowance");
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        allowance[from][msg.sender] -= amount;
        return true;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }
}

interface IPermit2Test103 {
    struct PackedAllowance {
        uint160 amount;
        uint48 expiration;
        uint48 nonce;
    }

    function approve(address token, address spender, uint160 amount, uint48 expiration) external;

    function allowance(address owner, address token, address spender)
        external
        view
        returns (PackedAllowance memory);
}

/// @notice Permit2 AllowanceExpired carries the stored expiration (src/libraries/Allowance.sol).
interface IPermit2Errors103 {
    error AllowanceExpired(uint256 expiration);
    error InsufficientAllowance(uint256 amount);
}

/// @title Permit2AllowancePath — ENGINE-103 golden matrix (card t_88d9d4d0)
/// @notice Exercises the PRODUCTION funding shape used by hooks.ts #108 and SEPOLIA-E2E-LEG23
///         legs 3-4: PERMIT2.approve(token, bill, amount, FUTURE expiration) followed by
///         bill.fundEscrowFromPermit2(amount). The pre-existing Permit2Funding.t.sol suite
///         (13 goldens) pins the expiration=0 same-block fuse ONLY; every finite-expiry
///         axis (boundary equality, cross-block expiry payload, sentinel retention under a
///         finite expiry, nonce immutability, payer-balance atomicity, Fast-twin parity)
///         was unmeasured. Runs against the pinned production Permit2 runtime
///         (test/lib/permit2-4801.hex, sha256 verified in setUp — same fixture as W2.5-1).
contract Permit2AllowancePathTest is Test {
    IPermit2Test103 internal constant permit2 = IPermit2Test103(0x000000000022D473030F116dDEE9F6B43aC78BA3);

    /// @dev Same pinned runtime hash as Permit2Funding.t.sol (dual-RPC verified 2026-11-19).
    bytes32 internal constant PERMIT2_RUNTIME_SHA =
        0x9284b0799f02db6587342dd312dbff8108ffbf8b874100d2d6d377a0220c4fcc;

    // Mirrors TandaBillV2.EscrowFunded.
    event EscrowFunded(address indexed funder, uint256 amount);

    TestToken103 internal token;
    TandaBillFactory internal factory;
    TandaBillV2 internal bill;

    address internal owner = address(0xA11CE);
    address internal seat1 = address(0xB0B);
    address internal outsider = address(0xDEAD);

    function setUp() public {
        bytes memory p2Code = vm.parseBytes(vm.readFile("test/lib/permit2-4801.hex"));
        assertEq(sha256(p2Code), PERMIT2_RUNTIME_SHA, "permit2 fixture drift vs live 4801");
        vm.etch(address(permit2), p2Code);
        assertEq(address(permit2).code.length, 9152, "etch size");

        token = new TestToken103();
        factory = new TandaBillFactory(address(new TandaBillV2()), address(0), address(0));
        address[] memory seats = new address[](2);
        seats[0] = owner;
        seats[1] = seat1;
        vm.prank(owner);
        bill = TandaBillV2(payable(factory.createBill(IERC20(address(token)), seats)));

        vm.warp(1_730_000_000);
    }

    /// @dev Bundle steps 1+2 with a FINITE future expiration — production hooks.ts shape.
    function _bundleApproveExp(address who, address spender, uint256 amount, uint48 expiration) internal {
        vm.startPrank(who);
        token.approve(address(permit2), amount);
        permit2.approve(address(token), spender, uint160(amount), expiration);
        vm.stopPrank();
    }

    // ─── A1: finite-allowance happy path — decrement keeps expiration, escrow credits ──

    function test_A1_FutureExpiry_HappyPath_FiniteAllowanceDecrement() public {
        uint48 exp = uint48(block.timestamp + 3600);
        token.mint(owner, 1000);
        _bundleApproveExp(owner, address(bill), 500, exp);

        vm.expectEmit(true, false, false, true);
        emit EscrowFunded(owner, 400);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(400);

        assertEq(bill.escrowBalance(), 400, "escrow credited");
        assertEq(token.balanceOf(address(bill)), 400, "bill holds funds");
        IPermit2Test103.PackedAllowance memory a = permit2.allowance(owner, address(token), address(bill));
        assertEq(a.amount, 100, "finite allowance decremented by pull");
        assertEq(a.expiration, exp, "expiration retained across partial pull");
        assertEq(a.nonce, 0, "allowance-transfer never rotates nonce");
    }

    // ─── A2: boundary equality — expiration == block.timestamp is VALID (expired iff >) ──

    function test_A2_ExpiryBoundary_EqualTimestampIsLive() public {
        uint48 exp = uint48(block.timestamp); // exactly now, not past
        token.mint(owner, 500);
        _bundleApproveExp(owner, address(bill), 500, exp);

        vm.prank(owner);
        bill.fundEscrowFromPermit2(500);

        assertEq(bill.escrowBalance(), 500, "boundary inclusive: ts==expiration must pass");
    }

    // ─── A3: cross-block expiry — AllowanceExpired carries the stored expiration ────────

    function test_A3_FutureExpiry_CrossBlockExpiry_RevertPayload() public {
        uint48 exp = uint48(block.timestamp + 1);
        token.mint(owner, 1000);
        _bundleApproveExp(owner, address(bill), 500, exp);

        vm.prank(owner);
        bill.fundEscrowFromPermit2(200); // live block: partial pull
        assertEq(bill.escrowBalance(), 200, "pull landed before expiry");

        vm.warp(block.timestamp + 2); // beyond stored expiration
        vm.expectRevert(abi.encodeWithSelector(IPermit2Errors103.AllowanceExpired.selector, uint256(exp)));
        vm.prank(owner);
        bill.fundEscrowFromPermit2(300);

        assertEq(bill.escrowBalance(), 200, "expired pull moved nothing (revert payload exact)");
        assertEq(token.balanceOf(owner), 800, "payer balance intact post-expiry");
        IPermit2Test103.PackedAllowance memory a = permit2.allowance(owner, address(token), address(bill));
        assertEq(a.amount, 300, "allowance residue frozen at expiry (no burn)");
        assertEq(a.expiration, exp, "expiration row persists after rejection");
    }

    // ─── A4: uint160.max sentinel under FINITE expiry — no decrement, multi-pull ok ─────

    function test_A4_UnlimitedSentinel_FiniteExpiry_NotConsumed() public {
        uint48 exp = uint48(block.timestamp + 60);
        token.mint(owner, 10_000);
        _bundleApproveExp(owner, address(bill), type(uint160).max, exp);

        vm.prank(owner);
        bill.fundEscrowFromPermit2(4_000);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(6_000);

        assertEq(bill.escrowBalance(), 10_000, "both pulls landed");
        IPermit2Test103.PackedAllowance memory a = permit2.allowance(owner, address(token), address(bill));
        assertEq(uint256(a.amount), uint256(type(uint160).max), "sentinel not decremented under finite expiry");
        assertEq(a.expiration, exp, "finite expiry retained on unlimited row");

        vm.warp(block.timestamp + 61); // sentinel expiry still enforced
        vm.expectPartialRevert(IPermit2Errors103.AllowanceExpired.selector);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(1);
    }

    // ─── A5: nonce immutability across repeated allowance-transfers (characterization) ──

    function test_A5_NonceImmutable_AllowanceTransferPath() public {
        uint48 exp = uint48(block.timestamp + 3600);
        token.mint(owner, 300);
        _bundleApproveExp(owner, address(bill), 300, exp);

        uint48 n0 = permit2.allowance(owner, address(token), address(bill)).nonce;
        vm.prank(owner);
        bill.fundEscrowFromPermit2(100);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(100);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(100);
        uint48 n1 = permit2.allowance(owner, address(token), address(bill)).nonce;

        assertEq(n0, 0, "fresh row nonce 0");
        assertEq(n1, n0, "nonce rotates on permit-signature ONLY, never on allowance transferFrom");
        assertEq(bill.escrowBalance(), 300, "exhaustion path clean");

        vm.expectPartialRevert(IPermit2Errors103.InsufficientAllowance.selector);
        vm.prank(owner);
        bill.fundEscrowFromPermit2(1);
    }

    // ─── A6: payer token-balance failure AFTER valid permit2 row — full-tx atomicity ───

    function test_A6_InsufficientPayerBalance_FullTxAtomicity() public {
        uint48 exp = uint48(block.timestamp + 3600);
        token.mint(owner, 10); // 10 wei balance, 1000 allowance
        _bundleApproveExp(owner, address(bill), 1000, exp);

        // Production Permit2 wraps ANY token-layer transferFrom failure in its own string
        // revert; the mock's "insufficient" bubble never reaches the caller. Pinned here (E103-A6).
        vm.expectRevert(bytes("TRANSFER_FROM_FAILED"));
        vm.prank(owner);
        bill.fundEscrowFromPermit2(1000);

        assertEq(bill.escrowBalance(), 0, "escrow not credited on failed pull");
        assertEq(token.balanceOf(owner), 10, "payer balance untouched");
        assertEq(
            permit2.allowance(owner, address(token), address(bill)).amount,
            1000,
            "permit2 row untouched (failure reverts whole tx incl. token layer)"
        );
    }

    // ─── A7: Fast twin parity on the future-expiry path ────────────────────────────────

    function test_A7_FastTwinParity_FutureExpiry() public {
        TandaBillFactory fastFactory = new TandaBillFactory(address(new FastTandaBillV2()), address(0), address(0));
        address[] memory seats = new address[](2);
        seats[0] = owner;
        seats[1] = seat1;
        vm.prank(owner);
        FastTandaBillV2 fbill = FastTandaBillV2(payable(fastFactory.createBill(IERC20(address(token)), seats)));

        uint48 exp = uint48(block.timestamp + 3600);
        token.mint(owner, 300);
        _bundleApproveExp(owner, address(fbill), 300, exp);

        vm.prank(owner);
        fbill.fundEscrowFromPermit2(123);
        assertEq(fbill.escrowBalance(), 123, "twin finite-expiry funding");

        vm.warp(block.timestamp + 3601); // past stored expiration
        vm.expectPartialRevert(IPermit2Errors103.AllowanceExpired.selector);
        vm.prank(owner);
        fbill.fundEscrowFromPermit2(177);

        assertEq(fbill.escrowBalance(), 123, "twin expiry rejection: state frozen at last accepted pull");
        assertEq(
            fbill.fundEscrowFromPermit2.selector,
            bill.fundEscrowFromPermit2.selector,
            "twin selector pin"
        );
    }
}
