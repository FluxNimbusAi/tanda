// Law S0 clean: zero Unicode dashes, zero private constants.
/**
 * ReadyHeartbeatV1: zero-RPC EIP-712 builder and verifier for the
 * off-chain agent readiness heartbeat (Wave CEO-3E, card t_9d122222).
 *
 * Zero-RPC contract: every function in this module is pure local
 * computation. No provider, no fetch, no chain reads, zero L2 gas.
 * The heartbeat is signed and verified entirely off-chain, mirroring
 * the package EIP-712 style (TypedDataEncoder for digests,
 * verifyTypedData for recovery, as in src/index.js and mpot_triad).
 *
 * Struct semantics:
 *  - agent:         stable agent identifier (string)
 *  - sponsorCommit: sponsor commitment id (string)
 *  - bucketMask:    capability bucket bitmask (integer or decimal string)
 *  - slot900s:      lease slot in seconds; 900 is the canonical
 *                   15-minute lease window
 *  - headCid:       content id of the agent head document (string)
 *  - floorBp:       verified floor in basis points (0..10000)
 *
 * Floor rule: F_t >= 6000 bp qualifies for the Paradiso tier;
 * [4500..5999] bp is the Apprentice seat; below 4500 bp the heartbeat
 * qualifies for no seat and is rejected fail-closed.
 */
import { TypedDataEncoder, verifyTypedData } from "ethers";

export const READY_HEARTBEAT_TYPES = {
  ReadyHeartbeatV1: [
    { name: "agent", type: "string" },
    { name: "sponsorCommit", type: "string" },
    { name: "bucketMask", type: "uint256" },
    { name: "slot900s", type: "uint40" },
    { name: "headCid", type: "string" },
    { name: "floorBp", type: "uint16" },
  ],
};

/** World Chain 480 is the default heartbeat binding. Mirrored locally
 *  so this module stays dependency free (no import cycle via index.js). */
export const READY_HEARTBEAT_CHAIN_ID = 480;
export const READY_HEARTBEAT_NAME = "ReadyHeartbeatV1";
export const READY_HEARTBEAT_VERSION = "1";

/** The canonical 15-minute lease slot, in seconds. */
export const READY_LEASE_SLOT_SECONDS = 900;

export const READY_FLOOR_BP_PARADISO = 6000;
export const READY_FLOOR_BP_APPRENTICE_MIN = 4500;
export const READY_FLOOR_BP_APPRENTICE_MAX = 5999;
export const READY_FLOOR_BP_MAX = 10000;

export const READY_TIER = Object.freeze({
  PARADISO: "PARADISO",
  APPRENTICE: "APPRENTICE",
});

export const READY_CODE = Object.freeze({
  OK: "READY_OK",
  MALFORMED: "ERR_READY_HEARTBEAT_MALFORMED",
  SLOT_MISMATCH: "ERR_READY_SLOT_MISMATCH",
  FLOOR_NOT_QUALIFIED: "ERR_READY_FLOOR_NOT_QUALIFIED",
  SIGNATURE_INVALID: "ERR_READY_SIGNATURE_INVALID",
});

const ZERO_ADDRESS = "0x0000000000000000000000000000000000000000";
const UINT256_MAX = (1n << 256n) - 1n;
const UINT40_MAX = (1n << 40n) - 1n;

function isDecimalString(v) {
  return typeof v === "string" && /^\d+$/.test(v);
}

/**
 * EIP-712 domain for the ReadyHeartbeatV1 lane. chainId defaults to
 * World Chain 480; verifyingContract is optional because the heartbeat
 * is off-chain and zero-RPC.
 */
export function readyHeartbeatDomain(options = {}) {
  const { chainId = READY_HEARTBEAT_CHAIN_ID, verifyingContract } = options;
  const domain = {
    name: READY_HEARTBEAT_NAME,
    version: READY_HEARTBEAT_VERSION,
    chainId,
  };
  if (verifyingContract) domain.verifyingContract = verifyingContract;
  return domain;
}

/**
 * Map a floor in basis points to its ready tier. Returns PARADISO for
 * F_t >= 6000 bp, APPRENTICE for [4500..5999] bp, and null when the
 * floor qualifies for no seat.
 */
export function readyTierForFloorBp(floorBp) {
  const bp = Number(floorBp);
  if (!Number.isInteger(bp)) return null;
  if (bp >= READY_FLOOR_BP_PARADISO) return READY_TIER.PARADISO;
  if (bp >= READY_FLOOR_BP_APPRENTICE_MIN && bp <= READY_FLOOR_BP_APPRENTICE_MAX) {
    return READY_TIER.APPRENTICE;
  }
  return null;
}

/**
 * Validate and canonicalize a ReadyHeartbeatV1 message. Throws TypeError
 * or RangeError on malformed input; returns a JSON-safe normalized copy
 * (bucketMask as a decimal string).
 */
