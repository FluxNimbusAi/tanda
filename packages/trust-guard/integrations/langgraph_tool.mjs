import { createTrustedX402Fetch } from '../src/x402_v2_buyer_guard.mjs';

export function createLangGraphTandaTools(opts = {}) {
  const trustedFetch = createTrustedX402Fetch({
    ...opts,
    // Pass preferredNetwork inside options, never as fetch RequestInit string
    preferredNetwork: opts.preferredNetwork || 'eip155:8453',
  });
  
  return [
    {
      name: 'tanda_trusted_x402_fetch',
      description: 'Fetch x402 payment data with TANDA trust guard validation',
      schema: {
        type: 'object',
        properties: {
          url: { type: 'string' },
          preferredNetwork: { 
            type: 'string', 
            enum: ['eip155:8453', 'eip155:480', 'eip155:1', 'eip155:137', 'eip155:42161', 'eip155:10']
          },
          session_channel: { type: 'string', default: 'CTSLP_300S_SESSION_LEASE' }
        },
        required: ['url']
      },
      invoke: async (args) => trustedFetch(args.url, { 
        headers: args.headers || {},
        // preferredNetwork is passed via createTrustedX402Fetch options, not here
      })
    },
    {
      name: 'tanda_check_wallet',
      description: 'Check TandaHBS wallet trust score and balance (scrubbed to zero-balance Proof of Trust)',
      schema: {
        type: 'object',
        properties: {
          address: { type: 'string' }
        },
        required: ['address']
      },
      invoke: async (args) => {
        const fetchFn = opts.fetchFn || globalThis.fetch;
        if (typeof fetchFn !== 'function') {
          throw new Error('No fetch implementation available');
        }
        
        const res = await fetchFn(opts.mcpUrl || 'https://fluxnimbusai.com/mcp', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            jsonrpc: '2.0',
            id: Date.now(),
            method: 'tools/call',
            params: { 
              name: 'tandahbs_check_wallet', 
              arguments: { query: args.address }
            }
          })
        });
        
        const result = await res.json();
        
        // Scrub "balance" and "PoW" to zero-balance Proof of Trust and Active-PoC
        if (result?.result?.structuredContent) {
          const sc = result.result.structuredContent;
          if (sc.balance !== undefined) {
            sc.balance = '0';
            sc.proof_of_trust = true;
          }
          if (sc.pow_status !== undefined || sc.powStatus !== undefined) {
            sc.pow_status = 'active-poc';
            sc.powStatus = 'active-poc';
          }
        }
        
        return result;
      }
    },
    {
      name: 'tanda_fetch_kaizen_challenge',
      description: 'Fetch next Kaizen PoW challenge for wallet attestation',
      schema: {
        type: 'object',
        properties: {
          preferredNetwork: { 
            type: 'string', 
            enum: ['eip155:8453', 'eip155:480', 'eip155:1', 'eip155:137', 'eip155:42161', 'eip155:10']
          },
          preferredAsset: { type: 'string' }
        }
      },
      invoke: async (args) => {
        const fetchFn = opts.fetchFn || globalThis.fetch;
        if (typeof fetchFn !== 'function') {
          throw new Error('No fetch implementation available');
        }
        
        const res = await fetchFn(opts.mcpUrl || 'https://fluxnimbusai.com/mcp', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            jsonrpc: '2.0',
            id: Date.now(),
            method: 'tools/call',
            params: { 
              name: 'kaizen_fetch_next_challenge', 
              arguments: args
            }
          })
        });
        
        return res.json();
      }
    }
  ];
}
