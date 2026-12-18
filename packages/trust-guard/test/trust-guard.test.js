import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Wallet } from "ethers";
import {
  createTrustGuard,
  prePaymentMiddleware,
  domainFor,
  ATTESTATION_TYPES,
  STATUS,
  DECISION,
  CODE,
  DEGRADED_CODES,
  QUARANTINED_CODES,
} from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = path.resolve(__dirname, "..");

const CHAIN_ID = 480;
const VERIFYING = "0x" + "0".repeat(37) + "480";
const NOW = 1_700_000_000;

const issuer = new Wallet("0x1111111111111111111111111111111111111111111111111111111111111111");
const outsider = new Wallet("0x2222222222222222222222222222222222222222222222222222222222222222");
const subject = new Wallet("0x3333333333333333333333333333333333333333333333333333333333333333");

function baseAttestation(overrides = {}) {
  return {
    subject: subject.address,
    issuer: issuer.address,
    capacity: 250n,
    leaseStart: BigInt(NOW - 3600),
    leaseExpiry: BigInt(NOW + 3600),
    chainId: BigInt(CHAIN_ID),
    nonce: "0x" + "ab".repeat(32),
    status: STATUS.ACTIVE,
    ...overrides,
  };
}

function domain() {
  return domainFor({ chainId: CHAIN_ID, verifyingContract: VERIFYING });
}

async function sign(att) {
  return issuer.signTypedData(domain(), ATTESTATION_TYPES, att);
}

function guard(overrides = {}) {
  return createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuer.address],
    now: () => NOW,
    ...overrides,
  });
}

test("domain is TrustAttestationV2 / version 4", () => {
  const d = domain();
  assert.equal(d.name, "TrustAttestationV2");
  assert.equal(d.version, "4");
  assert.equal(Number(d.chainId), CHAIN_ID);
  assert.equal(d.verifyingContract, VERIFYING);
});

test("ALLOW: valid active lease from allowlisted issuer", async () => {
  const att = baseAttestation();
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.ALLOW);
  assert.equal(r.code, CODE.LEASE_ACTIVE);
  assert.equal(r.recoverable, false);
});

test("DEGRADED: expired lease is recoverable, not quarantined", async () => {
  const att = baseAttestation({
    leaseStart: BigInt(NOW - 7200),
    leaseExpiry: BigInt(NOW - 3600),
  });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.DEGRADED);
  assert.equal(r.code, CODE.LEASE_EXPIRED);
  assert.equal(r.recoverable, true);
});

test("DEGRADED: not-yet-active lease", async () => {
  const att = baseAttestation({
    leaseStart: BigInt(NOW + 3600),
    leaseExpiry: BigInt(NOW + 7200),
  });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.DEGRADED);
  assert.equal(r.code, CODE.LEASE_NOT_YET_ACTIVE);
  assert.equal(r.recoverable, true);
});

test("DEGRADED: issuer-declared DEGRADED status", async () => {
  const att = baseAttestation({ status: STATUS.DEGRADED });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.DEGRADED);
  assert.equal(r.code, CODE.ISSUER_STATUS_DEGRADED);
  assert.equal(r.recoverable, true);
});

test("QUARANTINED: issuer-declared QUARANTINED status is terminal", async () => {
  const att = baseAttestation({ status: STATUS.QUARANTINED });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ATTESTATION_QUARANTINED);
  assert.equal(r.recoverable, false);
});

test("QUARANTINED: signature from non-allowlisted issuer", async () => {
  const att = baseAttestation({ issuer: outsider.address });
  const sig = await outsider.signTypedData(domain(), ATTESTATION_TYPES, att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ISSUER_NOT_TRUSTED);
});

test("QUARANTINED: recovered signer != attestation.issuer", async () => {
  const att = baseAttestation({ issuer: subject.address });
  const sig = await sign(att); // signed by issuer key, claims subject as issuer
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ISSUER_MISMATCH);
});

test("QUARANTINED: garbage signature", async () => {
  const att = baseAttestation();
  const r = guard().verify(att, "0xdeadbeef");
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.SIGNATURE_INVALID);
});

test("QUARANTINED: malformed payload (zero capacity)", async () => {
  const att = baseAttestation({ capacity: 0n });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ATTESTATION_MALFORMED);
});

test("QUARANTINED: chain binding mismatch", async () => {
  const att = baseAttestation({ chainId: 1n });
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.CHAIN_MISMATCH);
});

test("band separation: DEGRADED and QUARANTINED code sets are disjoint", () => {
  const d = new Set(DEGRADED_CODES);
  const q = new Set(QUARANTINED_CODES);
  for (const code of d) assert.equal(q.has(code), false, `${code} must not be in both bands`);
  assert.ok(DEGRADED_CODES.every((c) => Object.values(CODE).includes(c)));
  assert.ok(QUARANTINED_CODES.every((c) => Object.values(CODE).includes(c)));
  // every non-ALLOW code belongs to exactly one band
  const all = new Set([...DEGRADED_CODES, ...QUARANTINED_CODES, CODE.LEASE_ACTIVE]);
  assert.equal(all.size, Object.values(CODE).length);
});

test("middleware: ALLOW delegates, QUARANTINED blocks with 403, DEGRADED holds with 409", async () => {
  const mw = prePaymentMiddleware({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuer.address],
    now: () => NOW,
  });

  // ALLOW
  let called = false;
  const good = baseAttestation();
  const resAllow = await mw(
    { attestation: good, signature: await sign(good) },
    async () => {
      called = true;
      return { status: 200, body: { paid: true } };
    },
  );
  assert.equal(called, true);
  assert.equal(resAllow.status, 200);

  // QUARANTINED — next must NOT run
  let quarantineRan = false;
  const bad = baseAttestation({ status: STATUS.QUARANTINED });
  const resQ = await mw(
    { attestation: bad, signature: await sign(bad) },
    async () => {
      quarantineRan = true;
    },
  );
  assert.equal(quarantineRan, false);
  assert.equal(resQ.status, 403);
  assert.equal(resQ.body.decision, DECISION.QUARANTINED);
  assert.equal(resQ.recoverable, false);

  // DEGRADED — next must NOT run
  let degradedRan = false;
  const exp = baseAttestation({
    leaseStart: BigInt(NOW - 7200),
    leaseExpiry: BigInt(NOW - 3600),
  });
  const resD = await mw(
    { attestation: exp, signature: await sign(exp) },
    async () => {
      degradedRan = true;
    },
  );
  assert.equal(degradedRan, false);
  assert.equal(resD.status, 409);
  assert.equal(resD.body.decision, DECISION.DEGRADED);
  assert.equal(resD.recoverable, true);

  // missing payload
  const resMissing = await mw({}, async () => {
    throw new Error("must not reach payment path");
  });
  assert.equal(resMissing.status, 403);
  assert.equal(resMissing.body.code, CODE.ATTESTATION_MALFORMED);
});

test("zero-internals guard: no scoring internals anywhere in src/", () => {
  const srcDir = path.join(PKG_ROOT, "src");
  const files = readdirSync(srcDir);
  assert.ok(files.length > 0, "src/ must not be empty");
  for (const f of files) {
    const text = readFileSync(path.join(srcDir, f), "utf8");
    assert.equal(
      /\b(enclave|spline)\b/i.test(text),
      false,
      `src/${f} must not reference enclave or spline internals`,
    );
  }
});
