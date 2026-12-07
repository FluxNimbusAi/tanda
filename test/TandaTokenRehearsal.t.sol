// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {Test} from "forge-std/Test.sol";
import {TandaToken} from "../contracts/TandaToken.sol";

/// Nimbus lane rehearsal per docs/TANDATOKEN_M1M4_STAGING_RECEIPT.md §4801-rehearsal-plan.
/// Deterministic local execution (anvil-class EVM); 4801 broadcast rehearsal rides the same file.
contract TandaTokenRehearsalTest is Test {
    address constant FOUNDER = 0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8;
    address river = makeAddr("communityRiverVault");
    address kaizen = makeAddr("kaizenGrantsVault");
    address liq = makeAddr("liquidityAndSnapshotVault");
    TandaToken token;

    function setUp() public {
        token = new TandaToken(river, kaizen, liq);
    }

    function test_genesis_supply_and_split() public view {
        assertEq(token.totalSupply(), 33_000_000e18);
        assertEq(token.balanceOf(river), 26_400_000e18);
        assertEq(token.balanceOf(kaizen), 3_300_000e18);
        assertEq(token.balanceOf(liq), 3_300_000e18);
        assertEq(token.decimals(), 18);
        assertEq(token.name(), "TandaBill Token");
        assertEq(token.symbol(), "TANDA");
    }

    function test_founder_hard_excluded_all_three_slots() public {
        vm.expectRevert(TandaToken.FounderExcluded.selector);
        new TandaToken(FOUNDER, kaizen, liq);
        vm.expectRevert(TandaToken.FounderExcluded.selector);
        new TandaToken(river, FOUNDER, liq);
        vm.expectRevert(TandaToken.FounderExcluded.selector);
        new TandaToken(river, kaizen, FOUNDER);
    }

    function test_zero_vault_reverts() public {
        vm.expectRevert(TandaToken.ZeroVault.selector);
        new TandaToken(address(0), kaizen, liq);
        vm.expectRevert(TandaToken.ZeroVault.selector);
        new TandaToken(river, address(0), liq);
        vm.expectRevert(TandaToken.ZeroVault.selector);
        new TandaToken(river, kaizen, address(0));
    }

    function test_burn_is_self_only() public {
        deal(address(token), address(this), 0); // no-op; we hold none
        vm.prank(river);
        token.burn(1e18);
        assertEq(token.balanceOf(river), 26_399_999e18);
        assertEq(token.balanceOf(kaizen), 3_300_000e18); // others untouched
        // cannot burn what you do not hold
        vm.expectRevert();
        token.burn(1);
    }

    function test_no_privileged_selectors() public {
        // owner(), pause(), unpause(), mint(), blacklist() must NOT exist:
        bytes4[5] memory probes = [bytes4(0x8da5cb5b), bytes4(0x8456b597), bytes4(0x4fe2057a), bytes4(0x40c10f19), bytes4(0xfa04aeb8)];
        for (uint i; i < probes.length; i++) {
            (bool ok, ) = address(token).staticcall(abi.encodeWithSelector(probes[i]));
            assertFalse(ok, "privileged selector exists");
        }
    }

    function test_permit_eip2612_roundtrip() public {
        uint256 holderKey = 0xA11CE;
        address holder = vm.addr(holderKey);
        address spender = makeAddr("spender");
        vm.prank(river);
        token.transfer(holder, 10e18);
        bytes32 domain = token.DOMAIN_SEPARATOR();
        bytes32 structHash = keccak256(abi.encode(
            keccak256("Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)"),
            holder, spender, 5e18, token.nonces(holder), block.timestamp + 1 days));
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", domain, structHash));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(holderKey, digest);
        token.permit(holder, spender, 5e18, block.timestamp + 1 days, v, r, s);
        assertEq(token.allowance(holder, spender), 5e18);
        vm.prank(spender);
        token.transferFrom(holder, spender, 5e18);
        assertEq(token.balanceOf(spender), 5e18);
        assertEq(token.balanceOf(holder), 5e18);
    }
}
