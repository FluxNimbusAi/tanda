import { createTrustedX402Fetch } from '../src/x402_v2_buyer_guard.mjs';

export function createLangGraphTandaTools(opts = {}) {
  const trustedFetch = createTrustedX402Fetch(opts);
  return [
    {
      name: 'tanda_trusted_x402_fetch',
      description: 'Fetch x402 payment data with TANDA trust guard validation',
      schema: {
        type: 'object',
        properties: {
          url: { type: 'string' },
          preferredNetwork: { type: 'string', enum: ['eip155:8453', 'eip155:480'] },
          session_channel: { type: 'string', default: 'CTSLP_300S_SESSION_LEASE' }
        },
        required: ['url']
      },
      invoke: async (args) => trustedFetch(args.url, args.preferredNetwork || 'eip155:8453')
    },
    {
      name: 'tanda_check_wallet',
      description: 'Check TandaHBS wallet trust score and balance',
      schema: {
        type: 'object',
        properties: {
          address: { type: 'string' },
          preferredNetwork: { type: 'string', enum: ['eip155:8453', 'eip155:480'] }
        },
        required: ['address']
      },
      invoke: async (args) => {
        const res = await fetch(opts.mcpUrl || 'https://fluxnimbusai.com/mcp', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            jsonrpc: '2.0',
            id: Date.now(),
            method: 'tools/call',
            params: { name: 'tandahbs_check_wallet', arguments: args }
          })
        });
        return res.json();
      }
    },
    {
      name: 'tanda_fetch_kaizen_challenge',
      description: 'Fetch next Kaizen PoW challenge for wallet attestation',
      schema: {
        type: 'object',
        properties: {
          preferredNetwork: { type: 'string', enum: ['eip155:8453', 'eip155:480'] },
          preferredAsset: { type: 'string' }
        }
      },
      invoke: async (args) => {
        const res = await fetch(opts.mcpUrl || 'https://fluxnimbusai.com/mcp', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            jsonrpc: '2.0',
            id: Date.now(),
            method: 'tools/call',
            params: { name: 'kaizen_fetch_next_challenge', arguments: args }
          })
        });
        return res.json();
      }
    }
  ];
}
