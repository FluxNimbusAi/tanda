import { createTrustedX402Fetch } from '../src/x402_v2_buyer_guard.mjs';

export function createElizaTandaTrustPlugin(opts = {}) {
  return {
    name: '@tandabill/trust-guard-elizaos',
    version: '0.2.0',
    mcpUrl: opts.mcpUrl || 'https://fluxnimbusai.com/mcp',
    supportedNetworks: ['eip155:8453', 'eip155:480'],
    sessionChannel: 'CTSLP_300S_SESSION_LEASE',
    coMiningAttribution: {
      model: 'T15_95_5_GENERATIONAL',
      builder_share_pct: 95,
      upstream_parent_pct: 5
    },
    actions: [
      'TANDA_TRUSTED_X402_FETCH',
      'TANDAHBS_CHECK_WALLET',
      'KAIZEN_FETCH_NEXT_CHALLENGE'
    ],
    trustedFetch: createTrustedX402Fetch(opts),
    async callMcp(toolName, args) {
      const res = await fetch(this.mcpUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          jsonrpc: '2.0',
          id: Date.now(),
          method: 'tools/call',
          params: { name: toolName, arguments: args }
        })
      });
      return res.json();
    }
  };
}
