// SPDX-License-Identifier: MIT

pragma solidity ^0.8.24;



import {SafeERC20Minimal} from "./SafeERC20Minimal.sol";

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}



interface IWorldIDVerifier {

    /// @dev official World ID verify signature (id_manager contract): returns success boolean

    function verify(

        bytes32 root,

        bytes32 groupId,

        bytes32 nullifierHash,

        address recipientAddress,

        bytes calldata proof

    ) external returns (bool isValid);

}



/// @custom:deprecated LEGACY_WAVE3_DO_NOT_DEPLOY — Superseded by zero-admin TandaRiverVault (Phase-0/Phase-2 River v2.1; zero streaks). Retained solely for historical Wave-3 test archival.
/// @title TandaRewards — deterministic, World ID-gated $TANDA rewards (WAVE3_LAUNCH_PLAN.md §B)

/// @notice Zero RNG: no block.prevrandao/difficulty/gas anywhere. Every payout is a pure

///         function of (streak state, constant tier table, caps). Reverts above caps —

///         never clamps. Post finalizeLaunch(): no admin authority remains (funding law §B.5).

contract TandaRewards {




    bytes32 public immutable groupId; // audit fold #2: ctor-PINNED group id (slug-only keccak matched no real group; Gate-4 pins value vs deployed verifier ABI)



    IERC20 public immutable token;

    IWorldIDVerifier public immutable worldId;

    uint256 public immutable maxPerUser;  // lifetime tranche cap, token units (6dp)

    uint256 public immutable maxPool;     // global pool cap, token units



    struct Tier { uint256 needed; uint256 amount; }

    Tier[] public tiers;                  // constant table: D7/D30/D90 — set once in ctor, immutable after launch

    uint256 public groupThreshold;        // cohort join count for the group milestone

    uint256 public groupShare;            // fixed pro-rated share per registered member (law §B.4: constant, no lottery)



    mapping(bytes32 => bool) public registeredNullifiers;

    mapping(address => bool) public registeredUser;

    mapping(address => uint256) public streakDays;   // current consecutive UTC-day streak

    mapping(address => uint256) public lastCheckInDay; // block.timestamp/86400 bucket

    mapping(address => uint256) public claimedMask;  // bit i = tier i claimed

    mapping(address => uint256) public perUserPaid;

    uint256 public registeredCount;

    uint256 public poolPaid;

    bool public groupPaid;

    bool public launchFinalized;

    address public owner;

    address public appSigner;             // app-signed check-in relayer (streak engine input, law §B.2)



    event Registered(address indexed user, bytes32 indexed nullifierHash);

    event CheckIn(address indexed user, uint256 streak, uint256 dayBucket);

    event Claimed(address indexed user, uint256 tierIndex, uint256 amount);

    event GroupMilestonePaid(uint256 memberCount, uint256 totalPaid);

    event LaunchFinalized();

    event SurplusSwept(address indexed to, uint256 amount);



    error NotOwner();

    error Launched();

    error AlreadyRegistered();

    error NotRegistered();

    error StreakTooShort();

    error AlreadyClaimed();

    error PerUserCapExceeded();

    error PoolCapExceeded();

    error GroupNotMet();

    error GroupAlreadyPaid();



    constructor(

        address token_,

        address worldId_,

        uint256 maxPerUser_,

        uint256 maxPool_,

        uint256[] memory tierDays,

        uint256[] memory tierAmounts,

        uint256 groupThreshold_,

        uint256 groupShare_,

        bytes32 groupId_

    ) {

        groupId = groupId_;

        require(tierDays.length == tierAmounts.length && tierDays.length > 0, "tier table");

        require(tierDays.length < 255, "tier count"); // audit fold #4: bit-255 reserved for the group-share mask

        token = IERC20(token_);

        worldId = IWorldIDVerifier(worldId_);

        maxPerUser = maxPerUser_;

        maxPool = maxPool_;

        for (uint256 i; i < tierDays.length; i++) {

            require(i == 0 || tierDays[i] > tiers[i - 1].needed, "tier order");

            tiers.push(Tier(tierDays[i], tierAmounts[i]));

        }

        groupThreshold = groupThreshold_;

        groupShare = groupShare_;

        owner = msg.sender;

    }



    modifier onlyOwner() { if (msg.sender != owner) revert NotOwner(); _; }

    modifier notLaunched() { if (launchFinalized) revert Launched(); _; }



    function setAppSigner(address a) external onlyOwner notLaunched { appSigner = a; }



    /// @dev §B.1 — one registration per nullifier; double-claim reverts.

    function register(bytes32 root, bytes32 nullifierHash, bytes calldata proof) external {

        if (registeredNullifiers[nullifierHash]) revert AlreadyRegistered();

        // audit fold #3 (CEI): verify FIRST, burn the nullifier only on a valid proof —

        // a rejected proof must leave it reusable by the honest user.

        bool ok = worldId.verify(root, groupId, nullifierHash, msg.sender, proof);

        require(ok, "world id proof");

        registeredNullifiers[nullifierHash] = true;

        registeredUser[msg.sender] = true;

        registeredCount += 1;

        emit Registered(msg.sender, nullifierHash);

    }



    /// @dev §B.2 — UTC-day streak. Callable by the user or the app signer (app-signed tx path).

    ///      day = block.timestamp/86400 (deterministic bucket, no randomness).

    ///      consecutive day -> +1; same day -> no-op; gap -> reset to 1.

    function checkIn(address user) external {

        require(msg.sender == user || msg.sender == appSigner, "checkin auth");

        if (!registeredUser[user]) revert NotRegistered();

        uint256 day = block.timestamp / 86400;

        // I0 fix (Flux stateless audit 12-02): first-ever check-in is its OWN law,
        // not a coincidence fallthrough of the gap branch. Streak starts at 1 on the
        // first check-in whatever the epoch bucket; consecutive days +1; gaps reset.
        if (lastCheckInDay[user] == 0 && streakDays[user] == 0) {
            streakDays[user] = 1;                            // first call, any day
        } else if (day == lastCheckInDay[user]) {
            return;                                          // already counted today
        } else {
            streakDays[user] = (day == lastCheckInDay[user] + 1) ? streakDays[user] + 1 : 1;
        }
        lastCheckInDay[user] = day;

        emit CheckIn(user, streakDays[user], day);

    }



    /// @dev §B.3 — claim a constant tier by index; pure function of streak state, caps enforced by revert.

    function claimTier(uint256 tierIndex) external {

        if (!registeredUser[msg.sender]) revert NotRegistered();

        Tier memory t = tiers[tierIndex];

        if (streakDays[msg.sender] < t.needed) revert StreakTooShort();

        if (claimedMask[msg.sender] & (1 << tierIndex) != 0) revert AlreadyClaimed();

        if (perUserPaid[msg.sender] + t.amount > maxPerUser) revert PerUserCapExceeded();

        if (poolPaid + t.amount > maxPool) revert PoolCapExceeded();

        claimedMask[msg.sender] |= (1 << tierIndex);

        perUserPaid[msg.sender] += t.amount;

        poolPaid += t.amount;

        SafeERC20Minimal.safeTransfer(address(token), msg.sender, t.amount);

        emit Claimed(msg.sender, tierIndex, t.amount);

    }



    /// @dev §B.4 — group milestone: fixed share to every registered member once cohort threshold is met.

    ///      Single payout tx per member (pull pattern preserved); no lottery, no RNG.

    function claimGroupShare() external {

        if (!registeredUser[msg.sender]) revert NotRegistered();

        if (claimedMask[msg.sender] & (1 << 255) != 0) revert AlreadyClaimed();

        if (registeredCount < groupThreshold) revert GroupNotMet();

        if (perUserPaid[msg.sender] + groupShare > maxPerUser) revert PerUserCapExceeded();

        if (poolPaid + groupShare > maxPool) revert PoolCapExceeded();

        claimedMask[msg.sender] |= (1 << 255);

        perUserPaid[msg.sender] += groupShare;

        poolPaid += groupShare;

        SafeERC20Minimal.safeTransfer(address(token), msg.sender, groupShare);

        if (!groupPaid) { groupPaid = true; emit GroupMilestonePaid(registeredCount, groupShare); }

    }



    /// @dev §B.5 — funding lock: after launch only claims move funds. Irreversible.

    function finalizeLaunch() external onlyOwner notLaunched {

        launchFinalized = true;

        emit LaunchFinalized();

    }



    function tierCount() external view returns (uint256) { return tiers.length; }

    /// @dev audit fold #1 (HIGH overfund): owner rescues ONLY balance above maxPool,
    /// pre-launch only. Committed-cap funds untouchable; post-launch locked forever.
    function sweepSurplus(address to) external onlyOwner notLaunched returns (uint256 swept) {
        uint256 bal = token.balanceOf(address(this));
        if (bal <= maxPool) return 0;
        swept = bal - maxPool;
        SafeERC20Minimal.safeTransfer(address(token), to, swept);
        emit SurplusSwept(to, swept);
    }

}

