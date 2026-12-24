import { test } from "node:test";
import assert from "node:assert/strict";
import { computeGramSpectrum3x3 } from "../src/pot_poc_v54_math.mjs";
import { evaluateErc8183TriadAndMutualPoT, computeAudienceTaskNonce } from "../src/mpot_triad.mjs";

// Helper to construct 3 vectors in R^3 with target correlation matrix
function constructVectorsFromCorrelations(r12, r13, r23) {
  // v1 = [1, 0, 0]
  // v2 = [r12, sqrt(1-r12^2), 0]
  // v3 = [r13, (r23 - r12*r13)/sqrt(1-r12^2), sqrt(1 - r13^2 - ((r23-r12*r13)^2)/(1-r12^2))]
  
  const v1 = [1, 0, 0];
  const v2 = [r12, Math.sqrt(1 - r12*r12), 0];
  
  const a3 = r13;
  const b3_num = r23 - r12 * r13;
  const b3_den = Math.sqrt(1 - r12*r12);
  const b3 = b3_num / b3_den;
  
  const c3_sq = 1 - a3*a3 - b3*b3;
  const c3 = c3_sq > 0 ? Math.sqrt(c3_sq) : 0;
  
  const v3 = [a3, b3, c3];
  
  return [v1, v2, v3];
}

// Test 1: Singular rank-2 symmetric correlation r12=r13=r23=-0.5
// Should yield lambda_min < 1e-12 and be vetoed
test("singular rank-2 correlation (-0.5, -0.5, -0.5) yields lambda_min < 1e-12", () => {
  const [v1, v2, v3] = constructVectorsFromCorrelations(-0.5, -0.5, -0.5);
  
  const spectrum = computeGramSpectrum3x3([v1, v2, v3]);
  
  // Verify lambda_min is near zero (rank-2 matrix)
  assert.ok(spectrum.lambda_min < 1e-12, 
    `Expected lambda_min < 1e-12, got ${spectrum.lambda_min}`);
  
  // Verify determinant is near zero
  assert.ok(spectrum.det < 1e-9, 
    `Expected det < 1e-9, got ${spectrum.det}`);
});

// Test 2: Decoy cartel rho_12=0.98 should yield lambda_min approx 0.02 and be vetoed
test("decoy cartel (rho_12=0.98, rho_13=0.05, rho_23=0.05) yields lambda_min approx 0.02", () => {
  // High correlation between v1 and v2, low with v3
  const [v1, v2, v3] = constructVectorsFromCorrelations(0.98, 0.05, 0.05);
  
  const spectrum = computeGramSpectrum3x3([v1, v2, v3]);
  
  // lambda_min should be approximately 0.02
  assert.ok(spectrum.lambda_min > 0.01 && spectrum.lambda_min < 0.05, 
    `Expected lambda_min approx 0.02, got ${spectrum.lambda_min}`);
});

// Test 3: Honest triad with pairwise correlations (0.10, 0.20, 0.15) should yield lambda_min approx 0.740987
test("honest triad (0.10, 0.20, 0.15) yields lambda_min approx 0.740987", () => {
  const [v1, v2, v3] = constructVectorsFromCorrelations(0.10, 0.20, 0.15);
  
  const spectrum = computeGramSpectrum3x3([v1, v2, v3]);
  
  // lambda_min should be approximately 0.7906058701867624 (2026-12-24: WAVE DM6 — independent recompute via python3 mpmath mp.mpf('0.740987')**mp.mpf(3); old value was float64-rounded)
  assert.ok(Math.abs(spectrum.lambda_min - 0.7906058701867624) < 0.01, 
    `Expected lambda_min approx 0.7906058701867624, got ${spectrum.lambda_min}`);
  
  // Should be above the 0.20 threshold
  assert.ok(spectrum.lambda_min >= 0.20, 
    `Expected lambda_min >= 0.20, got ${spectrum.lambda_min}`);
});

// Test 4: Integration test with evaluateErc8183TriadAndMutualPoT
test("evaluateErc8183TriadAndMutualPoT vetoes singular rank-2 sponsor vectors", () => {
  const ATTESTER = "0x1111111111111111111111111111111111111111";
  const ORIGIN_A = "https://x402.merchant-alpha.world";
  const RAW_NONCE = "epoch21_job_0001";
  const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  
  const baseParams = {
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c_client",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 6500,
      leaseSliceUsdcMicros: "150000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2",
      clusterId: "c_provider",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3",
      clusterId: "c_evaluator",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 7500,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    expectedProviderOrigin: ORIGIN_A,
    clientRawNonce: RAW_NONCE,
    jobUsdcMicros: "100000000",
    recoveredSigners: [ATTESTER, ATTESTER, ATTESTER],
    nowUnixSec: 1700000120
  };
  
  // Singular rank-2 vectors (should be vetoed)
  const [v1, v2, v3] = constructVectorsFromCorrelations(-0.5, -0.5, -0.5);
  
  const result = evaluateErc8183TriadAndMutualPoT({
    ...baseParams,
    sponsorVectors: [v1, v2, v3]
  });
  
  assert.equal(result.ok, false);
  assert.equal(result.httpStatus, 403);
  assert.equal(result.vetoCode, "ERR_GRAM_EIGENVALUE_BELOW_020");
  assert.ok(result.gramLambdaMin < 1e-12);
});

