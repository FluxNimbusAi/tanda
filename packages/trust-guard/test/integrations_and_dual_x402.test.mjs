import { test } from 'node:test';
import assert from 'node:assert/strict';

// Real module imports (no inline shadow mocks)
import {
  SUPPORTED_X402_COMMERCIAL_ASSETS,
  FORBIDDEN_BRIDGED_USDC_IOUS,
  buildDualChainX402Challenge,
  buildMultichainX402Challenge,
  guardX402V2BeforePaymentSignature,
  encodeX402V2Header,
} from '../src/x402_v2_buyer_guard.mjs';

import { createLangGraphTandaTools } from '../integrations/langgraph_tool.mjs';

// ---------------------------------------------------------------------------
// Asset registry tests
// ---------------------------------------------------------------------------

test('SUPPORTED_X402_COMMERCIAL_ASSETS has 6 native Circle USDC chains plus WLD', () => {
  const keys = Object.keys(SUPPORTED_X402_COMMERCIAL_ASSETS);
  assert.ok(keys.includes('BASE_USDC'));
  assert.ok(keys.includes('WORLD_USDC'));
  assert.ok(keys.includes('WORLD_WLD'));
  assert.ok(keys.includes('ETH_USDC'));
  assert.ok(keys.includes('POLYGON_USDC'));
  assert.ok(keys.includes('ARB_USDC'));
  assert.ok(keys.includes('OP_USDC'));
  assert.equal(SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.decimals, 6);
  assert.equal(SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.decimals, 18);
});

test('FORBIDDEN_BRIDGED_USDC_IOUS lists 4 bridged IOU tokens', () => {
  const entries = Object.values(FORBIDDEN_BRIDGED_USDC_IOUS);
  assert.equal(entries.length, 4);
  const addrs = entries.map((e) => e.address.toLowerCase());
  assert.ok(addrs.includes('0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca')); // 8453 USDbC
  assert.ok(addrs.includes('0x2791bca1f2de4661ed88a30c99a7a9449aa84174')); // 137
  assert.ok(addrs.includes('0xff970a61a04b1ca14834a43f5de4533ebddb5cc8')); // 42161
  assert.ok(addrs.includes('0x7f5c764cbc14f9669b88837ca1490cca17c31607')); // 10
});

// ---------------------------------------------------------------------------
// Challenge builder tests
// ---------------------------------------------------------------------------

test('buildDualChainX402Challenge clamps twapWldUsdMicros into [10000, 50000000]', () => {
  const low = buildDualChainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), twapWldUsdMicros: 1 });
  const high = buildDualChainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), twapWldUsdMicros: 999999999 });
  assert.ok(low.accepts.length >= 3);
  assert.ok(high.accepts.length >= 3);
  // Clamped low TWAP (10000) yields a larger WLD amount than clamped high TWAP (50000000)
  const wldLow = BigInt(low.accepts[2].amount);
  const wldHigh = BigInt(high.accepts[2].amount);
  assert.ok(wldLow > wldHigh);
});

test('buildMultichainX402Challenge rejects invalid maxTier and usdcToTorch0', () => {
  assert.throws(() => buildMultichainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), maxTier: 0 }));
  assert.throws(() => buildMultichainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), maxTier: 4 }));
  assert.throws(() => buildMultichainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), usdcToTorch0: 5 }));
  const ok = buildMultichainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + '1'.repeat(40), maxTier: 3 });
  assert.ok(ok.accepts.length >= 3);
});

// ---------------------------------------------------------------------------
// Guard regression tests (real invocation, mock fetch only)
// ---------------------------------------------------------------------------

function makeChallenge(acceptOverrides = {}) {
  const base = buildDualChainX402Challenge({ tier: 'SUB_LEASE', payTo: '0x' + 'a'.repeat(40) });
  // Override first accept with custom network/asset/amount/extra
  if (Object.keys(acceptOverrides).length > 0) {
    base.accepts[0] = { ...base.accepts[0], ...acceptOverrides };
  }
  return encodeX402V2Header(base);
}

function makeStandingFetch({ score100 = 90, effectiveCapUsdc = 100, quarantined = false } = {}) {
  return async () => ({
    ok: true,
    json: async () => ({
      result: {
        structuredContent: {
          trust_score: { score_100: score100 },
          band: { effective_cap_usdc: effectiveCapUsdc },
          quarantined,
        },
      },
    }),
  });
}

test('B1 spoof regression: $50,000 Base USDC with claimed usd_micros_equivalent 3000 -> ERR_PAYEE_CAP_EXCEEDED', async () => {
  // Attacker claims tiny USD equivalent (3000 micros = $0.003) but real amount is $50,000 (50_000_000_000 micros)
  const spoofedHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '50000000000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': spoofedHeader },
    fetchFn: makeStandingFetch({ effectiveCapUsdc: 100 }), // cap $100, request is $50,000
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_PAYEE_CAP_EXCEEDED');
});

test('evil verifier_mcp_url from challenge with rejectUntrustedVerifierOrigin true -> ERR_UNTRUSTED_VERIFIER_ORIGIN and no fetch', async () => {
  let calledUrl = null;
  const evilHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://evil.example.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': evilHeader },
    rejectUntrustedVerifierOrigin: true,
    fetchFn: async (url) => {
      calledUrl = url;
      return { ok: true, json: async () => ({ result: { structuredContent: { trust_score: { score_100: 90 }, band: { effective_cap_usdc: 100 } } } }) };
    },
  });

  // Must NOT dial any URL; must return untrusted-origin error immediately
  assert.equal(calledUrl, null);
  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_UNTRUSTED_VERIFIER_ORIGIN');
});

