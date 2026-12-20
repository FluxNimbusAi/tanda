import assert from "node:assert/strict";
import { computeAudienceTaskNonce, evaluateErc8183TriadAndMutualPoT } from "../src/mpot_triad.mjs";

const ATTESTER = "0x1111111111111111111111111111111111111111";
const ORIGIN_A = "https://x402.merchant-alpha.world";
const ORIGIN_B = "https://x402.merchant-beta.world";
const RAW_NONCE = "epoch21_job_0001";
const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";

function makeBase() {
  return {
    clientAtt: {
      wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1",
      clusterId: "c_client",
      delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 5970,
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
}

// 1. Valid independent 3-seat triad passes
const r1 = evaluateErc8183TriadAndMutualPoT(makeBase());
assert.equal(r1.ok, true);
assert.equal(r1.vetoCode, "NONE");

// 2. Cold F=12.0 (1200 bp) client requires exact 100% pre-funded margin ($0 reset arbitrage)
const cold = makeBase();
cold.clientAtt.verifiedFloorBp = 1200;
const r2 = evaluateErc8183TriadAndMutualPoT(cold);
assert.equal(r2.ok, true);
assert.equal(r2.requiredClientMarginMicros, "100000000");

// 3. Zero-address signer rejected
const z = makeBase();
z.recoveredSigners = ["0x0000000000000000000000000000000000000000"];
assert.equal(evaluateErc8183TriadAndMutualPoT(z).vetoCode, "ERR_ZERO_SIGNER");

// 4. Master Deployer Wallet rejected
const m = makeBase();
m.recoveredSigners = ["0x881D8EF5174CC57393120a9B798462F96d107975"];
assert.equal(evaluateErc8183TriadAndMutualPoT(m).vetoCode, "ERR_MASTER_WALLET");

// 5. Cross-merchant stateless replay rejected (ERR_AUDIENCE_MISMATCH)
const replay = makeBase();
replay.expectedProviderOrigin = ORIGIN_B;
assert.equal(evaluateErc8183TriadAndMutualPoT(replay).vetoCode, "ERR_AUDIENCE_MISMATCH");

// 6. Collusive 3-seat ring rejected
const ring = makeBase();
ring.evaluatorAtt.clusterId = "c_client";
assert.equal(evaluateErc8183TriadAndMutualPoT(ring).vetoCode, "ERR_COLLUSIVE_SPONSOR_RING");

// 7. Sub-Paradiso (<6000 bp) Evaluator rejected
const lowEval = makeBase();
lowEval.evaluatorAtt.verifiedFloorBp = 5999;
assert.equal(evaluateErc8183TriadAndMutualPoT(lowEval).vetoCode, "ERR_EVALUATOR_BELOW_PARADISO_6000BP");

// 8. CTSLP slice overflow rejected
const over = makeBase();
over.jobUsdcMicros = "200000000";
assert.equal(evaluateErc8183TriadAndMutualPoT(over).vetoCode, "ERR_SLICE_EXCEEDED");

console.log("PASS: 8/8 Mutual PoT (mPoT) and ERC-8183 Triad Cryptographic Gauntlet vectors verified!");