import { test } from "node:test";
import assert from "node:assert/strict";
import {
  computeAudienceTaskNonce,
  verifyAudienceNonce,
  AUDIENCE_NONCE_PREFIX,
  ERR_AUDIENCE_MISMATCH,
  ATTESTATION_TYPES,
} from "../src/index.js";

test("audience nonce is deterministic canonical 0x bytes32", () => {
  const a = computeAudienceTaskNonce("merchant-00", "0xraw");
  const b = computeAudienceTaskNonce("merchant-00", "0xraw");
  assert.equal(a, b);
  assert.match(a, /^0x[0-9a-f]{64}$/);
});

test("prefix is canonical TANDAHBS_AUD_V1 and audiences separate", () => {
  assert.equal(AUDIENCE_NONCE_PREFIX, "TANDAHBS_AUD_V1");
  const a = computeAudienceTaskNonce("merchant-00", "0xraw");
  const b = computeAudienceTaskNonce("merchant-01", "0xraw");
  assert.notEqual(a, b);
});

test("one $1,500 lease replays only at merchant 0", () => {
  const merchants = Array.from(
    { length: 20 },
    (_, i) => `merchant-${String(i).padStart(2, "0")}`,
  );
  const raw = "0x" + "cd".repeat(32);
  const signed = computeAudienceTaskNonce(merchants[0], raw);
  let paidMicros = 0;
  for (const m of merchants) {
    const v = verifyAudienceNonce(m, raw, signed);
    if (v.ok) {
      paidMicros += 1_500_000_000;
    } else {
      assert.equal(v.code, ERR_AUDIENCE_MISMATCH);
    }
  }
  assert.equal(paidMicros, 1_500_000_000);
});

test("zero EIP-712 struct churn: v4 struct untouched", () => {
  assert.deepEqual(
    ATTESTATION_TYPES.TrustAttestationV2.map((f) => f.name),
    [
      "subject",
      "issuer",
      "capacity",
      "leaseStart",
      "leaseExpiry",
      "chainId",
      "nonce",
      "status",
    ],
  );
});

test("invalid inputs fail closed", () => {
  assert.throws(() => computeAudienceTaskNonce("", "0xraw"), TypeError);
  assert.throws(() => computeAudienceTaskNonce("m", ""), TypeError);
});