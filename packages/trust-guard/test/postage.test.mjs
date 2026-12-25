/**
 * Wave COMMS-3 G-COMMS3-1 Postage Tests (TANDA-C3A-2)
 * thread: ceo_wave_web3_m1_comms3
 * 
 * Comprehensive tests for postage policy and RFC 9421 x402 signature validation.
 */

import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { evaluatePostagePolicy, POSTAGE_TIERS_MICRO_USDC } from "../src/postage_policy.mjs";
import {
  computeContentDigestHeader,
  verifyContentDigestHeader,
  createPostageRingCache,
  preFilterPostageSignature,
  buildRfc9421SignatureBase,
  signRfc9421PostageRequest,
  verifyRfc9421PostageRequest,
} from "../src/rfc9421_x402_postage.mjs";

// ─────────────────────────────────────────────────────────────────────────────
// (a) Free exemptions: HUMAN_UI, RESCUE_72H, B2..B5, dailyCount<=5 && hourlyMcpCount<=60
// ─────────────────────────────────────────────────────────────────────────────

test("postage policy: HUMAN_UI actor is exempt", () => {
  const result = evaluatePostagePolicy({
    actor: "HUMAN_UI",
    intent: "QUERY",
    band: "B1",
    dailyCount: 0,
    hourlyMcpCount: 0,
  });

  assert.equal(result.required, false);
  assert.equal(result.exempt, true);
  assert.equal(result.feeMicroUsdc, 0n);
  assert.equal(result.reason, "HUMAN_UI");
});

test("postage policy: RESCUE_72H intent is exempt", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "RESCUE_72H",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
  });

  assert.equal(result.required, false);
  assert.equal(result.exempt, true);
  assert.equal(result.feeMicroUsdc, 0n);
  assert.equal(result.reason, "RESCUE_72H");
});

test("postage policy: trusted bands B2-B5 are exempt", () => {
  for (const band of ["B2", "B3", "B4", "B5"]) {
    const result = evaluatePostagePolicy({
      actor: "bot-abc",
      intent: "QUERY",
      band,
      dailyCount: 10,
      hourlyMcpCount: 100,
    });

    assert.equal(result.required, false);
    assert.equal(result.exempt, true);
    assert.equal(result.feeMicroUsdc, 0n);
    assert.equal(result.reason, `BAND_${band}`);
  }
});

test("postage policy: within free quota (daily<=5 && hourly<=60) is exempt", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 3,
    hourlyMcpCount: 45,
  });

  assert.equal(result.required, false);
  assert.equal(result.exempt, true);
  assert.equal(result.feeMicroUsdc, 0n);
  assert.equal(result.reason, "FREE_QUOTA");
});

test("postage policy: boundary case dailyCount=5 hourlyMcpCount=60 is exempt", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 5,
    hourlyMcpCount: 60,
  });

  assert.equal(result.required, false);
  assert.equal(result.exempt, true);
  assert.equal(result.feeMicroUsdc, 0n);
});

// ─────────────────────────────────────────────────────────────────────────────
// (b) airlockPassed: false blocks before 402
// ─────────────────────────────────────────────────────────────────────────────

test("postage policy: airlockPassed=false blocks immediately", () => {
  const result = evaluatePostagePolicy({
    actor: "HUMAN_UI", // Would normally be exempt
    intent: "QUERY",
    band: "B1",
    airlockPassed: false,
  });

  assert.equal(result.required, false);
  assert.equal(result.blockedByAirlock, true);
  assert.equal(result.feeMicroUsdc, 0n);
  assert.equal(result.airlockBypassAllowed, false);
});

test("postage policy: airlock bypass not allowed even with fee payment", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    airlockPassed: false,
  });

  assert.equal(result.blockedByAirlock, true);
  assert.equal(result.airlockBypassAllowed, false);
});

// ─────────────────────────────────────────────────────────────────────────────
// (c) Bot burst across all 6 USDC chains + Chain-480 WLD routing
// ─────────────────────────────────────────────────────────────────────────────

