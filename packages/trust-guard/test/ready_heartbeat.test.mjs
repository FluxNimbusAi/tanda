/**
 * ReadyHeartbeatV1 zero-RPC EIP-712 builder/verifier tests
 * (Wave CEO-3E, card t_9d122222).
 *
 * Scope contract: the ready heartbeat lane is off-chain only. These tests
 * drive the builder/verifier round trip, the 15-minute lease slot rule,
 * the floor seat bands (Paradiso >= 6000 bp, Apprentice 4500..5999 bp),
 * and the zero-RPC guarantee (a throwing fetch stub proves no network
 * call is ever made).
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { Wallet } from "ethers";
import {
  READY_HEARTBEAT_TYPES,
  READY_HEARTBEAT_CHAIN_ID,
  READY_LEASE_SLOT_SECONDS,
  READY_FLOOR_BP_PARADISO,
  READY_FLOOR_BP_APPRENTICE_MIN,
  READY_FLOOR_BP_APPRENTICE_MAX,
  READY_TIER,
  READY_CODE,
  readyHeartbeatDomain,
  readyTierForFloorBp,
  normalizeReadyHeartbeat,
  buildReadyHeartbeat,
  verifyReadyHeartbeat,
} from "../src/ready_heartbeat.mjs";

const signer = Wallet.createRandom();

function heartbeat(overrides = {}) {
  return {
    agent: "agent-nimbus-01",
    sponsorCommit: "sponsor-commit-abc",
    bucketMask: 63,
    slot900s: READY_LEASE_SLOT_SECONDS,
    headCid: "bafybeiemf5vf4u2he7bk2n5xz3pwqbsxtgm4pn3v5bhpq2qn7mdzy7e5a4",
    floorBp: 6500,
    ...overrides,
  };
}

async function signHeartbeat(message) {
  const domain = readyHeartbeatDomain();
  return signer.signTypedData(domain, READY_HEARTBEAT_TYPES, {
    ...message,
    bucketMask: BigInt(message.bucketMask),
  });
}

test("builder: digest is deterministic and typed-struct shaped", () => {
  const msg = heartbeat();
  const a = buildReadyHeartbeat(msg);
  const b = buildReadyHeartbeat(msg);
  assert.equal(a.digest, b.digest);
  assert.match(a.digest, /^0x[0-9a-f]{64}$/);
  assert.equal(a.domain.name, "ReadyHeartbeatV1");
  assert.equal(a.domain.version, "1");
  assert.equal(a.domain.chainId, READY_HEARTBEAT_CHAIN_ID);
  assert.equal(a.leaseSeconds, 900);
  assert.equal(a.tier, READY_TIER.PARADISO);
});

test("builder: bucketMask accepts integer, decimal string, and bigint equivalently", () => {
  const base = heartbeat();
  const fromInt = buildReadyHeartbeat({ ...base, bucketMask: 63 });
  const fromStr = buildReadyHeartbeat({ ...base, bucketMask: "63" });
  const fromBig = buildReadyHeartbeat({ ...base, bucketMask: 63n });
  assert.equal(fromInt.digest, fromStr.digest);
  assert.equal(fromInt.digest, fromBig.digest);
  assert.equal(fromInt.message.bucketMask, "63");
});

test("verifier: round trip recovers the signer at Paradiso tier", async () => {
  const msg = heartbeat();
  const signature = await signHeartbeat(msg);
  const res = verifyReadyHeartbeat(msg, signature);
  assert.equal(res.ok, true);
  assert.equal(res.code, READY_CODE.OK);
  assert.equal(res.tier, READY_TIER.PARADISO);
  assert.equal(res.recovered.toLowerCase(), signer.address.toLowerCase());
  assert.equal(res.digest, buildReadyHeartbeat(msg).digest);
});

test("verifier: Apprentice seat band 4500..5999 bp verifies", async () => {
  for (const floorBp of [READY_FLOOR_BP_APPRENTICE_MIN, 5000, READY_FLOOR_BP_APPRENTICE_MAX]) {
    const msg = heartbeat({ floorBp });
    const signature = await signHeartbeat(msg);
    const res = verifyReadyHeartbeat(msg, signature);
    assert.equal(res.ok, true, `floorBp ${floorBp} should verify`);
    assert.equal(res.tier, READY_TIER.APPRENTICE);
  }
});

test("tier map: Paradiso at 6000, Apprentice at 4500 and 5999, null outside", () => {
  assert.equal(readyTierForFloorBp(READY_FLOOR_BP_PARADISO), READY_TIER.PARADISO);
  assert.equal(readyTierForFloorBp(10000), READY_TIER.PARADISO);
  assert.equal(readyTierForFloorBp(READY_FLOOR_BP_APPRENTICE_MIN), READY_TIER.APPRENTICE);
  assert.equal(readyTierForFloorBp(READY_FLOOR_BP_APPRENTICE_MAX), READY_TIER.APPRENTICE);
  assert.equal(readyTierForFloorBp(READY_FLOOR_BP_APPRENTICE_MAX + 1), READY_TIER.PARADISO);
  assert.equal(readyTierForFloorBp(READY_FLOOR_BP_APPRENTICE_MIN - 1), null);
  assert.equal(readyTierForFloorBp(0), null);
});

test("verifier: floor below the Apprentice band is rejected fail-closed", async () => {
  const msg = heartbeat({ floorBp: 4499 });
  const signature = await signHeartbeat(msg);
  const res = verifyReadyHeartbeat(msg, signature);
  assert.equal(res.ok, false);
  assert.equal(res.code, READY_CODE.FLOOR_NOT_QUALIFIED);
});

test("verifier: non-canonical lease slot is rejected", async () => {
  const msg = heartbeat({ slot900s: 600 });
  const signature = await signHeartbeat(msg);
  const res = verifyReadyHeartbeat(msg, signature);
  assert.equal(res.ok, false);
  assert.equal(res.code, READY_CODE.SLOT_MISMATCH);
});

test("verifier: tampered message and bad signature are rejected", async () => {
  const msg = heartbeat();
  const signature = await signHeartbeat(msg);
  // Tamper with the payload: with an expected-signer binding the recovered
  // signer no longer matches, so the heartbeat is rejected fail-closed.
  const tampered = verifyReadyHeartbeat({ ...msg, floorBp: 5000 }, signature, {
    expectedSigner: signer.address,
  });
  assert.equal(tampered.ok, false);
  assert.equal(tampered.code, READY_CODE.SIGNATURE_INVALID);
  // Without a binding the tampered payload still recovers a (wrong) signer,
  // which must never equal the original signer.
  const tamperedUnbound = verifyReadyHeartbeat({ ...msg, floorBp: 5000 }, signature);
  assert.notEqual(tamperedUnbound.recovered?.toLowerCase(), signer.address.toLowerCase());
  const badSig = verifyReadyHeartbeat(msg, "0x" + "11".repeat(65));
  assert.equal(badSig.ok, false);
  assert.equal(badSig.code, READY_CODE.SIGNATURE_INVALID);
  // A valid signature with the matching expected signer verifies.
  const bound = verifyReadyHeartbeat(msg, signature, { expectedSigner: signer.address });
  assert.equal(bound.ok, true);
});

test("verifier: malformed heartbeats are rejected before any crypto", () => {
  for (const bad of [
    null,
    "not-an-object",
    heartbeat({ agent: "" }),
    heartbeat({ sponsorCommit: undefined }),
    heartbeat({ headCid: "   " }),
    heartbeat({ bucketMask: -1 }),
    heartbeat({ bucketMask: "not-a-number" }),
    heartbeat({ slot900s: 0 }),
    heartbeat({ floorBp: 10001 }),
    heartbeat({ floorBp: 12.5 }),
  ]) {
    const res = verifyReadyHeartbeat(bad, "0x" + "ab".repeat(65));
    assert.equal(res.ok, false);
    assert.equal(res.code, READY_CODE.MALFORMED, `expected MALFORMED for ${JSON.stringify(bad)}`);
  }
});

test("zero-RPC guarantee: verification never touches the network", async () => {
  const msg = heartbeat();
  const signature = await signHeartbeat(msg);
  const realFetch = globalThis.fetch;
  globalThis.fetch = () => {
    throw new Error("zero-RPC violation: network call attempted");
  };
  try {
    const res = verifyReadyHeartbeat(msg, signature);
    assert.equal(res.ok, true);
    assert.equal(buildReadyHeartbeat(msg).digest, res.digest);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test("normalize: trims string fields and rejects array payloads", () => {
  const normalized = normalizeReadyHeartbeat(heartbeat({ agent: "  agent-x  " }));
  assert.equal(normalized.agent, "agent-x");
  assert.throws(() => normalizeReadyHeartbeat([1, 2, 3]), TypeError);
});