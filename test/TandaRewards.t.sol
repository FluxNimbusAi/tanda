// SPDX-License-Identifier: MIT







pragma solidity ^0.8.24;















import {Test} from "forge-std/Test.sol";







import {TandaRewards} from "../contracts/TandaRewards.sol";























contract MockUSDC {







    mapping(address => uint256) public balanceOf;







    function mint(address to, uint256 amt) external { balanceOf[to] += amt; }







    function transfer(address to, uint256 amt) external returns (bool) {







        require(balanceOf[msg.sender] >= amt, "bal");







        balanceOf[msg.sender] -= amt; balanceOf[to] += amt; return true;







    }







}















contract MockWorldID {







    bool public valid = true;







    function setValid(bool v) external { valid = v; }







    function verify(bytes32, bytes32, bytes32, address, bytes calldata) external view returns (bool) { return valid; }







}















contract TandaRewardsTest is Test {







    TandaRewards r;







    MockUSDC usdc;







    MockWorldID wid;







    address pool = address(0xBEEF);







    address alice = address(0xA11CE);







    address bob = address(0xB0B);















    uint256 constant D7 = 7 * 1e6;   // 7.00 USDC







    uint256 constant D30 = 30 * 1e6;







    uint256 constant D90 = 90 * 1e6;







    uint256 constant MAX_USER = 120 * 1e6;







    uint256 constant MAX_POOL = 1000 * 1e6;







    uint256 constant GROUP_SHARE = 5 * 1e6;















    function setUp() public {







        usdc = new MockUSDC();







        wid = new MockWorldID();







        uint256[] memory dayArr = new uint256[](3);







        dayArr[0] = 7; dayArr[1] = 30; dayArr[2] = 90;







        uint256[] memory amts = new uint256[](3);







        amts[0] = D7; amts[1] = D30; amts[2] = D90;







        r = new TandaRewards(address(usdc), address(wid), MAX_USER, MAX_POOL, dayArr, amts, 2, GROUP_SHARE, bytes32("tanda-test-group"));







        usdc.mint(address(r), MAX_POOL);







        bytes32 nA = keccak256("nullifier-alice");







        bytes32 nB = keccak256("nullifier-bob");







        vm.prank(alice); r.register(bytes32(0), nA, "");







        vm.prank(bob);   r.register(bytes32(0), nB, "");







    }















    // ---- §B.1 nullifier gate ----







    function test_DoubleRegistrationReverts() public {







        bytes32 nA = keccak256("nullifier-alice");







        vm.prank(bob);







        vm.expectRevert(TandaRewards.AlreadyRegistered.selector);







        r.register(bytes32(0), nA, "");







    }







    function test_BadProofReverts() public {







        wid.setValid(false);







        vm.prank(alice);







        vm.expectRevert("world id proof");







        r.register(bytes32(0), keccak256("n-new"), "");







    }















    // ---- §B.2 UTC-day streak: consecutive +1, same-day no-op, gap resets ----







    function _checkin(address u) internal { vm.prank(u); r.checkIn(u); }







    function test_StreakConsecutiveAndGapReset() public {







        skip(1 days); _checkin(alice); assertEq(r.streakDays(alice), 1);







        skip(1 days); _checkin(alice); assertEq(r.streakDays(alice), 2);







        _checkin(alice);               assertEq(r.streakDays(alice), 2); // same day no-op







        skip(3 days); _checkin(alice); assertEq(r.streakDays(alice), 1); // gap -> reset







    }







    // ---- I0 (Flux audit): first-call law, not coincidence ----
    function test_I0_FirstCallAnyDaySetsStreakOne() public {
        vm.warp(1_700_000_000); // arbitrary mid-epoch bucket
        _checkin(bob);
        assertEq(r.streakDays(bob), 1);
        assertEq(r.lastCheckInDay(bob), block.timestamp / 86400);
    }
    function test_I0_FirstCallAfterLongGapFromRegistration() public {
        vm.warp(block.timestamp + 37 days); // registered long ago, never checked in
        _checkin(alice);
        assertEq(r.streakDays(alice), 1);   // starts fresh; does NOT inherit gap math
        vm.warp(block.timestamp + 1 days);
        _checkin(alice);
        assertEq(r.streakDays(alice), 2);   // consecutive from FIRST CALL, not registration
    }
    function test_I0_EpochAdjacentBoundaryIsLawNotLuck() public {
        vm.warp(1 * 86400);                 // literal day-1 bucket (old code: coincidence path)
        _checkin(alice);
        assertEq(r.streakDays(alice), 1);
        vm.warp(2 * 86400);
        _checkin(alice);
        assertEq(r.streakDays(alice), 2);
        vm.warp(5 * 86400);                 // gap -> reset law applies post-first-call
        _checkin(alice);
        assertEq(r.streakDays(alice), 1);
    }

    function test_I0_FirstCallOnEpochDayZeroBucket() public {
        // TEETH golden: old code conflated the day-0 bucket with the never-checked-in
        // sentinel (day==lastCheckInDay==0 -> silent return): first call LOST. FAIL@old,
        // PASS@new. New ordering checks the first-call law BEFORE the same-day branch.
        assertEq(block.timestamp / 86400, 0);            // epoch day 0 (forge ts=1)
        _checkin(alice);
        assertEq(r.streakDays(alice), 1);                // first call lands, not swallowed
        assertEq(r.lastCheckInDay(alice), 0);            // day-0 bucket stored
        _checkin(alice);
        assertEq(r.streakDays(alice), 1);                // same-day-0 re-call: no-op
        skip(1 days);                                    // next UTC day
        _checkin(alice);
        assertEq(r.streakDays(alice), 2);                // consecutive counts FROM day-0 first call
    }

    function test_CheckInAuth() public {







        vm.prank(bob);







        vm.expectRevert("checkin auth");







        r.checkIn(alice); // bob is neither alice nor appSigner







    }















    // ---- §B.3 tier boundaries at EXACT day numbers ----







    function test_TierBoundaryExact() public {







        // push alice to streak 7







        uint256 day0 = block.timestamp;







        for (uint256 i = 1; i <= 7; i++) { vm.warp(day0 + i * 1 days); _checkin(alice); }







        assertEq(r.streakDays(alice), 7);







        vm.prank(alice); r.claimTier(0);                    // D7 pays at exactly 7







        assertEq(usdc.balanceOf(alice), D7);







        vm.prank(alice);







        vm.expectRevert(TandaRewards.StreakTooShort.selector);







        r.claimTier(1);                                      // D30 not yet







        vm.prank(alice);







        vm.expectRevert(TandaRewards.AlreadyClaimed.selector);







        r.claimTier(0);







    }















    // ---- caps: revert-on-exceed, never clamp ----







    function test_PerUserCapExceedReverts() public {







        // rebuild with tiny cap: maxPerUser = D7+D30-1







        uint256[] memory dayArr = new uint256[](2); dayArr[0]=7; dayArr[1]=30;







        uint256[] memory amts = new uint256[](2); amts[0]=D7; amts[1]=D30;







        TandaRewards r2 = new TandaRewards(address(usdc), address(wid), D7 + D30 - 1, MAX_POOL, dayArr, amts, 1, GROUP_SHARE, bytes32("tanda-test-group"));







        usdc.mint(address(r2), MAX_POOL);







        vm.prank(alice); r2.register(bytes32(0), keccak256("na2"), "");







        uint256 day0 = block.timestamp;







        for (uint256 i = 1; i <= 30; i++) { vm.warp(day0 + i * 1 days); vm.prank(alice); r2.checkIn(alice); }







        vm.prank(alice); r2.claimTier(0);







        vm.prank(alice);







        vm.expectRevert(TandaRewards.PerUserCapExceeded.selector);







        r2.claimTier(1);







    }







    // ── audit-fold goldens (qwen4-max 12-03; make #256 carry real teeth) ──
    function test_SweepSurplusOnlyAboveCapOnlyPreLaunch() public {
        usdc.mint(address(r), MAX_POOL / 2);                       // overfund past the cap
        vm.prank(address(0xdead));
        vm.expectRevert(TandaRewards.NotOwner.selector);
        r.sweepSurplus(address(0xdead));                           // non-owner blocked
        uint256 swept = r.sweepSurplus(address(this));  // test contract IS owner (setUp deploys without prank)
        assertEq(swept, MAX_POOL / 2, "sweep = excess above maxPool only");
        assertEq(usdc.balanceOf(address(r)), MAX_POOL, "cap funds untouched");
        r.finalizeLaunch();
        vm.expectRevert(TandaRewards.Launched.selector);
        r.sweepSurplus(address(this));                             // post-launch locked
    }

    function test_FailedProofDoesNotBurnNullifier() public {
        bytes32 n = keccak256("burn-me-not");
        wid.setValid(false);
        vm.prank(alice);
        vm.expectRevert();
        r.register(bytes32(0), n, "");                             // invalid proof rejected
        wid.setValid(true);
        vm.prank(alice);
        r.register(bytes32(0), n, "");                             // nullifier STILL reusable
        assertTrue(r.registeredUser(alice));
    }

    function test_PoolCapExceedReverts() public {







        // drain pool to exactly D7 remaining







        (bool ok,) = address(usdc).call(abi.encodeWithSignature("mint(address,uint256)", address(this), 0)); ok;







        uint256 bal = usdc.balanceOf(address(r));







        // move all but D7 out via admin? no admin withdraw exists (law) -> build fresh contract funded with D7 only







        uint256[] memory dayArr = new uint256[](1); dayArr[0]=7;







        uint256[] memory amts = new uint256[](1); amts[0]=D7;







        TandaRewards r3 = new TandaRewards(address(usdc), address(wid), MAX_USER, D7, dayArr, amts, 1, 0, bytes32("tanda-test-group"));







        usdc.mint(address(r3), D7);







        vm.prank(alice); r3.register(bytes32(0), keccak256("na3"), "");







        vm.prank(bob);   r3.register(bytes32(0), keccak256("nb3"), "");







        uint256 day0 = block.timestamp;







        for (uint256 i = 1; i <= 7; i++) { vm.warp(day0 + i * 1 days); vm.prank(alice); r3.checkIn(alice); vm.prank(bob); r3.checkIn(bob); }







        vm.prank(alice); r3.claimTier(0);           // pool now 0







        vm.prank(bob);







        vm.expectRevert(TandaRewards.PoolCapExceeded.selector);







        r3.claimTier(0);







        assertEq(usdc.balanceOf(bob), 0);           // never clamped to partial







    }















    // ---- §B.4 group milestone: fixed pro-rated share, threshold-gated, idempotent per member ----







    function test_GroupShare() public {







        vm.prank(alice); r.claimGroupShare();







        assertEq(usdc.balanceOf(alice), GROUP_SHARE);







        vm.prank(alice);







        vm.expectRevert(TandaRewards.AlreadyClaimed.selector);







        r.claimGroupShare();







        vm.prank(bob); r.claimGroupShare();







        assertEq(usdc.balanceOf(bob), GROUP_SHARE);







    }















    // ---- §B.5 funding lock ----







    function test_LaunchLock() public {







        r.finalizeLaunch(); // ctor owner is test contract







        vm.expectRevert(TandaRewards.Launched.selector);







        r.setAppSigner(address(0x1));







    }















    // zero-RNG law is enforced by scripts/c6_testnet_string_gate.py companion grep at CI time







    // (source scan in Solidity is over-engineering; invariant here: payouts are pure functions







    //  of streak state — proven by the deterministic boundary tests above).







}