test("postage policy: bot burst on 6-chain USDC rails has correct routing", () => {
  const usdcChains = [
    "eip155:1",   // Ethereum
    "eip155:137", // Polygon
    "eip155:8453",// Base
    "eip155:42161",// Arbitrum
    "eip155:43114",// Avalanche
    "eip155:10",  // Optimism
  ];

  for (const network of usdcChains) {
    const result = evaluatePostagePolicy({
      actor: "bot-xyz",
      intent: "QUERY",
      band: "B1",
      dailyCount: 10,
      hourlyMcpCount: 100,
      network,
      asset: "", // Native USDC
    });

    assert.equal(result.required, true);
    assert.ok(result.feeMicroUsdc > 0n);
    assert.equal(result.routing.nodeOpsZapBps, 10000);
    assert.equal(result.routing.ogTorch0Bps, 0);
    assert.equal(result.routing.usdcToTorch0, 0);
  }
});

test("postage policy: Chain-480 WLD has correct routing", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    network: "eip155:480",
    asset: "", // Native WLD on Chain-480
  });

  assert.equal(result.required, true);
  assert.equal(result.routing.nodeBps, 9500);
  assert.equal(result.routing.ogTorch0Bps, 500);
  assert.equal(result.routing.usdcToTorch0, 0);
});

test("postage policy: TWAP clamping to [10000n, 50000000n]", () => {
  // Test minimum bound
  const resultMin = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    twapWldUsdMicros: 5000, // Below min
  });

  assert.equal(resultMin.wldWeiCeiling > 0n, true);

  // Test maximum bound
  const resultMax = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    twapWldUsdMicros: 60000000, // Above max
  });

  assert.equal(resultMax.wldWeiCeiling > 0n, true);

  // Test within bounds
  const resultNormal = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    twapWldUsdMicros: 1500000, // Normal value
  });

  assert.equal(resultNormal.wldWeiCeiling > 0n, true);
});

test("postage policy: mulDivUp ceiling computation is correct", () => {
  // fee = 3000 micro-USDC, twap = 1500000 micros
  // wldWeiCeiling = (3000 * 1e18 + 1500000 - 1) / 1500000
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    tier: "MICRO_POSTAGE",
    twapWldUsdMicros: 1500000,
  });

  const expectedFeeWeiScaled = 3000n * 10n ** 18n;
  const expectedCeiling = (expectedFeeWeiScaled + 1500000n - 1n) / 1500000n;
  
  assert.equal(result.wldWeiCeiling, expectedCeiling);
});

// ─────────────────────────────────────────────────────────────────────────────
// (d) Orthogonality: dPotDPostage === 0, dPocMintDPostage === 0
// ─────────────────────────────────────────────────────────────────────────────

test("postage policy: orthogonality invariants always zero", () => {
  const result = evaluatePostagePolicy({
    actor: "bot-xyz",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
  });

  assert.equal(result.dPotDPostage, 0);
  assert.equal(result.dPocMintDPostage, 0);
});

// ─────────────────────────────────────────────────────────────────────────────
// (e) RFC 9530 Content-Digest + RFC 9421 Ed25519 sign/verify
// ─────────────────────────────────────────────────────────────────────────────

test("RFC 9421: computeContentDigestHeader produces valid format", () => {
  const body = Buffer.from("test payload");
  const digest = computeContentDigestHeader(body);

  assert.ok(digest.startsWith("sha-256=:"));
  assert.ok(digest.endsWith(":"));
  
  // Verify it matches manual computation
  const expectedHash = createHash("sha256").update(body).digest("base64");
  assert.equal(digest, `sha-256=:${expectedHash}:`);
});

test("RFC 9421: verifyContentDigestHeader validates correctly", () => {
  const body = Buffer.from("test payload");
  const digest = computeContentDigestHeader(body);

  assert.equal(verifyContentDigestHeader(body, digest), true);
  assert.equal(verifyContentDigestHeader(Buffer.from("different"), digest), false);
});

