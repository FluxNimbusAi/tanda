// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// ENGINE-99 (t_d3d32824): mutation-axis hardening of the FactoryV2 permit-funding model
// landed by PR #236 @290f79d26 (test/FactoryV2PermitFunding.t.sol). That suite covers the
// single-pull happy path, the double-pull contradiction, and the refund leg. This file kills
// the GUARD mutants: every compound require in fundBill/fundEscrowRecord gets each operand
// driven FALSE independently (per gaps-law, an && corner needs both false-probes + the true
// leg, which the #236 suite already provides). Models are copied (suffix G) so the #236 suite
// stays untouched — single-source drift risk is documented in the ENGINE-99 proof.
//
// Layout/lineage pins (measured @ origin/main e20f06f7d):
//   TandaBillFactory: isBill registry per-factory (L16), callBill appends uint160 msg.sender (L67-70),
//   NotBill() bubbles unchanged; TandaBillV2: _caller() = tail-decode iff msg.sender == factory (L183-190),
//   factory = initialize() msg.sender (L160-164), escrowBalance slot word (L81), NotOwner() (L128).
//
// F-1 CHARACTERIZATION (NOT adjudicated): G06 shows fundBill has no idempotency key — a second
// permit pull (mock ignores nonce/sig) succeeds and strands over-delivery on the clone while
// fundEscrowRecord stays amount-idempotent. Decision pending Flux (see ENGINE-99 proof).

import "forge-std/Test.sol";
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";

interface IPermit2G {
    struct ParamDetails { uint256 amount; uint256 deadline; }
    struct Permitted { address token; address owner; ParamDetails details; }
    struct Data { Permitted permitted; uint256 nonce; uint256 deadline; bytes sig; }
    function permitTransferFrom(Data calldata p, address recipient) external;
}

interface IERC20ApproveG is IERC20 {
    function approve(address to, uint256 amount) external returns (bool);
}

/// Mock USDC with real allowance semantics (copy of #236 MockUSDC, suffixed to avoid CDC clash).
contract MockUSDCG is IERC20ApproveG {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function mint(address to, uint256 amt) external { balanceOf[to] += amt; }
    function approve(address to, uint256 amt) external override returns (bool) {
        allowance[msg.sender][to] = amt; return true;
    }
    function transfer(address to, uint256 amt) external override returns (bool) {
        balanceOf[msg.sender] -= amt; balanceOf[to] += amt; return true;
    }
    function transferFrom(address from, address to, uint256 amt) external override returns (bool) {
        require(allowance[from][msg.sender] >= amt, "insufficient allowance");
        allowance[from][msg.sender] -= amt;
        balanceOf[from] -= amt; balanceOf[to] += amt;
        return true;
    }
}

contract Permit2MockG is IPermit2G {
    function permitTransferFrom(Data calldata p, address recipient) external override {
        IERC20ApproveG(p.permitted.token).transferFrom(p.permitted.owner, recipient, p.permitted.details.amount);
    }
}

/// Adversary executor: claims amount in the permit payload but delivers only half.
/// The record entrypoint's balance floor must catch this (Underfunded).
contract ShortPayPermit2G is IPermit2G {
    function permitTransferFrom(Data calldata p, address recipient) external override {
        IERC20ApproveG(p.permitted.token).transferFrom(
            p.permitted.owner, recipient, p.permitted.details.amount / 2);
    }
}

/// Model under test — identical shape to #236 FactoryV2Corrected.
contract FactoryV2G is TandaBillFactory {
    error BadPermit();

    constructor(address impl) TandaBillFactory(impl, address(0), address(0)) {}

    function fundBill(IPermit2G permit2, IERC20ApproveG token_, address bill,
                      IPermit2G.Data calldata p, uint256 amount) external {
        if (!isBill[bill]) revert NotBill();
        if (!(p.permitted.token == address(token_) && p.permitted.details.amount == amount)) revert BadPermit();
        permit2.permitTransferFrom(p, bill);
        this.callBill(bill, abi.encodeWithSelector(bytes4(keccak256("fundEscrowRecord(uint256)")), amount));
    }
}

/// Bill entrypoint under test — identical shape to #236 TandaBillV2Funded.
contract TandaBillV2FundedG is TandaBillV2 {
    error Underfunded();

    function fundEscrowRecord(uint256 amount) external {
        if (!(_caller() == factory)) revert NotOwner();
        if (!(IERC20ApproveG(address(token)).balanceOf(address(this)) >= amount)) revert Underfunded();
        escrowBalance = amount;
        emit EscrowFunded(_caller(), amount);
    }
}