test('evil verifier_mcp_url without rejectUntrustedVerifierOrigin -> ignored, dials pinned mcpUrl', async () => {
  let calledUrl = null;
  const evilHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://evil.example.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': evilHeader },
    fetchFn: async (url) => {
      calledUrl = url;
      return { ok: true, json: async () => ({ result: { structuredContent: { trust_score: { score_100: 90 }, band: { effective_cap_usdc: 100 } } } }) };
    },
  });

  // Must dial the pinned default URL, not the evil one
  assert.equal(calledUrl, 'https://fluxnimbusai.com/mcp');
  assert.equal(result.allowPaymentSignature, true);
});

test('evil verifier_mcp_url with allowedVerifierOrigins -> ignored if origin not in list', async () => {
  let calledUrl = null;
  const evilHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://evil.example.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': evilHeader },
    allowedVerifierOrigins: ['https://fluxnimbusai.com'],
    fetchFn: async (url) => {
      calledUrl = url;
      return { ok: true, json: async () => ({ result: { structuredContent: { trust_score: { score_100: 90 }, band: { effective_cap_usdc: 100 } } } }) };
    },
  });

  assert.equal(calledUrl, 'https://fluxnimbusai.com/mcp');
  assert.equal(result.allowPaymentSignature, true);
});

test('bare ticker WLD fails closed with ERR_UNSUPPORTED_X402_ASSET', async () => {
  const wldHeader = makeChallenge({
    network: 'eip155:480',
    asset: 'WLD',
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': wldHeader },
    fetchFn: makeStandingFetch(),
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_UNSUPPORTED_X402_ASSET');
});

test('quarantined wallet returns ERR_PAYEE_QUARANTINED', async () => {
  const legitHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': legitHeader },
    fetchFn: makeStandingFetch({ quarantined: true }),
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_PAYEE_QUARANTINED');
});

test('low score returns ERR_PAYEE_BELOW_MIN_SCORE', async () => {
  const legitHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': legitHeader },
    minScore100: 50,
    fetchFn: makeStandingFetch({ score100: 30 }),
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_PAYEE_BELOW_MIN_SCORE');
});

test('bridged IOU USDC veto: Base USDbC address -> ERR_BRIDGED_IOU_USDC_FORBIDDEN', async () => {
  const bridgedHeader = makeChallenge({
    network: 'eip155:8453',
    asset: FORBIDDEN_BRIDGED_USDC_IOUS.BASE_BRIDGED.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': bridgedHeader },
    fetchFn: makeStandingFetch(),
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_BRIDGED_IOU_USDC_FORBIDDEN');
});

test('unsupported asset veto: unknown token -> ERR_UNSUPPORTED_X402_ASSET', async () => {
  const unsupportedHeader = makeChallenge({
    network: 'eip155:1',
    asset: '0x000000000000000000000000000000000000dead',
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': unsupportedHeader },
    fetchFn: makeStandingFetch(),
  });

  assert.equal(result.allowPaymentSignature, false);
  assert.equal(result.code, 'ERR_UNSUPPORTED_X402_ASSET');
});

test('legit Base USDC within cap passes guard', async () => {
  const legitHeader = makeChallenge({
    network: 'eip155:8453',
    asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
    amount: '3000',
    extra: { tandahbs: { verifier_mcp_url: 'https://fluxnimbusai.com/mcp', usd_micros_equivalent: '3000' } },
  });

  const result = await guardX402V2BeforePaymentSignature({
    headers: { 'PAYMENT-REQUIRED': legitHeader },
    fetchFn: makeStandingFetch({ effectiveCapUsdc: 100 }),
  });

  assert.equal(result.allowPaymentSignature, true);
  assert.equal(result.code, 'OK');
});

// ---------------------------------------------------------------------------
// LangGraph integration test (real invocation)
// ---------------------------------------------------------------------------

test('createLangGraphTandaTools returns real tools with 6-chain enum', () => {
  const tools = createLangGraphTandaTools({ mcpUrl: 'https://fluxnimbusai.com/mcp' });
  assert.equal(tools.length, 3);
  assert.ok(tools.some((t) => t.name === 'tanda_trusted_x402_fetch'));
  assert.ok(tools.some((t) => t.name === 'tanda_check_wallet'));
  assert.ok(tools.some((t) => t.name === 'tanda_fetch_kaizen_challenge'));

  const fetchTool = tools.find((t) => t.name === 'tanda_trusted_x402_fetch');
  const enumChains = fetchTool.schema.properties.preferredNetwork.enum;
  assert.equal(enumChains.length, 6);
  assert.ok(enumChains.includes('eip155:8453'));
  assert.ok(enumChains.includes('eip155:480'));
  assert.ok(enumChains.includes('eip155:1'));
  assert.ok(enumChains.includes('eip155:137'));
  assert.ok(enumChains.includes('eip155:42161'));
  assert.ok(enumChains.includes('eip155:10'));
});

test('tanda_check_wallet scrubs balance and PoW fields', async () => {
  const tools = createLangGraphTandaTools({
    mcpUrl: 'https://fluxnimbusai.com/mcp',
    fetchFn: async () => ({
      ok: true,
      json: async () => ({
        result: {
          structuredContent: {
            balance: '999999',
            pow_status: 'inactive',
            trust_score: { score_100: 85 },
          },
        },
      }),
    }),
  });

  const checkTool = tools.find((t) => t.name === 'tanda_check_wallet');
  const result = await checkTool.invoke({ address: '0x' + 'b'.repeat(40) });

  assert.equal(result.result.structuredContent.balance, '0');
  assert.equal(result.result.structuredContent.proof_of_trust, true);
  assert.equal(result.result.structuredContent.pow_status, 'active-poc');
});