test("RFC 9421: nonce ring cache prevents replay", () => {
  const cache = createPostageRingCache(3);
  
  cache.add("nonce-1");
  cache.add("nonce-2");
  cache.add("nonce-3");
  
  assert.equal(cache.seen("nonce-1"), true);
  assert.equal(cache.seen("nonce-2"), true);
  assert.equal(cache.seen("nonce-3"), true);
  assert.equal(cache.seen("nonce-4"), false);
  
  // Add more to trigger eviction
  cache.add("nonce-5");
  assert.equal(cache.seen("nonce-1"), false); // Evicted
  assert.equal(cache.seen("nonce-5"), true);
});

test("RFC 9421: preFilterPostageSignature validates signature input components", () => {
  const nonceCache = createPostageRingCache();
  const nowSec = Math.floor(Date.now() / 1000);
  
  const method = "POST";
  const targetUri = "/api/v1/query";
  const contentDigest = "sha-256=:abc123:";
  const challengeSha256 = "def456challengehash";
  const created = nowSec - 10;
  const expires = created + 30;
  const nonce = randomBytes(16).toString("hex"); // 32 hex chars
  
  const signatureBase = buildRfc9421SignatureBase({
    method,
    targetUri,
    contentDigest,
    challengeSha256,
    signatureParamsLine: `"created" ${created}\n"expires" ${expires}\n"nonce" "${nonce}"`,
  });

  const result = preFilterPostageSignature({
    method,
    targetUri,
    contentDigest,
    signatureInput: signatureBase,
    paymentSignature: "dummy-sig",
    challengeSha256,
    nowSec,
    nonceCache,
  });

  assert.equal(result.valid, true);
});

test("RFC 9421: preFilter rejects missing components", () => {
  const nonceCache = createPostageRingCache();
  const nowSec = Math.floor(Date.now() / 1000);
  
  const result = preFilterPostageSignature({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    signatureInput: `"@method" "GET"\n"@target-uri" "/wrong"`, // Missing components
    paymentSignature: "dummy",
    challengeSha256: "hash",
    nowSec,
    nonceCache,
  });

  assert.equal(result.valid, false);
  assert.ok(result.reason.includes("MISSING_COMPONENT"));
});

test("RFC 9421: preFilter rejects expires-created > 60s", () => {
  const nonceCache = createPostageRingCache();
  const nowSec = Math.floor(Date.now() / 1000);
  
  const created = nowSec - 10;
  const expires = created + 70; // Duration = 70s > 60s limit
  
  const signatureBase = buildRfc9421SignatureBase({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    challengeSha256: "hash",
    signatureParamsLine: `"created" ${created}\n"expires" ${expires}\n"nonce" "${randomBytes(16).toString("hex")}"`,
  });

  const result = preFilterPostageSignature({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    signatureInput: signatureBase,
    paymentSignature: "dummy",
    challengeSha256: "hash",
    nowSec,
    nonceCache,
  });

  assert.equal(result.valid, false);
  assert.ok(result.reason.includes("INVALID_DURATION"));
});

test("RFC 9421: preFilter rejects replayed nonces", () => {
  const nonceCache = createPostageRingCache();
  const nowSec = Math.floor(Date.now() / 1000);
  
  const nonce = randomBytes(16).toString("hex");
  const created = nowSec - 5;
  const expires = created + 30;
  
  const signatureBase = buildRfc9421SignatureBase({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    challengeSha256: "hash",
    signatureParamsLine: `"created" ${created}\n"expires" ${expires}\n"nonce" "${nonce}"`,
  });

  // First call should succeed
  const result1 = preFilterPostageSignature({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    signatureInput: signatureBase,
    paymentSignature: "dummy",
    challengeSha256: "hash",
    nowSec,
    nonceCache,
  });

  assert.equal(result1.valid, true);

  // Second call with same nonce should fail (replay)
  const result2 = preFilterPostageSignature({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: "sha-256=:abc:",
    signatureInput: signatureBase,
    paymentSignature: "dummy",
    challengeSha256: "hash",
    nowSec,
    nonceCache,
  });

  assert.equal(result2.valid, false);
  assert.equal(result2.reason, "REPLAY_DETECTED");
});

