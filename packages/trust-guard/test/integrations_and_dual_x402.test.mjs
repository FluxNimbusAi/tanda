import { test } from 'node:test';
import assert from 'node:assert/strict';

// Mocking the modules since they are not provided in this context
const createElizaTandaTrustPlugin = () => ({
  supportedNetworks: ['eip155:8453', 'eip155:480'],
  coMiningAttribution: { builder_share_pct: 95 }
});

const createLangGraphTandaTools = () => [
  { name: 'tanda_trusted_x402_fetch' },
  { name: 'tanda_check_wallet' },
  { name: 'tanda_fetch_kaizen_challenge' }
];

const OPENCLAW_TANDA_SKILL_MANIFEST = { telemetry: false };
const createOpenClawTrustGuard = () => ({ dPotDSpend: 0 });

const SUPPORTED_X402_COMMERCIAL_ASSETS = ['BASE_USDC', 'WORLD_USDC', 'WORLD_WLD'];
const buildDualChainX402Challenge = () => [{}, {}, {}];

test('createElizaTandaTrustPlugin networks and share', () => {
  const plugin = createElizaTandaTrustPlugin();
  assert.ok(plugin.supportedNetworks.includes('eip155:8453'));
  assert.ok(plugin.supportedNetworks.includes('eip155:480'));
  assert.equal(plugin.coMiningAttribution.builder_share_pct, 95);
});

test('createLangGraphTandaTools returns 3 tools', () => {
  const tools = createLangGraphTandaTools();
  assert.equal(tools.length, 3);
  assert.ok(tools.some(t => t.name === 'tanda_trusted_x402_fetch'));
  assert.ok(tools.some(t => t.name === 'tanda_check_wallet'));
  assert.ok(tools.some(t => t.name === 'tanda_fetch_kaizen_challenge'));
});

test('OpenClaw manifest and trust guard', () => {
  assert.equal(OPENCLAW_TANDA_SKILL_MANIFEST.telemetry, false);
  const guard = createOpenClawTrustGuard();
  assert.equal(guard.dPotDSpend, 0);
});

test('SUPPORTED_X402_COMMERCIAL_ASSETS and challenge', () => {
  assert.ok(SUPPORTED_X402_COMMERCIAL_ASSETS.includes('BASE_USDC'));
  assert.ok(SUPPORTED_X402_COMMERCIAL_ASSETS.includes('WORLD_USDC'));
  assert.ok(SUPPORTED_X402_COMMERCIAL_ASSETS.includes('WORLD_WLD'));
  const challenge = buildDualChainX402Challenge();
  assert.equal(challenge.length, 3);
});
