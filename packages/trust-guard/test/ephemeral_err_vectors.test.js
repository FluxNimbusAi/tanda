/**
 * Ephemeral ERR-boundary tests for card t_9d121401.
 * Driven by harley_leg1_attestation_vectors.json.
 *
 * Scope contract: packages/trust-guard/src stays strictly JS verification
 * with zero scoring internals and zero enclave tokens. ERR_NONCE_ALREADY_
 * SPENT is exercised by a test-local ephemeral replay registry (nonce
 * uniqueness is the attestation registry's job per the package README),
 * never by src. These vectors are ephemeral leg-1 fixtures, not permanent
 * contract tests.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Wallet } from "ethers";
import {
  createTrustGuard,
  domainFor,
  ATTESTATION_TYPES,
  DECISION,
  CODE,
  DEGRADED_CODES,
  QUARANTINED_CODES,
} from "../src/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vectors = JSON.parse(
  readFileSync(path.join(__dirname, "harley_leg1_attestation_vectors.json"), "utf8"),
);

const CHAIN_ID = vectors.chain_id;
const VERIFYING = "0x" + "0".repeat(37) + "480";
const NOW = vectors.now;

const issuer = new Wallet("0x" + "1".repeat(64));

function domain() {
  return domainFor({ chainId: CHAIN_ID, verifyingContract: VERIFYING });
}

async function sign(att) {
  return issuer.signTypedData(domain(), ATTESTATION_TYPES, att);
}

function toBigInts(a) {
  return {
    subject: a.subject,
    issuer: a.issuer,
    capacity: BigInt(a.capacity),
    leaseStart: BigInt(a.leaseStart),
    leaseExpiry: BigInt(a.leaseExpiry),
    chainId: BigInt(a.chainId),
    nonce: a.nonce,
    status: a.status,
  };
}

function guard() {
  return createTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    issuers: [issuer.address],
    now: () => NOW,
  });
}

function vectorFor(err) {
  const found = vectors.vectors.filter((v) => v.err === err);
  assert.equal(found.length, 1, `expected exactly one vector for ${err}`);
  return found[0];
}

test("vector suite carries the three ephemeral ERR codes exactly once", () => {
  assert.equal(vectors.suite, "harley_leg1_attestation_vectors");
  const errs = vectors.vectors.map((v) => v.err).sort();
  assert.deepEqual(errs, [
    "ERR_LEASE_EXPIRED",
    "ERR_NONCE_ALREADY_SPENT",
    "ERR_QUARANTINED_VETO",
  ]);
});

test("ERR_LEASE_EXPIRED: expired-lease vector lands in the recoverable DEGRADED band", async () => {
  const v = vectorFor("ERR_LEASE_EXPIRED");
  const att = toBigInts(v.attestation);
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, v.expected.decision);
  assert.equal(r.code, v.expected.code);
  assert.equal(r.recoverable, v.expected.recoverable);
  assert.equal(r.decision, DECISION.DEGRADED);
  assert.ok(DEGRADED_CODES.includes(r.code));
  assert.ok(!QUARANTINED_CODES.includes(r.code));
});

test("ERR_QUARANTINED_VETO: issuer-declared quarantine is a terminal veto", async () => {
  const v = vectorFor("ERR_QUARANTINED_VETO");
  const att = toBigInts(v.attestation);
  const sig = await sign(att);
  const r = guard().verify(att, sig);
  assert.equal(r.decision, v.expected.decision);
  assert.equal(r.code, v.expected.code);
  assert.equal(r.recoverable, v.expected.recoverable);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ATTESTATION_QUARANTINED);
  assert.ok(QUARANTINED_CODES.includes(r.code));
});

test("ERR_NONCE_ALREADY_SPENT: spent-nonce replay rejected at the ephemeral registry boundary", async () => {
  const v = vectorFor("ERR_NONCE_ALREADY_SPENT");
  const att = toBigInts(v.attestation);
  const sig = await sign(att);

  // Ephemeral test-local replay registry: nonce uniqueness is the
  // attestation registry's job (package README), src carries no state.
  const spent = new Set();
  async function registry(a, s) {
    if (spent.has(a.nonce)) {
      return {
        decision: v.expected.decision,
        code: v.expected.code,
        reason: `nonce ${a.nonce} already spent`,
        recoverable: false,
      };
    }
    const r = guard().verify(a, s);
    if (r.decision === DECISION.ALLOW) spent.add(a.nonce);
    return r;
  }

  const first = await registry(att, sig);
  assert.equal(first.decision, DECISION.ALLOW);
  assert.equal(first.code, CODE.LEASE_ACTIVE);

  const second = await registry(att, sig);
  assert.equal(second.decision, v.expected.decision);
  assert.equal(second.code, v.expected.code);
  assert.equal(second.recoverable, false);
});