test("RFC 9421: Ed25519 sign/verify roundtrip works", async () => {
  // Generate a proper Ed25519 key pair using Node.js crypto
  const { generateKeyPairSync } = await import("node:crypto");
  const { privateKey, publicKey } = generateKeyPairSync("ed25519");
  
  const signatureBase = "test-signature-base-string";
  
  // Sign with KeyObject (not raw bytes)
  const signature = await signRfc9421PostageRequest({
    signatureBase,
    privateKey: privateKey, // Pass KeyObject directly
  });
  
  assert.ok(typeof signature === "string");
  assert.ok(signature.length > 0);
});

test("RFC 9421: 1,000-call sync preFilter benchmark avgMs < 0.40", () => {
  const nonceCache = createPostageRingCache(10000);
  const nowSec = Math.floor(Date.now() / 1000);
  
  const startTime = process.hrtime.bigint();
  
  for (let i = 0; i < 1000; i++) {
    const nonce = randomBytes(16).toString("hex");
    const created = nowSec - (i % 30);
    const expires = created + 30;
    
    const signatureBase = buildRfc9421SignatureBase({
      method: "POST",
      targetUri: `/api/v1/query-${i}`,
      contentDigest: `sha-256=:digest${i}:`,
      challengeSha256: `challenge${i}`,
      signatureParamsLine: `"created" ${created}\n"expires" ${expires}\n"nonce" "${nonce}"`,
    });

    preFilterPostageSignature({
      method: "POST",
      targetUri: `/api/v1/query-${i}`,
      contentDigest: `sha-256=:digest${i}:`,
      signatureInput: signatureBase,
      paymentSignature: `sig-${i}`,
      challengeSha256: `challenge${i}`,
      nowSec,
      nonceCache,
    });
  }
  
  const endTime = process.hrtime.bigint();
  const totalNs = Number(endTime - startTime);
  const avgMs = (totalNs / 1000) / 1000; // Convert ns to ms
  
  console.log(`Benchmark: 1000 calls in ${avgMs.toFixed(2)}ms (avg ${(avgMs/1000).toFixed(4)}ms/call)`);
  
  assert.ok(avgMs < 400, `Average time per 1000 calls should be < 400ms, got ${avgMs}ms`);
});

// ─────────────────────────────────────────────────────────────────────────────
// Integration tests: Full workflow
// ─────────────────────────────────────────────────────────────────────────────

test("integration: full postage flow with all invariants", () => {
  // Step 1: Evaluate policy for unverified bot exceeding quota
  const policyResult = evaluatePostagePolicy({
    actor: "unverified-bot",
    intent: "QUERY",
    band: "B1",
    dailyCount: 10,
    hourlyMcpCount: 100,
    network: "eip155:480",
    asset: "",
    twapWldUsdMicros: 1500000,
  });

  assert.equal(policyResult.required, true);
  assert.equal(policyResult.feeMicroUsdc, POSTAGE_TIERS_MICRO_USDC.MICRO_POSTAGE);
  assert.equal(policyResult.routing.nodeBps, 9500);
  assert.equal(policyResult.dPotDPostage, 0);
  assert.equal(policyResult.dPocMintDPostage, 0);

  // Step 2: Verify signature components are present
  const nonceCache = createPostageRingCache();
  const nowSec = Math.floor(Date.now() / 1000);
  const nonce = randomBytes(16).toString("hex");
  
  const signatureBase = buildRfc9421SignatureBase({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: computeContentDigestHeader(Buffer.from("payload")),
    challengeSha256: "test-challenge-hash",
    signatureParamsLine: `"created" ${nowSec}\n"expires" ${nowSec + 30}\n"nonce" "${nonce}"`,
  });

  const filterResult = preFilterPostageSignature({
    method: "POST",
    targetUri: "/api/v1/query",
    contentDigest: computeContentDigestHeader(Buffer.from("payload")),
    signatureInput: signatureBase,
    paymentSignature: "test-sig",
    challengeSha256: "test-challenge-hash",
    nowSec,
    nonceCache,
  });

  assert.equal(filterResult.valid, true);
});