contract FactoryV2PermitFundingGuardsTest is Test {
    MockUSDCG usdc;
    MockUSDCG usdc2;
    Permit2MockG permit2;
    ShortPayPermit2G shortPay;
    FactoryV2G factoryV2;
    address user = makeAddr("user");
    address seatB = makeAddr("seatB");

    function setUp() public {
        usdc = new MockUSDCG();
        usdc2 = new MockUSDCG();
        permit2 = new Permit2MockG();
        shortPay = new ShortPayPermit2G();
        usdc.mint(user, 1_000_000);
        usdc2.mint(user, 1_000_000);
        vm.prank(user);
        usdc.approve(address(permit2), type(uint256).max);
        vm.prank(user);
        usdc.approve(address(shortPay), type(uint256).max);
        TandaBillV2FundedG impl = new TandaBillV2FundedG();
        factoryV2 = new FactoryV2G(address(impl));
    }

    function _mkBill() internal returns (address bill) {
        address[] memory seats = new address[](2);
        seats[0] = user; seats[1] = seatB;
        vm.prank(user);
        bill = factoryV2.createBill(usdc, seats);
    }

    function _data(address token_, address owner_, uint256 amt) internal view returns (IPermit2G.Data memory p) {
        p = IPermit2G.Data(
            IPermit2G.Permitted(token_, owner_, IPermit2G.ParamDetails(amt, block.timestamp + 3600)),
            1, block.timestamp + 3600, "");
    }

    // G01: registry guard — fundBill must reject non-bills AND bills of a foreign factory.
    function test_G01_NotBill_RandomAddress_And_ForeignFactoryBill() public {
        IPermit2G.Data memory p = _data(address(usdc), user, 100);
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(TandaBillFactory.NotBill.selector));
        factoryV2.fundBill(permit2, usdc, address(0xB0b), p, 100);

        // foreign bill: same impl, different factory registry
        FactoryV2G other = new FactoryV2G(address(factoryV2.implementation()));
        vm.prank(user);
        address foreign = other.createBill(usdc, _seatsB());
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(TandaBillFactory.NotBill.selector));
        factoryV2.fundBill(permit2, usdc, foreign, p, 100);
    }

    function _seatsB() internal view returns (address[] memory seats) {
        seats = new address[](2);
        seats[0] = user; seats[1] = seatB;
    }

    // G02: BadPermit operand A — payload token != declared token mutates to a cross-token pull.
    function test_G02_BadPermit_TokenMismatch() public {
        address bill = _mkBill();
        IPermit2G.Data memory p = _data(address(usdc2), user, 100_000); // wrong token in payload
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(FactoryV2G.BadPermit.selector));
        factoryV2.fundBill(permit2, usdc, bill, p, 100_000);
        assertEq(usdc.balanceOf(user), 1_000_000, "revert atomicity: no debit");
        assertEq(usdc.balanceOf(bill), 0, "clone unfunded");
    }

    // G03: BadPermit operand B — claimed amount != call amount (both directions), the price-confusion mutant.
    function test_G03_BadPermit_AmountMismatch_BothDirections() public {
        address bill = _mkBill();
        IPermit2G.Data memory pHigh = _data(address(usdc), user, 100_001);
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(FactoryV2G.BadPermit.selector));
        factoryV2.fundBill(permit2, usdc, bill, pHigh, 100_000);

        IPermit2G.Data memory pLow = _data(address(usdc), user, 99_999);
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(FactoryV2G.BadPermit.selector));
        factoryV2.fundBill(permit2, usdc, bill, pLow, 100_000);
        assertEq(usdc.balanceOf(user), 1_000_000, "no partial debit across two rejects");
    }

    // G04: record entrypoint is factory-only — direct forwarder call appends the EOA caller.
    function test_G04_FundEscrowRecord_FactoryOnly() public {
        address bill = _mkBill();
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2.NotOwner.selector));
        factoryV2.callBill(bill, abi.encodeWithSelector(bytes4(keccak256("fundEscrowRecord(uint256)")), 50_000));
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 0, "EOA record leg never lands");
    }

    // G05: short-pay executor — delivers half of claimed; balance floor must reject the whole tx.
    function test_G05_ShortPay_Underfunded_And_Atomicity() public {
        address bill = _mkBill();
        IPermit2G.Data memory p = _data(address(usdc), user, 100_000);
        vm.prank(user);
        vm.expectRevert(abi.encodeWithSelector(TandaBillV2FundedG.Underfunded.selector));
        factoryV2.fundBill(shortPay, usdc, bill, p, 100_000);
        // fundBill reverts -> whole tx rolls back: half-pull must not stick either
        assertEq(usdc.balanceOf(bill), 0, "short-pay delivery rolled back");
        assertEq(usdc.balanceOf(user), 1_000_000, "user made whole by revert");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 0, "no escrow record");
    }

    // G06: CHARACTERIZATION F-1 — no idempotency key on fundBill. Second permit pull (executor
    // mock ignores nonce/sig) succeeds; escrowBalance stays amount-idempotent while the clone
    // holds the over-delivery. Not a revert-expectation, not adjudicated — behavior pinned as-is.
    function test_G06_DoubleFund_OverDeliveryStranded_CHARAC() public {
        address bill = _mkBill();
        uint256 amt = 100_000;
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, _data(address(usdc), user, amt), amt);
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, _data(address(usdc), user, amt), amt);

        assertEq(usdc.balanceOf(user), 800_000, "user debited twice (mock ignores permit nonce)");
        assertEq(usdc.balanceOf(bill), 2 * amt, "clone holds over-delivery");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), amt, "record idempotent at amount");
    }

    // G07: zero-amount boundary — guard math must not special-case 0 into a false record.
    function test_G07_ZeroAmount_NoOp() public {
        address bill = _mkBill();
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, _data(address(usdc), user, 0), 0);
        assertEq(usdc.balanceOf(bill), 0, "zero pull is zero movement");
        assertEq(usdc.balanceOf(user), 1_000_000, "user untouched");
        assertEq(TandaBillV2(payable(bill)).escrowBalance(), 0, "zero record stays zero");
    }
}
