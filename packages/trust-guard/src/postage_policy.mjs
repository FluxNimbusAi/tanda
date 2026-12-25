/**
 * Wave COMMS-3 G-COMMS3-1 Postage Policy (Newton-certified)
 * TANDA-C3A-1 | thread: ceo_wave_web3_m1_comms3
 * 
 * Exports:
 * - POSTAGE_TIERS_MICRO_USDC: fee tiers in micro-USDC
 * - evaluatePostagePolicy(): policy decision engine with airlock-first gating
 */

export const POSTAGE_TIERS_MICRO_USDC = {
  MICRO_POSTAGE: 3000n,
  CONTESTED_APPEAL_TRIAD: 15000n,
};

export const FREE_DAILY_QUOTA = 5;
export const FREE_HOURLY_MCP_QUOTA = 60;

/**
 * Evaluate postage policy for a request.
 * 
 * Invariants:
 * - Airlock always precedes 402 (airlockPassed=false blocks immediately)
 * - Exemptions: HUMAN_UI, RESCUE_72H, bands B2-B5, or within free quotas
 * - Unverified bot bursts pay tier-based fee with TWAP clamping
 * - G-COMMS3-1 routing: Chain-480 WLD vs 6-chain USDC rails (orthogonality)
 * 
 * @param {Object} params
 * @param {string} params.actor - Actor identifier
 * @param {string} params.intent - Intent code (e.g., "RESCUE_72H")
 * @param {string} params.band - Band code ("B1".."B5")
 * @param {number} [params.dailyCount=0] - Daily request count
 * @param {number} [params.hourlyMcpCount=0] - Hourly MCP count
 * @param {string} [params.tier="MICRO_POSTAGE"] - Postage tier name
 * @param {string} [params.network="eip155:480"] - Network identifier
 * @param {string} [params.asset=""] - Asset address (empty = native)
 * @param {number|bigint} [params.twapWldUsdMicros=1500000] - TWAP price in micros
 * @param {boolean} [params.airlockPassed=true] - Airlock check result
 * @returns {Object} Policy decision with required, feeMicroUsdc, routing info
 */
export function evaluatePostagePolicy({
  actor,
  intent,
  band,
  dailyCount = 0,
  hourlyMcpCount = 0,
  tier = "MICRO_POSTAGE",
  network = "eip155:480",
  asset = "",
  twapWldUsdMicros = 1500000,
  airlockPassed = true,
}) {
  // ─────────────────────────────────────────────────────────────────────────
  // STEP 0: Airlock gate (always precedes 402 — attackers cannot buy bypass)
  // ─────────────────────────────────────────────────────────────────────────
  if (!airlockPassed) {
    return {
      required: false,
      blockedByAirlock: true,
      feeMicroUsdc: 0n,
      airlockBypassAllowed: false,
      dPotDPostage: 0,
      dPocMintDPostage: 0,
    };
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 1: Exemption checks (human UI, rescue, trusted bands, free quota)
  // ─────────────────────────────────────────────────────────────────────────
  const isHumanUI = actor === "HUMAN_UI";
  const isRescue72H = intent === "RESCUE_72H";
  const isTrustedBand = ["B2", "B3", "B4", "B5"].includes(band);
  const withinFreeQuota = dailyCount <= FREE_DAILY_QUOTA && hourlyMcpCount <= FREE_HOURLY_MCP_QUOTA;

  if (isHumanUI || isRescue72H || isTrustedBand || withinFreeQuota) {
    return {
      required: false,
      exempt: true,
      feeMicroUsdc: 0n,
      reason: isHumanUI ? "HUMAN_UI" 
            : isRescue72H ? "RESCUE_72H"
            : isTrustedBand ? `BAND_${band}`
            : "FREE_QUOTA",
      dPotDPostage: 0,
      dPocMintDPostage: 0,
    };
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 2: Unverified bot burst — compute fee with TWAP clamping
  // ─────────────────────────────────────────────────────────────────────────
  const feeMicroUsdc = POSTAGE_TIERS_MICRO_USDC[tier] || POSTAGE_TIERS_MICRO_USDC.MICRO_POSTAGE;

  // Clamp TWAP to [10000n, 50000000n] micros (safety bounds)
  const twapClamped = BigInt(twapWldUsdMicros);
  const TWAP_MIN = 10000n;
  const TWAP_MAX = 50000000n;
  const twapSafe = twapClamped < TWAP_MIN ? TWAP_MIN 
                 : twapClamped > TWAP_MAX ? TWAP_MAX 
                 : twapClamped;

  // Compute WLD wei ceiling: (fee * 1e18 + twap - 1) / twap
  const feeWeiScaled = feeMicroUsdc * 10n ** 18n;
  const wldWeiCeiling = (feeWeiScaled + twapSafe - 1n) / twapSafe;

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 3: G-COMMS3-1 routing invariant (orthogonality enforcement)
  // ─────────────────────────────────────────────────────────────────────────
  // Chain-480 WLD rail: nodeBps=9500, ogTorch0Bps=500, usdcToTorch0=0
  // 6-chain native USDC rails: nodeOpsZapBps=10000, ogTorch0Bps=0, usdcToTorch0=0
  const isChain480Wld = network === "eip155:480" && asset === "";
  
  const routing = isChain480Wld
    ? { nodeBps: 9500, ogTorch0Bps: 500, usdcToTorch0: 0 }
    : { nodeOpsZapBps: 10000, ogTorch0Bps: 0, usdcToTorch0: 0 };

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 4: Orthogonality invariants (always zero for dPot/dPoc mint)
  // ─────────────────────────────────────────────────────────────────────────
  return {
    required: true,
    feeMicroUsdc,
    wldWeiCeiling,
    routing,
    dPotDPostage: 0,        // Orthogonality: postage ≠ pot-d post-fee
    dPocMintDPostage: 0,    // Orthogonality: postage ≠ poc-mint post-fee
    airlockBypassAllowed: false,  // Hard invariant: no bypass even with fee
  };
}