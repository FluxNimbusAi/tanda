/**
 * Mocked-HTTP tests for the live check CLI path. Zero network: every fetch
 * is a local stub, so CI never flakes on the live bureau.
 */
import test from "node:test";
import assert from "node:assert/strict";
import { Wallet } from "ethers";
import {
  runLiveCheck,
  verifyEnvelope,
  marginFromEnvelope,
  isWalletLike,
  DEFAULT_MCP_URL,
  DEMO_WALLET,
} from "../src/live_check.mjs";
import { computeActuarialMargin } from "../src/index.js";

const signer = Wallet.createRandom();

const V3_TYPES = {
  TrustAttestation: [
    { name: "subject", type: "address" },
    { name: "chainMask", type: "uint256" },
    { name: "headBlockRoot", type: "bytes32" },
    { name: "score100", type: "uint8" },
    { name: "confidenceBp", type: "uint16" },
    { name: "bandId", type: "string" },
    { name: "cautionBitmap", type: "uint32" },
    { name: "issuedAt", type: "uint64" },
    { name: "expiresAt", type: "uint64" },
  ],
};
const V3_DOMAIN = { name: "TandaHBS Trust Oracle", version: "3.0", chainId: 480 };

function v3Message() {
  return {
    subject: "0x1111111111111111111111111111111111111111",
    chainMask: 63,
    headBlockRoot: "0x" + "ab".repeat(32),
    score100: 72,
    confidenceBp: 9000,
    bandId: "B3",
    cautionBitmap: 0,
    issuedAt: 1766000000,
    expiresAt: 1766003600,
  };
}

function makeMockFetch(structuredContent, { ctype = "application/json" } = {}) {
  const calls = [];
  const fn = async (url, init) => {
    const payload = JSON.parse(init.body);
    calls.push(payload.method);
    if (payload.method === "notifications/initialized") {
      return {
        ok: true,
        status: 202,
        headers: { get: () => null },
        text: async () => "",
      };
    }
    let result;
    if (payload.method === "initialize") {
      result = {
        protocolVersion: "2025-03-26",
        capabilities: { tools: {} },
        serverInfo: { name: "mock-bureau", version: "0.0.0" },
      };
    } else if (payload.method === "tools/call") {
      result = { content: [{ type: "text", text: "mock" }], structuredContent };
    } else {
      result = { error: { message: "unsupported method in mock" } };
    }
    const body = JSON.stringify({ jsonrpc: "2.0", id: payload.id ?? 0, result });
    const text = ctype.includes("event-stream")
      ? `event: message\ndata: ${body}\n\n`
      : body;
    return {
      ok: true,
      status: 200,
      headers: { get: (h) => (h.toLowerCase() === "content-type" ? ctype : null) },
      text: async () => text,
    };
  };
  return { fn, calls };
}

test("happy path: v3 attestation envelope verifies and reports band", async () => {
  const message = v3Message();
  const signature = await signer.signTypedData(V3_DOMAIN, V3_TYPES, message);
  const structuredContent = {
    preview_band: "B3",
    trust_score: { score_100: 72 },
    trust_attestation: {
      schema: "tandahbs-eip712-attestation/v3",
      typed_data: {
        types: V3_TYPES,
        primaryType: "TrustAttestation",
        domain: V3_DOMAIN,
        message,
      },
      digest_sha256: "ab".repeat(32),
      signature,
    },
  };
  const { fn, calls } = makeMockFetch(structuredContent);
  const res = await runLiveCheck({
    wallet: DEMO_WALLET,
    mcpUrl: DEFAULT_MCP_URL,
    fetchImpl: fn,
  });
  assert.deepEqual(calls, ["initialize", "notifications/initialized", "tools/call"]);
  assert.equal(res.ok, true);
  assert.equal(res.wallet, DEMO_WALLET);
  assert.equal(res.standing_band, "B3");
  assert.equal(res.envelope.shape_ok, true);
  assert.equal(res.envelope.digest_sha256, "ab".repeat(32));
  assert.equal(res.envelope.signature_present, true);
  assert.equal(res.envelope.signature_verified, true);
  assert.equal(res.envelope.recovered_signer.toLowerCase(), signer.address.toLowerCase());
  assert.equal(res.envelope.lease_slice_usdc_micros, null);
  assert.equal(res.actuarial_margin_micros, null);
  assert.equal(typeof res.verification_ms, "number");
});

test("SSE transport frames parse identically to JSON transport", async () => {
  const message = v3Message();
  const signature = await signer.signTypedData(V3_DOMAIN, V3_TYPES, message);
  const structuredContent = {
    preview_band: "B2",
    trust_attestation: {
      schema: "tandahbs-eip712-attestation/v3",
      typed_data: {
        types: V3_TYPES,
        primaryType: "TrustAttestation",
        domain: V3_DOMAIN,
        message,
      },
      digest_sha256: "cd".repeat(32),
      signature,
    },
  };
  const { fn } = makeMockFetch(structuredContent, {
    ctype: "text/event-stream",
  });
  const res = await runLiveCheck({ wallet: DEMO_WALLET, fetchImpl: fn });
  assert.equal(res.envelope.shape_ok, true);
  assert.equal(res.envelope.signature_verified, true);
  assert.equal(res.standing_band, "B2");
});

