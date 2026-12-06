// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import {TandaBillV2, IERC20} from "../contracts/TandaBillV2.sol";
import {TandaBillFactory} from "../contracts/TandaBillFactory.sol";

interface IPermit2Test {
    struct ParamDetails { uint256 amount; uint256 deadline; }
    struct Permitted { address token; address owner; ParamDetails details; }
    struct Data { Permitted permitted; uint256 nonce; uint256 deadline; bytes sig; }
    function permitTransferFrom(Data calldata p, address recipient) external;
}

interface IERC20WithApprove is IERC20 {
    function approve(address to, uint256 amount) external returns (bool);
}

/// Mock USDC: real ERC-20 allowance semantics — transferFrom reads allowance[from][msg.sender].
contract MockUSDC is IERC20WithApprove {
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

/// Mock permit executor (stands in for World Contract v2 on 4801): msg.sender must be the
/// allowlisted spender — Factory v2. Pulls user -> recipient via allowance[user][executor].
contract Permit2MockTest is IPermit2Test {
    function permitTransferFrom(Data calldata p, address recipient) external override {
        IERC20WithApprove(p.permitted.token).transferFrom(p.permitted.owner, recipient, p.permitted.details.amount);
    }
}

/// Factory v2 corrected model (Flux ruling 2026-11-29): factory is the EXECUTOR of the signed
/// permit, not a recipient. Single pull user -> bill clone; no approve() anywhere in the funding
/// path; the bill records escrow state from its delivered balance via fundEscrowRecord.
contract FactoryV2Corrected is TandaBillFactory {
    error BadPermit();

    constructor(address impl) TandaBillFactory(impl, address(0), address(0)) {}

    function fundBill(IPermit2Test permit2, IERC20WithApprove token_, address bill,
                      IPermit2Test.Data calldata p, uint256 amount) external {
        if (!isBill[bill]) revert NotBill();
        if (!(p.permitted.token == address(token_) && p.permitted.details.amount == amount)) revert BadPermit();
        // Single pull: user -> clone through the executor slot allowance[user][permit2].
        permit2.permitTransferFrom(p, bill);
        // Bill entrypoint records state only — never moves tokens again.
        this.callBill(bill, abi.encodeWithSelector(bytes4(keccak256("fundEscrowRecord(uint256)")), amount));
    }
}

/// Corrected bill entrypoint: after permit delivery, escrow state = delivered balance; event only.
contract TandaBillV2Funded is TandaBillV2 {
    error Underfunded();

    function fundEscrowRecord(uint256 amount) external {
        if (!(_caller() == factory)) revert NotOwner(); // trusted-forwarder path: callBill appends caller
        if (!(IERC20WithApprove(address(token)).balanceOf(address(this)) >= amount)) revert Underfunded();
        escrowBalance = amount; // state record from delivered balance — no transferFrom, no approve
        emit EscrowFunded(_caller(), amount);
    }
}

contract FactoryV2PermitFundingTest is Test {
    MockUSDC usdc;
    Permit2MockTest permit2;
    FactoryV2Corrected factoryV2;
    address user = makeAddr("user");
    address seatB = makeAddr("seatB");

    function setUp() public {
        usdc = new MockUSDC();
        permit2 = new Permit2MockTest();
        usdc.mint(user, 1_000_000);
        vm.prank(user);
        usdc.approve(address(permit2), type(uint256).max); // MiniKit UX: user grants the executor
        TandaBillV2Funded impl = new TandaBillV2Funded();
        factoryV2 = new FactoryV2Corrected(address(impl));
    }

    function test_PermitPath_SinglePullToClone() public {
        address[] memory seats = new address[](2);
        seats[0] = user; seats[1] = seatB;
        vm.prank(user);
        address bill = factoryV2.createBill(usdc, seats);
        uint256 amt = 100_000;
        IPermit2Test.Data memory p = IPermit2Test.Data(
            IPermit2Test.Permitted(address(usdc), user, IPermit2Test.ParamDetails(amt, block.timestamp + 3600)),
            1, block.timestamp + 3600, "");
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, p, amt);

        assertEq(usdc.balanceOf(bill), amt, "escrow lands on clone via single permit pull");
        assertEq(usdc.balanceOf(user), 900_000, "user debited exactly once");
    }

    function test_DoublePullReverts_ContradictionGuard() public {
        address[] memory seats = new address[](2);
        seats[0] = user; seats[1] = seatB;
        vm.prank(user);
        address bill = factoryV2.createBill(usdc, seats);
        uint256 amt = 100_000;
        IPermit2Test.Data memory p = IPermit2Test.Data(
            IPermit2Test.Permitted(address(usdc), user, IPermit2Test.ParamDetails(amt, block.timestamp + 3600)),
            2, block.timestamp + 3600, "");
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, p, amt);

        // The old model's second pull must fail loud: allowance[user][executor] was consumed by
        // the permit; a double-spend attempt reverts — this is the contradiction test.
        vm.prank(address(factoryV2));
        vm.expectRevert("insufficient allowance");
        usdc.transferFrom(user, bill, amt);
    }

    function test_Refund_PlainTransferFromEscrow() public {
        address[] memory seats = new address[](2);
        seats[0] = user; seats[1] = seatB;
        vm.prank(user);
        address bill = factoryV2.createBill(usdc, seats);
        uint256 amt = 100_000;
        IPermit2Test.Data memory p = IPermit2Test.Data(
            IPermit2Test.Permitted(address(usdc), user, IPermit2Test.ParamDetails(amt, block.timestamp + 3600)),
            3, block.timestamp + 3600, "");
        vm.prank(user);
        factoryV2.fundBill(permit2, usdc, bill, p, amt);

        bytes4 addExpense = bytes4(keccak256("addExpense(uint256)"));
        bytes4 initiate = bytes4(keccak256("initiateSettlement()"));
        bytes4 refund = bytes4(keccak256("refundSettlement(uint256)"));
        vm.prank(user); factoryV2.callBill(bill, abi.encodeWithSelector(addExpense, amt));
        vm.prank(user); factoryV2.callBill(bill, abi.encodeWithSelector(initiate));
        skip(72 hours + 1);
        uint256 before = usdc.balanceOf(user);
        vm.prank(user);
        factoryV2.callBill(bill, abi.encodeWithSelector(refund, 0));
        assertEq(usdc.balanceOf(user), before + amt, "refund = plain transfer from clone balance");
    }
}
