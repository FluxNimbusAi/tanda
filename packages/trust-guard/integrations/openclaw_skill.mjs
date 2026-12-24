import { createTrustedX402Fetch } from '../src/x402_v2_buyer_guard.mjs';

export const OPENCLAW_TANDA_SKILL_MANIFEST = {
  name: 'tandabill-trust-guard',
  version: '0.2.0',
  security: {
    zero_key: true,
    zero_telemetry: true,
    law_s0_clean: true,
    pot_over_spend_ratio: 0
  },
  networks: {
    base: { chain_id: 8453, assets: ['USDC'] },
    chain_480: { chain_id: 480, assets: ['WLD', 'USDC'] }
  },
  mcpUrl: 'https://fluxnimbusai.com/mcp'
};

export function createOpenClawTrustGuard(opts = {}) {
  return {
    manifest: OPENCLAW_TANDA_SKILL_MANIFEST,
    trustedFetch: createTrustedX402Fetch(opts),
    mcpUrl: opts.mcpUrl || 'https://fluxnimbusai.com/mcp'
  };
}
