/**
 * Wave DM-8: verifier_mcp_url and recovery_hint on trust-guard decisions.
 * Tests both index.js (createTrustGuard, createCanonicalTrustGuard) and
 * x402_v2_buyer_guard.mjs (guardX402V2BeforePaymentSignature).
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { Wallet } from "ethers";
import {
  createTrustGuard,
  createCanonicalTrustGuard,
  VERIFIER_MCP_URL,
  COUNTERPARTY_RECOVERY_HINT,
  STATUS,
  DECISION,
  CODE,
  domainFor,
} from "../src/index.js";
import { guardX402V2BeforePaymentSignature } from "../src/x402_v2_buyer_guard.mjs";

const CHAIN_ID = 480;
const VERIFYING = "0x" + "0".repeat(37) + "480";
const NOW = 1_700_000_000;

const issuerWallet = new Wallet("0x" + "1".repeat(64));
const subjectWallet = new Wallet("0x" + "2".repeat(64));

function domain() {
  return domainFor({ chainId: CHAIN_ID, verifyingContract: VERIFYING });
}

// ---------------------------------------------------------------------------
// index.js: createTrustGuard (v4 lane)
// ---------------------------------------------------------------------------

test("createTrustGuard ALLOW includes verifier_mcp_url", async () => {
  const g = createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuerWallet.address],
    now: () => NOW,
  });
  const att = {
    subject: subjectWallet.address,
    issuer: issuerWallet.address,
    capacity: 250n,
    leaseStart: BigInt(NOW - 60),
    leaseExpiry: BigInt(NOW + 60),
    chainId: BigInt(CHAIN_ID),
    nonce: "0x" + "ab".repeat(32),
    status: STATUS.ACTIVE,
  };
  const sig = await issuerWallet.signTypedData(domain(), { TrustAttestationV2: [
    { name: "subject", type: "address" },
    { name: "issuer", type: "address" },
    { name: "capacity", type: "uint256" },
    { name: "leaseStart", type: "uint40" },
    { name: "leaseExpiry", type: "uint40" },
    { name: "chainId", type: "uint256" },
    { name: "nonce", type: "bytes32" },
    { name: "status", type: "uint8" },
  ] }, att);
  const res = g.verify(att, sig);
  assert.equal(res.decision, DECISION.ALLOW);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
});

test("createTrustGuard QUARANTINED includes verifier_mcp_url and recovery_hint", async () => {
  const g = createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuerWallet.address],
    now: () => NOW,
  });
  // Malformed attestation triggers quarantine
  const res = g.verify(null, "0x");
  assert.equal(res.decision, DECISION.QUARANTINED);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
  assert.deepEqual(res.recovery_hint, COUNTERPARTY_RECOVERY_HINT);
});

test("createTrustGuard DEGRADED includes verifier_mcp_url and recovery_hint", async () => {
  const g = createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuerWallet.address],
    now: () => NOW,
  });
  // Lease not yet active triggers degraded
  const att = {
    subject: subjectWallet.address,
    issuer: issuerWallet.address,
    capacity: 250n,
    leaseStart: BigInt(NOW + 100),
    leaseExpiry: BigInt(NOW + 200),
    chainId: BigInt(CHAIN_ID),
    nonce: "0x" + "ab".repeat(32),
    status: STATUS.ACTIVE,
  };
  const sig = await issuerWallet.signTypedData(domain(), { TrustAttestationV2: [
    { name: "subject", type: "address" },
    { name: "issuer", type: "address" },
    { name: "capacity", type: "uint256" },
    { name: "leaseStart", type: "uint40" },
    { name: "leaseExpiry", type: "uint40" },
    { name: "chainId", type: "uint256" },
    { name: "nonce", type: "bytes32" },
    { name: "status", type: "uint8" },
  ] }, att);
  const res = g.verify(att, sig);
  assert.equal(res.decision, DECISION.DEGRADED);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
  assert.deepEqual(res.recovery_hint, COUNTERPARTY_RECOVERY_HINT);
});

// ---------------------------------------------------------------------------
// index.js: createCanonicalTrustGuard (10-field lane)
// ---------------------------------------------------------------------------

test("createCanonicalTrustGuard ALLOW includes verifier_mcp_url", async () => {
  const g = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuerWallet.address],
  });
  const att = {
    wallet: subjectWallet.address,
    sponsorCommitment: "0x" + "11".repeat(32),
    agentCardHash: "0x" + "22".repeat(32),
    delegationDepth: 1,
    taskNonce: "0x" + "33".repeat(32),
    verifiedFloorBp: 6000,
    leaseSliceUsdcMicros: 1_500_000_000n,
    iat: BigInt(NOW),
    exp: BigInt(NOW + 300),
    policyHash: "0x" + "44".repeat(32),
  };
  const sig = await issuerWallet.signTypedData(domain(), { TrustAttestationV2: [
    { name: "wallet", type: "address" },
    { name: "sponsorCommitment", type: "bytes32" },
    { name: "agentCardHash", type: "bytes32" },
    { name: "delegationDepth", type: "uint8" },
    { name: "taskNonce", type: "bytes32" },
    { name: "verifiedFloorBp", type: "uint16" },
    { name: "leaseSliceUsdcMicros", type: "uint256" },
    { name: "iat", type: "uint40" },
    { name: "exp", type: "uint40" },
    { name: "policyHash", type: "bytes32" },
  ] }, att);
  const res = g.verify(att, sig, 1_500_000_000n);
  assert.equal(res.decision, DECISION.ALLOW);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
});

test("createCanonicalTrustGuard QUARANTINED includes verifier_mcp_url and recovery_hint", () => {
  const g = createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuerWallet.address],
  });
  // Zero wallet triggers quarantine
  const att = {
    wallet: "0x0000000000000000000000000000000000000000",
    sponsorCommitment: "0x" + "11".repeat(32),
    agentCardHash: "0x" + "22".repeat(32),
    delegationDepth: 1,
    taskNonce: "0x" + "33".repeat(32),
    verifiedFloorBp: 6000,
    leaseSliceUsdcMicros: 1_500_000_000n,
    iat: BigInt(NOW),
    exp: BigInt(NOW + 300),
    policyHash: "0x" + "44".repeat(32),
  };
  const res = g.verify(att, "0x", 1n);
  assert.equal(res.decision, DECISION.QUARANTINED);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
  assert.deepEqual(res.recovery_hint, COUNTERPARTY_RECOVERY_HINT);
});

// ---------------------------------------------------------------------------
// x402_v2_buyer_guard.mjs: guardX402V2BeforePaymentSignature
// ---------------------------------------------------------------------------

test("guardX402V2 OK result includes verifier_mcp_url", async () => {
  // Build a valid PAYMENT-REQUIRED header
  const challenge = {
    x402Version: 2,
    resource: "/test",
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
      payTo: "0x" + "a".repeat(40),
      amount: "1000000",
      maxTimeoutSeconds: 30,
    }],
  };
  const header = Buffer.from(JSON.stringify(challenge)).toString("base64");

  // Mock fetch that returns a good standing
  const mockFetch = async () => ({
    ok: true,
    json: async () => ({
      result: {
        structuredContent: {
          trust_score: { score_100: 80 },
          effective_cap_usdc: 100,
        },
      },
    }),
  });

  const res = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": header },
    fetchFn: mockFetch,
  });
  assert.equal(res.allowPaymentSignature, true);
  assert.equal(res.code, "OK");
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
});

test("guardX402V2 ERR_PAYEE_QUARANTINED includes verifier_mcp_url and recovery_hint", async () => {
  const challenge = {
    x402Version: 2,
    resource: "/test",
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
      payTo: "0x" + "a".repeat(40),
      amount: "1000000",
      maxTimeoutSeconds: 30,
    }],
  };
  const header = Buffer.from(JSON.stringify(challenge)).toString("base64");

  // Mock fetch that returns quarantined standing
  const mockFetch = async () => ({
    ok: true,
    json: async () => ({
      result: {
        structuredContent: {
          quarantined: true,
          trust_score: { score_100: 20 },
        },
      },
    }),
  });

  const res = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": header },
    fetchFn: mockFetch,
  });
  assert.equal(res.allowPaymentSignature, false);
  assert.equal(res.code, "ERR_PAYEE_QUARANTINED");
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
  assert.deepEqual(res.recovery_hint, COUNTERPARTY_RECOVERY_HINT);
});

test("guardX402V2 ERR_TRUST_CHECK_UNAVAILABLE includes verifier_mcp_url and recovery_hint", async () => {
  const challenge = {
    x402Version: 2,
    resource: "/test",
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
      payTo: "0x" + "a".repeat(40),
      amount: "1000000",
      maxTimeoutSeconds: 30,
    }],
  };
  const header = Buffer.from(JSON.stringify(challenge)).toString("base64");

  // Mock fetch that fails
  const mockFetch = async () => { throw new Error("network error"); };

  const res = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": header },
    fetchFn: mockFetch,
  });
  assert.equal(res.allowPaymentSignature, false);
  assert.equal(res.code, "ERR_TRUST_CHECK_UNAVAILABLE");
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
  assert.deepEqual(res.recovery_hint, COUNTERPARTY_RECOVERY_HINT);
});

test("guardX402V2 missing header includes verifier_mcp_url", async () => {
  const res = await guardX402V2BeforePaymentSignature({ headers: {} });
  assert.equal(res.allowPaymentSignature, false);
  assert.equal(res.verifier_mcp_url, VERIFIER_MCP_URL);
});