test("canonical V2 lane fields surface slice, policy hash, and margin bound", async () => {
  const structuredContent = {
    preview_band: "B4",
    trust_attestation: {
      schema: "tandahbs-eip712-attestation/v3",
      typed_data: {
        types: V3_TYPES,
        primaryType: "TrustAttestation",
        domain: V3_DOMAIN,
        message: {
          ...v3Message(),
          wallet: DEMO_WALLET,
          sponsorCommitment: "0x" + "11".repeat(32),
          agentCardHash: "0x" + "22".repeat(32),
          delegationDepth: 1,
          taskNonce: "0x" + "33".repeat(32),
          verifiedFloorBp: 1200,
          leaseSliceUsdcMicros: "1500000",
          iat: 1766000000,
          exp: 1766003600,
          policyHash: "0x" + "44".repeat(32),
        },
      },
      digest_sha256: "ef".repeat(32),
    },
  };
  const { fn } = makeMockFetch(structuredContent);
  const res = await runLiveCheck({ wallet: DEMO_WALLET, fetchImpl: fn });
  assert.equal(res.lease_slice_usdc_micros, "1500000");
  assert.equal(res.policy_hash, "0x" + "44".repeat(32));
  assert.equal(
    res.actuarial_margin_micros,
    computeActuarialMargin(1200, 1500000, 1500000)
  );
  assert.equal(res.envelope.shape_ok, true);
});

test("envelope without signature reports present=false and stays shape-checked", () => {
  const envelope = verifyEnvelope({
    schema: "tandahbs-eip712-attestation/v3",
    typed_data: {
      types: V3_TYPES,
      primaryType: "TrustAttestation",
      domain: V3_DOMAIN,
      message: v3Message(),
    },
    digest_sha256: "ab".repeat(32),
  });
  assert.equal(envelope.signature_present, false);
  assert.equal(envelope.signature_verified, null);
  assert.equal(envelope.shape_ok, true);
});

test("missing or malformed envelopes are reported honestly", () => {
  const none = verifyEnvelope(null);
  assert.equal(none.envelope_type, "none");
  assert.equal(none.shape_ok, false);
  assert.equal(none.notes.length > 0, true);
  const junk = verifyEnvelope({ schema: "weird/v9", typed_data: null });
  assert.equal(junk.shape_ok, false);
});

test("marginFromEnvelope returns null when fields are absent", () => {
  const envelope = verifyEnvelope(null);
  assert.equal(marginFromEnvelope(envelope), null);
});

test("invalid wallet addresses are rejected before any network call", async () => {
  for (const bad of ["", "not-a-wallet", "0x1234", "@harry", null, undefined]) {
    await assert.rejects(
      () => runLiveCheck({ wallet: bad, fetchImpl: async () => { throw new Error("no network"); } }),
      /42-char 0x address/
    );
  }
});

test("transport failures surface as clean errors", async () => {
  await assert.rejects(
    () =>
      runLiveCheck({
        wallet: DEMO_WALLET,
        fetchImpl: async () => {
          throw new Error("boom: network down");
        },
      }),
    /boom: network down/
  );
});

test("JSON-RPC error responses surface as clean errors", async () => {
  const fn = async () => ({
    ok: true,
    status: 200,
    headers: { get: (h) => (h.toLowerCase() === "content-type" ? "application/json" : null) },
    text: async () =>
      JSON.stringify({ jsonrpc: "2.0", id: 2, error: { message: "tool not found" } }),
  });
  await assert.rejects(
    () => runLiveCheck({ wallet: DEMO_WALLET, fetchImpl: fn }),
    /tool not found/
  );
});

test("result is JSON-serializable for the --json flag", async () => {
  const message = v3Message();
  const signature = await signer.signTypedData(V3_DOMAIN, V3_TYPES, message);
  const { fn } = makeMockFetch({
    preview_band: "B3",
    trust_attestation: {
      schema: "tandahbs-eip712-attestation/v3",
      typed_data: {
        types: V3_TYPES,
        primaryType: "TrustAttestation",
        domain: V3_DOMAIN,
        message,
      },
      digest_sha256: "ab".repeat(32),
      signature,
    },
  });
  const res = await runLiveCheck({ wallet: DEMO_WALLET, fetchImpl: fn });
  const round = JSON.parse(JSON.stringify(res));
  assert.equal(round.envelope.shape_ok, true);
  assert.equal(round.standing_band, "B3");
});

test("helpers: isWalletLike and demo wallet constant", () => {
  assert.equal(isWalletLike(DEMO_WALLET), true);
  assert.equal(isWalletLike("0x7C3E9A1B4F2D8065E1A4C93B72D08F56A3E19C4B"), true);
  assert.equal(isWalletLike("0xshort"), false);
  assert.equal(isWalletLike("@harry"), false);
  assert.equal(isWalletLike(42), false);
});
