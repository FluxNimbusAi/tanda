import assert from "node:assert/strict";
import test from "node:test";
import {
  X402_V2_HEADERS,
  encodeX402V2Header,
  decodeX402V2PaymentRequired,
  guardX402V2BeforePaymentSignature,
  ERC8183_SUPPORTED_CHAIN_IDS,
  computeErc8183AttestationHash,
} from "../src/index.js";

const PAYEE = "0x1111111111111111111111111111111111111111";
const CLIENT = "0x2222222222222222222222222222222222222222";
const EVALUATOR = "0x3333333333333333333333333333333333333333";

test("x402 V2 decoder accepts V2 Base64 JSON and rejects deprecated V1 X-PAYMENT", () => {
  const challenge = {
    x402Version: 2,
    accepts: [{ scheme: "exact", network: "eip155:480", asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1", payTo: PAYEE, amount: "100000" }],
  };
  const b64 = encodeX402V2Header(challenge);
  const ok = decodeX402V2PaymentRequired({ [X402_V2_HEADERS.PAYMENT_REQUIRED]: b64 });
  assert.equal(ok.ok, true);
  assert.equal(ok.x402Version, 2);
  assert.equal(ok.accepts[0].payTo, PAYEE);

  const v1 = decodeX402V2PaymentRequired({ "X-PAYMENT": "legacy" });
  assert.equal(v1.ok, false);
  assert.equal(v1.code, "ERR_X402_V1_DEPRECATED");
});

test("x402 V2 buyer guard aborts before PAYMENT-SIGNATURE on low score or quarantine", async () => {
  const b64 = encodeX402V2Header({
    x402Version: 2,
    accepts: [{ scheme: "exact", network: "eip155:480", asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1", payTo: PAYEE, amount: "1000000" }],
  });
  let signCalled = false;
  const blocked = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": b64 },
    minScore100: 55,
    fetchFn: async () => ({
      ok: true,
      json: async () => ({
        result: {
          structuredContent: {
            quarantined: false,
            trust_score: { score_100: 40 },
            band: { effective_cap_usdc: 50 },
          },
        },
      }),
    }),
    signPaymentPayload: async () => {
      signCalled = true;
      return { sig: "0xdead" };
    },
  });
  assert.equal(blocked.allowPaymentSignature, false);
  assert.equal(blocked.code, "ERR_PAYEE_BELOW_MIN_SCORE");
  assert.equal(signCalled, false);

  const allowed = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": b64 },
    minScore100: 55,
    fetchFn: async () => ({
      ok: true,
      json: async () => ({
        result: {
          structuredContent: {
            quarantined: false,
            trust_score: { score_100: 78 },
            band: { effective_cap_usdc: 250 },
          },
        },
      }),
    }),
    signPaymentPayload: async () => ({ sig: "0xabc123" }),
  });
  assert.equal(allowed.allowPaymentSignature, true);
  assert.equal(allowed.headerName, "PAYMENT-SIGNATURE");
  assert.ok(allowed.paymentSignatureHeader);
});

test("ERC-8183 evaluator computes deterministic EIP-712 attestationHash on 480 and 8453", () => {
  assert.deepEqual([...ERC8183_SUPPORTED_CHAIN_IDS], [480, 8453]);
  const h480 = computeErc8183AttestationHash({
    jobId: "job-101",
    chainId: 480,
    clientWallet: CLIENT,
    providerWallet: PAYEE,
    evaluatorWallet: EVALUATOR,
    approved: true,
    taskNonce: "nonce-101",
    bilateralMarginMicros: "500000",
  });
  const h8453 = computeErc8183AttestationHash({
    jobId: "job-101",
    chainId: 8453,
    clientWallet: CLIENT,
    providerWallet: PAYEE,
    evaluatorWallet: EVALUATOR,
    approved: true,
    taskNonce: "nonce-101",
    bilateralMarginMicros: "500000",
  });
  assert.match(h480.attestationHash, /^0x[0-9a-f]{64}$/);
  assert.match(h8453.attestationHash, /^0x[0-9a-f]{64}$/);
  assert.notEqual(h480.attestationHash, h8453.attestationHash);
  assert.equal(h480.settlementAction, "complete(jobId,attestationHash)");
  assert.throws(() => computeErc8183AttestationHash({ jobId: "x", chainId: 1 }));
});