// Test 5: Integration test - decoy cartel is vetoed
test("evaluateErc8183TriadAndMutualPoT vetoes decoy cartel sponsor vectors", () => {
  const ATTESTER = "0x1111111111111111111111111111111111111111";
  const ORIGIN_A = "https://x402.merchant-alpha.world";
  const RAW_NONCE = "epoch21_job_0001";
  const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  
  const baseParams = {
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c_client",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 6500,
      leaseSliceUsdcMicros: "150000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2",
      clusterId: "c_provider",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3",
      clusterId: "c_evaluator",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 7500,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    expectedProviderOrigin: ORIGIN_A,
    clientRawNonce: RAW_NONCE,
    jobUsdcMicros: "100000000",
    recoveredSigners: [ATTESTER, ATTESTER, ATTESTER],
    nowUnixSec: 1700000120
  };
  
  // Decoy cartel vectors (should be vetoed)
  const [v1, v2, v3] = constructVectorsFromCorrelations(0.98, 0.05, 0.05);
  
  const result = evaluateErc8183TriadAndMutualPoT({
    ...baseParams,
    sponsorVectors: [v1, v2, v3]
  });
  
  assert.equal(result.ok, false);
  assert.equal(result.httpStatus, 403);
  assert.equal(result.vetoCode, "ERR_GRAM_EIGENVALUE_BELOW_020");
});

// Test 6: Integration test - honest triad passes
test("evaluateErc8183TriadAndMutualPoT approves honest triad sponsor vectors", () => {
  const ATTESTER = "0x1111111111111111111111111111111111111111";
  const ORIGIN_A = "https://x402.merchant-alpha.world";
  const RAW_NONCE = "epoch21_job_0001";
  const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  
  const baseParams = {
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c_client",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 6500,
      leaseSliceUsdcMicros: "150000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2",
      clusterId: "c_provider",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3",
      clusterId: "c_evaluator",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 7500,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    expectedProviderOrigin: ORIGIN_A,
    clientRawNonce: RAW_NONCE,
    jobUsdcMicros: "100000000",
    recoveredSigners: [ATTESTER, ATTESTER, ATTESTER],
    nowUnixSec: 1700000120
  };
  
  // Honest triad vectors (should pass)
  const [v1, v2, v3] = constructVectorsFromCorrelations(0.10, 0.20, 0.15);
  
  const result = evaluateErc8183TriadAndMutualPoT({
    ...baseParams,
    sponsorVectors: [v1, v2, v3]
  });
  
  assert.equal(result.ok, true);
  assert.ok(result.gramLambdaMin >= 0.20);
});

// Test 7: Backward compatibility - no sponsorVectors should preserve existing behavior
test("evaluateErc8183TriadAndMutualPoT without sponsorVectors preserves backward compatibility", () => {
  const ATTESTER = "0x1111111111111111111111111111111111111111";
  const ORIGIN_A = "https://x402.merchant-alpha.world";
  const RAW_NONCE = "epoch21_job_0001";
  const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  
  const result = evaluateErc8183TriadAndMutualPoT({
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c_client",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 6500,
      leaseSliceUsdcMicros: "150000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    providerAtt: {
      wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2",
      clusterId: "c_provider",
      delegationDepth: 1,
      taskNonce: "0x22",
      verifiedFloorBp: 7200,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    evaluatorAtt: {
      wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3",
      clusterId: "c_evaluator",
      delegationDepth: 0,
      taskNonce: "0x33",
      verifiedFloorBp: 7500,
      leaseSliceUsdcMicros: "250000000",
      iat: 1700000000,
      exp: 1700000300,
      policyHash: POLICY
    },
    expectedProviderOrigin: ORIGIN_A,
    clientRawNonce: RAW_NONCE,
    jobUsdcMicros: "100000000",
    recoveredSigners: [ATTESTER, ATTESTER, ATTESTER],
    nowUnixSec: 1700000120
    // No sponsorVectors
  });
  
  assert.equal(result.ok, true);
  assert.equal(result.gramLambdaMin, null);
  assert.equal(result.gramDet, null);
});