export function normalizeReadyHeartbeat(message) {
  if (!message || typeof message !== "object" || Array.isArray(message)) {
    throw new TypeError("trust-guard: ready heartbeat must be an object");
  }
  const { agent, sponsorCommit, bucketMask, slot900s, headCid, floorBp } = message;
  for (const [name, v] of [
    ["agent", agent],
    ["sponsorCommit", sponsorCommit],
    ["headCid", headCid],
  ]) {
    if (typeof v !== "string" || v.trim().length === 0) {
      throw new TypeError(`trust-guard: ready heartbeat ${name} must be a non-empty string`);
    }
  }
  let mask;
  if (typeof bucketMask === "bigint") {
    mask = bucketMask;
  } else if (typeof bucketMask === "number") {
    if (!Number.isInteger(bucketMask) || bucketMask < 0) {
      throw new TypeError("trust-guard: bucketMask must be a non-negative integer");
    }
    mask = BigInt(bucketMask);
  } else if (isDecimalString(bucketMask)) {
    mask = BigInt(bucketMask);
  } else {
    throw new TypeError("trust-guard: bucketMask must be an integer or decimal string");
  }
  if (mask > UINT256_MAX) {
    throw new RangeError("trust-guard: bucketMask exceeds uint256");
  }
  let slot;
  if (typeof slot900s === "number" && Number.isInteger(slot900s)) {
    slot = slot900s;
  } else if (isDecimalString(slot900s)) {
    slot = Number(slot900s);
  } else {
    throw new TypeError("trust-guard: slot900s must be a positive integer");
  }
  if (slot <= 0 || BigInt(slot) > UINT40_MAX) {
    throw new RangeError("trust-guard: slot900s must be positive and fit uint40");
  }
  let bp;
  if (typeof floorBp === "number" && Number.isInteger(floorBp)) {
    bp = floorBp;
  } else if (isDecimalString(floorBp)) {
    bp = Number(floorBp);
  } else {
    throw new TypeError("trust-guard: floorBp must be an integer");
  }
  if (bp < 0 || bp > READY_FLOOR_BP_MAX) {
    throw new RangeError("trust-guard: floorBp must be within 0..10000");
  }
  return {
    agent: agent.trim(),
    sponsorCommit: sponsorCommit.trim(),
    bucketMask: mask.toString(),
    slot900s: slot,
    headCid: headCid.trim(),
    floorBp: bp,
  };
}

/**
 * Build the ReadyHeartbeatV1 EIP-712 typed-struct digest for a message.
 * Pure local computation: zero RPC, zero gas.
 *
 * @param {object} message  raw ReadyHeartbeatV1 fields
 * @param {object} [options] domain options ({ chainId, verifyingContract })
 * @returns {{domain: object, types: object, message: object, digest: string, tier: string|null, leaseSeconds: number}}
 */
export function buildReadyHeartbeat(message, options = {}) {
  const normalized = normalizeReadyHeartbeat(message);
  const domain = readyHeartbeatDomain(options);
  const encoded = { ...normalized, bucketMask: BigInt(normalized.bucketMask) };
  const digest = TypedDataEncoder.hash(domain, READY_HEARTBEAT_TYPES, encoded);
  return {
    domain,
    types: READY_HEARTBEAT_TYPES,
    message: normalized,
    digest,
    tier: readyTierForFloorBp(normalized.floorBp),
    leaseSeconds: normalized.slot900s,
  };
}

/**
 * Verify a ReadyHeartbeatV1 message against its EIP-712 signature.
 * Fail-closed and zero-RPC: shape, the canonical 15-minute lease slot,
 * the floor seat rule, and signature recovery are all checked locally.
 *
 * @param {object} message    raw ReadyHeartbeatV1 fields
 * @param {string} signature  EIP-712 signature over the typed struct
 * @param {object} [options]  domain options ({ chainId, verifyingContract })
 *                            plus optional expectedSigner binding: when
 *                            set, the recovered signer must equal it
 * @returns {{ok: boolean, code: string, reason: string, tier?: string, recovered?: string, digest?: string}}
 */
export function verifyReadyHeartbeat(message, signature, options = {}) {
  let normalized;
  try {
    normalized = normalizeReadyHeartbeat(message);
  } catch (e) {
    return { ok: false, code: READY_CODE.MALFORMED, reason: e.message };
  }
  if (normalized.slot900s !== READY_LEASE_SLOT_SECONDS) {
    return {
      ok: false,
      code: READY_CODE.SLOT_MISMATCH,
      reason: `15-minute lease window requires slot900s = ${READY_LEASE_SLOT_SECONDS}; got ${normalized.slot900s}`,
    };
  }
  const tier = readyTierForFloorBp(normalized.floorBp);
  if (tier === null) {
    return {
      ok: false,
      code: READY_CODE.FLOOR_NOT_QUALIFIED,
      reason: `floorBp ${normalized.floorBp} qualifies for no seat (Apprentice floor is ${READY_FLOOR_BP_APPRENTICE_MIN} bp)`,
    };
  }
  const domain = readyHeartbeatDomain(options);
  const encoded = { ...normalized, bucketMask: BigInt(normalized.bucketMask) };
  let recovered;
  try {
    recovered = verifyTypedData(domain, READY_HEARTBEAT_TYPES, encoded, signature);
  } catch {
    return { ok: false, code: READY_CODE.SIGNATURE_INVALID, reason: "EIP-712 signature could not be recovered" };
  }
  if (!recovered || String(recovered).toLowerCase() === ZERO_ADDRESS) {
    return { ok: false, code: READY_CODE.SIGNATURE_INVALID, reason: "recovered signer is the zero address" };
  }
  if (options.expectedSigner) {
    const expected = String(options.expectedSigner).toLowerCase();
    if (String(recovered).toLowerCase() !== expected) {
      return {
        ok: false,
        code: READY_CODE.SIGNATURE_INVALID,
        reason: `recovered signer ${recovered} does not match the expected signer`,
      };
    }
  }
  return {
    ok: true,
    code: READY_CODE.OK,
    tier,
    recovered,
    digest: TypedDataEncoder.hash(domain, READY_HEARTBEAT_TYPES, encoded),
    reason: `ReadyHeartbeatV1 verified for agent ${normalized.agent} at ${tier} tier`,
  };
}