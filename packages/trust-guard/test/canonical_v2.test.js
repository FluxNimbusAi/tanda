/**
 * Canonical 10-field TrustAttestationV2 lane tests (card t_9d121415).
 *
 * Scope contract: packages/trust-guard/src stays strictly JS verification
 * with zero scoring internals and zero Part I constants. These tests drive
 * the canonical lane added for POT_Pass2.13b: shape and range bounds, the
 * three hard rejects (zero signer, master wallet, slice exceeded), the
 * signature to wallet binding, the actuarial margin ramp, and the
 * ERC-8183 three-seat independence gate.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { Wallet } from "ethers";
import {
  createCanonicalTrustGuard,
  computeActuarialMargin,
  verifyThreeSeatIndependence,
  CANONICAL_ATTESTATION_TYPES,
  ZERO_SIGNER_ADDRESS,
  MASTER_WALLET,
  MAX_DELEGATION_DEPTH,
  MAX_VERIFIED_FLOOR_BP,
  MAX_LEASE_WINDOW_S,
  ERC8183_MIN_EVALUATOR_FLOOR_BP,
  DECISION,
  CODE,
  DEGRADED_CODES,
  QUARANTINED_CODES,
} from "../src/index.js";

const CHAIN_ID = 480;
const VERIFYING = "0x" + "0".repeat(37) + "480";
const NOW = 1_700_000_000;

const walletKey = new Wallet("0x" + "a".repeat(64));
const otherWalletKey = new Wallet("0x" + "b".repeat(64));
const issuerKey = new Wallet("0x" + "c".repeat(64));

function baseAttestation(overrides = {}) {
  return {
    wallet: walletKey.address,
    sponsorCommitment: "0x" + "11".repeat(32),
    agentCardHash: "0x" + "22".repeat(32),
    delegationDepth: 1,
    taskNonce: "0x" + "33".repeat(32),
    verifiedFloorBp: 6000,
    leaseSliceUsdcMicros: 1_000_000n,
    iat: BigInt(NOW),
    exp: BigInt(NOW + 300),
    policyHash: "0x" + "44".repeat(32),
    ...overrides,
  };
}

function guard() {
  return createCanonicalTrustGuard({
    chainId: CHAIN_ID,
    verifyingContract: VERIFYING,
    activeIssuers: [issuerKey.address],
  });
}

function domain() {
  return { name: "TrustAttestationV2", version: "4", chainId: CHAIN_ID, verifyingContract: VERIFYING };
}

async function sign(att, signer = issuerKey) {
  return signer.signTypedData(domain(), CANONICAL_ATTESTATION_TYPES, att);
}

test("canonical struct carries exactly the ten contract fields", () => {
  const fields = CANONICAL_ATTESTATION_TYPES.TrustAttestationV2;
  assert.equal(fields.length, 10);
  assert.deepEqual(
    fields.map((f) => f.name),
    [
      "wallet",
      "sponsorCommitment",
      "agentCardHash",
      "delegationDepth",
      "taskNonce",
      "verifiedFloorBp",
      "leaseSliceUsdcMicros",
      "iat",
      "exp",
      "policyHash",
    ],
  );
  assert.equal(fields[3].type, "uint8");
  assert.equal(fields[5].type, "uint16");
  assert.equal(fields[6].type, "uint256");
});

test("ALLOW: valid canonical attestation with txAmount inside the slice", async () => {
  const att = baseAttestation();
  const sig = await sign(att);
  const r = guard().verify(att, sig, 750_000n);
  assert.equal(r.decision, DECISION.ALLOW);
  assert.equal(r.code, CODE.LEASE_ACTIVE);
  assert.equal(r.recoverable, false);
});

test("boundary: txAmount equal to leaseSliceUsdcMicros is allowed", async () => {
  const att = baseAttestation();
  const sig = await sign(att);
  const r = guard().verify(att, sig, att.leaseSliceUsdcMicros);
  assert.equal(r.decision, DECISION.ALLOW);
});

test("ERR_SLICE_EXCEEDED: txAmount above the slice is terminal", async () => {
  const att = baseAttestation({ leaseSliceUsdcMicros: 1_000_000n });
  const sig = await sign(att);
  const r = guard().verify(att, sig, 1_000_001n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ERR_SLICE_EXCEEDED);
  assert.equal(r.recoverable, false);
  assert.ok(QUARANTINED_CODES.includes(r.code));
  assert.ok(!DEGRADED_CODES.includes(r.code));
});

test("ERR_ZERO_SIGNER: zero wallet is hard rejected", async () => {
  const att = baseAttestation({ wallet: ZERO_SIGNER_ADDRESS });
  const r = guard().verify(att, "0x" + "00".repeat(65), 1n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ERR_ZERO_SIGNER);
});

test("ERR_MASTER_WALLET: master wallet is hard rejected", async () => {
  const att = baseAttestation({ wallet: MASTER_WALLET });
  const r = guard().verify(att, "0x" + "00".repeat(65), 1n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ERR_MASTER_WALLET);
});

test("delegationDepth bounds are 0..3", async () => {
  const g = guard();
  for (const depth of [0, MAX_DELEGATION_DEPTH]) {
    const att = baseAttestation({ delegationDepth: depth });
    const r = g.verify(att, await sign(att), 1n);
    assert.equal(r.decision, DECISION.ALLOW, `depth ${depth} must verify`);
  }
  for (const depth of [-1, 4, 1.5, "x"]) {
    const att = baseAttestation({ delegationDepth: depth });
    const r = g.verify(att, "0x" + "00".repeat(65), 1n);
    assert.equal(r.decision, DECISION.QUARANTINED, `depth ${depth} must be malformed`);
    assert.equal(r.code, CODE.ATTESTATION_MALFORMED);
  }
});

test("verifiedFloorBp bounds are 0..10000", async () => {
  const g = guard();
  for (const bp of [0, MAX_VERIFIED_FLOOR_BP]) {
    const att = baseAttestation({ verifiedFloorBp: bp });
    const r = g.verify(att, await sign(att), 1n);
    assert.equal(r.decision, DECISION.ALLOW, `floor ${bp} must verify`);
  }
  for (const bp of [-1, 10001, 6000.5]) {
    const att = baseAttestation({ verifiedFloorBp: bp });
    const r = g.verify(att, "0x" + "00".repeat(65), 1n);
    assert.equal(r.decision, DECISION.QUARANTINED, `floor ${bp} must be malformed`);
  }
});

test("lease window is capped at 300 seconds", async () => {
  const g = guard();
  const exact = baseAttestation({ iat: BigInt(NOW), exp: BigInt(NOW + MAX_LEASE_WINDOW_S) });
  const rExact = g.verify(exact, await sign(exact), 1n);
  assert.equal(rExact.decision, DECISION.ALLOW);

  const wide = baseAttestation({ iat: BigInt(NOW), exp: BigInt(NOW + MAX_LEASE_WINDOW_S + 1) });
  const rWide = g.verify(wide, "0x" + "00".repeat(65), 1n);
  assert.equal(rWide.decision, DECISION.QUARANTINED);
  assert.equal(rWide.code, CODE.ATTESTATION_MALFORMED);

  const backwards = baseAttestation({ iat: BigInt(NOW), exp: BigInt(NOW - 1) });
  const rBack = g.verify(backwards, "0x" + "00".repeat(65), 1n);
  assert.equal(rBack.decision, DECISION.QUARANTINED);
});

test("signature from unlisted issuer is rejected as ISSUER_NOT_TRUSTED", async () => {
  const att = baseAttestation();
  const wrongSigner = await sign(att, otherWalletKey);
  const r = guard().verify(att, wrongSigner, 1n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ISSUER_NOT_TRUSTED);
});

test("garbage signature is SIGNATURE_INVALID", async () => {
  const att = baseAttestation();
  const r = guard().verify(att, "0xdeadbeef", 1n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.SIGNATURE_INVALID);
});

test("malformed txAmount is ATTESTATION_MALFORMED", async () => {
  const att = baseAttestation();
  const sig = await sign(att);
  for (const bad of [-1, "abc", null, undefined]) {
    const r = guard().verify(att, sig, bad);
    assert.equal(r.decision, DECISION.QUARANTINED, `txAmount ${bad} must be malformed`);
    assert.equal(r.code, CODE.ATTESTATION_MALFORMED);
  }
});

test("missing canonical field is ATTESTATION_MALFORMED", async () => {
  const att = baseAttestation();
  delete att.policyHash;
  const r = guard().verify(att, "0x" + "00".repeat(65), 1n);
  assert.equal(r.decision, DECISION.QUARANTINED);
  assert.equal(r.code, CODE.ATTESTATION_MALFORMED);
});

test("computeActuarialMargin: floors at or below 12 percent lock 100% of gross jobMicros", () => {
  for (const bp of [0, 1200]) {
    assert.equal(computeActuarialMargin(bp, 250_000, 1_000_000), 250_000);
  }
});

test("computeActuarialMargin: a 100 percent floor zeroes the margin", () => {
  assert.equal(computeActuarialMargin(10_000, 250_000, 1_000_000), 0);
});

test("computeActuarialMargin: mid floors follow the spec ramp on gross jobMicros", () => {
  // Spec: penalty = (max(0, F - 12) / 88) ** 1.6 with F = floor percent, multiplied by gross jobMicros.
  const raw = 250_000;
  for (const bp of [2000, 6000, 8500]) {
    const floorPct = bp / 100;
    const expected = raw * (1 - Math.pow(Math.max(0, floorPct - 12) / 88, 1.6));
    const actual = computeActuarialMargin(bp, 250_000, 1_000_000);
    assert.ok(
      Math.abs(actual - expected) < 1e-6,
      `floor ${bp}: expected ${expected}, got ${actual}`,
    );
    assert.ok(actual > 0 && actual < raw, `floor ${bp} must scale strictly inside (0, raw)`);
  }
});

test("computeActuarialMargin: gross jobMicros remains bounded even when job equals or exceeds slice", () => {
  assert.equal(computeActuarialMargin(0, 2_000_000, 1_000_000), 2_000_000);
  assert.equal(computeActuarialMargin(1200, 1_000_000, 1_000_000), 1_000_000);
});

test("computeActuarialMargin: invalid inputs throw RangeError", () => {
  assert.throws(() => computeActuarialMargin(-1, 0, 100), RangeError);
  assert.throws(() => computeActuarialMargin(10_001, 0, 100), RangeError);
  assert.throws(() => computeActuarialMargin(1.5, 0, 100), RangeError);
  assert.throws(() => computeActuarialMargin("abc", 0, 100), RangeError);
  assert.throws(() => computeActuarialMargin(0, -5, 100), RangeError);
});

function seat(wallet, commitment, cluster, floorBp) {
  return { wallet, sponsorCommitment: commitment, clusterId: cluster, verifiedFloorBp: floorBp };
}

test("verifyThreeSeatIndependence: three fully distinct seats pass", () => {
  const ok = verifyThreeSeatIndependence(
    seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000),
    seat(otherWalletKey.address, "0x" + "22".repeat(32), "cluster_b", 5000),
    seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", 7000),
    1000,
  );
  assert.equal(ok, true);
});

test("verifyThreeSeatIndependence: duplicate wallets fail, case-insensitive", () => {
  const ok = verifyThreeSeatIndependence(
    seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000),
    seat(walletKey.address.toUpperCase(), "0x" + "22".repeat(32), "cluster_b", 5000),
    seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", 7000),
    1000,
  );
  assert.equal(ok, false);
});

test("verifyThreeSeatIndependence: duplicate sponsorCommitments fail", () => {
  const shared = "0x" + "11".repeat(32);
  const ok = verifyThreeSeatIndependence(
    seat(walletKey.address, shared, "cluster_a", 6000),
    seat(otherWalletKey.address, shared, "cluster_b", 5000),
    seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", 7000),
    1000,
  );
  assert.equal(ok, false);
});

test("verifyThreeSeatIndependence: duplicate clusterIds fail", () => {
  const ok = verifyThreeSeatIndependence(
    seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000),
    seat(otherWalletKey.address, "0x" + "22".repeat(32), "cluster_a", 5000),
    seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", 7000),
    1000,
  );
  assert.equal(ok, false);
});

test("verifyThreeSeatIndependence: evaluator floor below 6000 fails", () => {
  const mk = (floorBp) => () =>
    verifyThreeSeatIndependence(
      seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000),
      seat(otherWalletKey.address, "0x" + "22".repeat(32), "cluster_b", 5000),
      seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", floorBp),
      1000,
    );
  assert.equal(mk(ERC8183_MIN_EVALUATOR_FLOOR_BP - 1)(), false);
  assert.equal(mk(ERC8183_MIN_EVALUATOR_FLOOR_BP)(), true);
  assert.equal(mk(MAX_VERIFIED_FLOOR_BP)(), true);
});

test("verifyThreeSeatIndependence: jobMicros must be a positive integer", () => {
  const seats = () => [
    seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000),
    seat(otherWalletKey.address, "0x" + "22".repeat(32), "cluster_b", 5000),
    seat("0x" + "c".repeat(40), "0x" + "33".repeat(32), "cluster_c", 7000),
  ];
  for (const job of [0, -5, 1.5, "abc", null]) {
    assert.equal(verifyThreeSeatIndependence(...seats(), job), false, `job ${job} must fail`);
  }
  assert.equal(verifyThreeSeatIndependence(...seats(), 1), true);
});

test("verifyThreeSeatIndependence: malformed seats fail without throwing", () => {
  const good = seat(walletKey.address, "0x" + "11".repeat(32), "cluster_a", 6000);
  const bad = seat(otherWalletKey.address, "0x" + "22".repeat(32), "cluster_b", 5000);
  assert.equal(verifyThreeSeatIndependence(null, bad, good, 1000), false);
  assert.equal(verifyThreeSeatIndependence({ ...bad, wallet: undefined }, good, good, 1000), false);
  assert.equal(verifyThreeSeatIndependence({ ...bad, clusterId: "" }, good, good, 1000), false);
});