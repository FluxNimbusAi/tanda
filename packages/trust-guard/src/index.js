/**
 * @tandabill/trust-guard — pre-payment verification middleware for
 * EIP-712 TrustAttestationV2 (v4) capacity leases.
 *
 * Scope contract (WAVE_SOVEREIGN_11 / Card t_9d121347):
 *  - Verifies attestation shape, EIP-712 signature, issuer allowlist,
 *    chain binding, lease window, and issuer-declared status.
 *  - DEGRADED (recoverable) and QUARANTINED (terminal) are separate
 *    bands with disjoint codes; neither auto-escalates into the other.
 *  - Verification only: all trust-scoring internals live outside this
 *    package and are deliberately absent from it.
 */

import { createHash } from "node:crypto";
import { verifyTypedData } from "ethers";

export const ATTESTATION_TYPES = {
  TrustAttestationV2: [
    { name: "subject", type: "address" },
    { name: "issuer", type: "address" },
    { name: "capacity", type: "uint256" },
    { name: "leaseStart", type: "uint40" },
    { name: "leaseExpiry", type: "uint40" },
    { name: "chainId", type: "uint256" },
    { name: "nonce", type: "bytes32" },
    { name: "status", type: "uint8" },
  ],
};

export const STATUS = Object.freeze({ ACTIVE: 0, DEGRADED: 1, QUARANTINED: 2 });

export const DECISION = Object.freeze({
  ALLOW: "ALLOW",
  DEGRADED: "DEGRADED",
  QUARANTINED: "QUARANTINED",
});

export const CODE = Object.freeze({
  // ALLOW band
  LEASE_ACTIVE: "LEASE_ACTIVE",
  // DEGRADED band — recoverable: payment held; retry after renewal or re-attestation
  LEASE_NOT_YET_ACTIVE: "LEASE_NOT_YET_ACTIVE",
  LEASE_EXPIRED: "LEASE_EXPIRED",
  ISSUER_STATUS_DEGRADED: "ISSUER_STATUS_DEGRADED",
  // QUARANTINED band — terminal: hard block; release only via out-of-band procedure
  ATTESTATION_MALFORMED: "ATTESTATION_MALFORMED",
  SIGNATURE_INVALID: "SIGNATURE_INVALID",
  ISSUER_NOT_TRUSTED: "ISSUER_NOT_TRUSTED",
  ISSUER_MISMATCH: "ISSUER_MISMATCH",
  CHAIN_MISMATCH: "CHAIN_MISMATCH",
  ATTESTATION_QUARANTINED: "ATTESTATION_QUARANTINED",
});

/** Codes that belong to the recoverable DEGRADED band. */
export const DEGRADED_CODES = Object.freeze([
  CODE.LEASE_NOT_YET_ACTIVE,
  CODE.LEASE_EXPIRED,
  CODE.ISSUER_STATUS_DEGRADED,
]);

/** Codes that belong to the terminal QUARANTINED band. */
export const QUARANTINED_CODES = Object.freeze([
  CODE.ATTESTATION_MALFORMED,
  CODE.SIGNATURE_INVALID,
  CODE.ISSUER_NOT_TRUSTED,
  CODE.ISSUER_MISMATCH,
  CODE.CHAIN_MISMATCH,
  CODE.ATTESTATION_QUARANTINED,
]);

/**
 * Audience-committed CTSLP nonce (card t_9d121425, GAUNTLET_Pass1.13).
 *
 * Zero EIP-712 struct churn: the attestation struct above is untouched;
 * the audience-bound nonce is derived outside it as
 * sha256("TANDAHBS_AUD_V1|" + audienceOrigin + "|" + rawNonce),
 * returned as bare 64-hex (bytes32 payload without the 0x prefix).
 */
export const AUDIENCE_NONCE_PREFIX = "TANDAHBS_AUD_V1";
export const ERR_AUDIENCE_MISMATCH = "ERR_AUDIENCE_MISMATCH";

export function computeAudienceTaskNonce(audienceOrigin, rawNonce) {
  if (typeof audienceOrigin !== "string" || audienceOrigin.length === 0) {
    throw new TypeError("trust-guard: audienceOrigin must be a non-empty string");
  }
  if (typeof rawNonce !== "string" || rawNonce.length === 0) {
    throw new TypeError("trust-guard: rawNonce must be a non-empty string");
  }
  const preimage = `${AUDIENCE_NONCE_PREFIX}|${audienceOrigin}|${rawNonce}`;
  return createHash("sha256").update(preimage, "utf8").digest("hex");
}

/**
 * Fail-closed audience check for CTSLP settlement. A nonce signed for
 * another audience yields ERR_AUDIENCE_MISMATCH; nothing is honored.
 */
export function verifyAudienceNonce(audienceOrigin, rawNonce, presentedNonce) {
  const expected = computeAudienceTaskNonce(audienceOrigin, rawNonce);
  if (
    typeof presentedNonce !== "string" ||
    presentedNonce.toLowerCase() !== expected.toLowerCase()
  ) {
    return {
      ok: false,
      code: ERR_AUDIENCE_MISMATCH,
      reason: `audience-bound nonce mismatch for ${audienceOrigin}`,
    };
  }
  return { ok: true, code: "ERR_AUDIENCE_MATCH", reason: "audience-bound nonce verified" };
}

export function domainFor({ chainId, verifyingContract }) {
  return {
    name: "TrustAttestationV2",
    version: "4",
    chainId,
    verifyingContract,
  };
}

function isAddressLike(v) {
  return typeof v === "string" && /^0x[0-9a-fA-F]{40}$/.test(v);
}

function isBytes32(v) {
  return typeof v === "string" && /^0x[0-9a-fA-F]{64}$/.test(v);
}

function isUint(v) {
  if (typeof v === "bigint") return v >= 0n;
  if (typeof v === "number") return Number.isInteger(v) && v >= 0;
  if (typeof v === "string" && /^\d+$/.test(v)) return true;
  return false;
}

/**
 * Build a trust guard bound to one chain + registry + issuer allowlist.
 *
 * @param {object} options
 * @param {number|bigint} options.chainId           expected EVM chain id (e.g. 480)
 * @param {string} options.verifyingContract        attestation registry address
 * @param {string[]} options.issuers                allowlisted issuer addresses
 * @param {() => number} [options.now]              clock injection (seconds)
 */
export function createTrustGuard(options = {}) {
  const {
    chainId,
    verifyingContract,
    issuers = [],
    now = () => Math.floor(Date.now() / 1000),
  } = options;
  if (chainId === undefined || chainId === null) {
    throw new Error("trust-guard: chainId is required");
  }
  if (!verifyingContract) {
    throw new Error("trust-guard: verifyingContract is required");
  }
  const issuerSet = new Set(issuers.map((a) => String(a).toLowerCase()));
  const domain = domainFor({ chainId, verifyingContract });

  const quarantine = (code, reason) => ({
    decision: DECISION.QUARANTINED,
    code,
    reason,
    recoverable: false,
  });
  const degraded = (code, reason) => ({
    decision: DECISION.DEGRADED,
    code,
    reason,
    recoverable: true,
  });

  /**
   * Verify one presented attestation + EIP-712 signature.
   * @returns {{decision: string, code: string, reason: string, recoverable: boolean}}
   */
  function verify(attestation, signature) {
    // 1. Shape — malformed payloads are terminal, never "degraded".
    if (!attestation || typeof attestation !== "object") {
      return quarantine(CODE.ATTESTATION_MALFORMED, "attestation must be an object");
    }
    const a = attestation;
    for (const field of [
      "subject",
      "issuer",
      "capacity",
      "leaseStart",
      "leaseExpiry",
      "chainId",
      "nonce",
      "status",
    ]) {
      if (a[field] === undefined || a[field] === null) {
        return quarantine(CODE.ATTESTATION_MALFORMED, `missing field: ${field}`);
      }
    }
    if (!isAddressLike(a.subject) || !isAddressLike(a.issuer)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "subject/issuer must be 0x addresses");
    }
    if (!isBytes32(a.nonce)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "nonce must be bytes32");
    }
    if (!isUint(a.capacity) || BigInt(a.capacity) <= 0n) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "capacity must be a positive uint");
    }
    if (!isUint(a.leaseStart) || !isUint(a.leaseExpiry) || BigInt(a.leaseStart) >= BigInt(a.leaseExpiry)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "leaseStart must be < leaseExpiry");
    }
    if (![STATUS.ACTIVE, STATUS.DEGRADED, STATUS.QUARANTINED].includes(Number(a.status))) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "status must be 0 (ACTIVE) | 1 (DEGRADED) | 2 (QUARANTINED)");
    }
    if (BigInt(a.chainId) !== BigInt(chainId)) {
      return quarantine(CODE.CHAIN_MISMATCH, `attestation chainId ${a.chainId} != expected ${chainId}`);
    }

    // 2. Issuer-declared quarantine is terminal.
    if (Number(a.status) === STATUS.QUARANTINED) {
      return quarantine(CODE.ATTESTATION_QUARANTINED, "issuer signed this attestation as QUARANTINED");
    }

    // 3. EIP-712 signature — recovery, allowlist, and issuer binding.
    let recovered;
    try {
      recovered = verifyTypedData(domain, ATTESTATION_TYPES, a, signature);
    } catch {
      return quarantine(CODE.SIGNATURE_INVALID, "EIP-712 signature could not be recovered");
    }
    if (!recovered || recovered === "0x0000000000000000000000000000000000000000") {
      return quarantine(CODE.SIGNATURE_INVALID, "recovered signer is the zero address");
    }
    if (!issuerSet.has(String(recovered).toLowerCase())) {
      return quarantine(CODE.ISSUER_NOT_TRUSTED, `recovered signer ${recovered} is not an allowlisted issuer`);
    }
    if (String(recovered).toLowerCase() !== String(a.issuer).toLowerCase()) {
      return quarantine(
        CODE.ISSUER_MISMATCH,
        `recovered signer ${recovered} != attestation.issuer ${a.issuer}`,
      );
    }

    // 4. Lease window + issuer status — the recoverable DEGRADED band.
    const t = BigInt(Math.floor(now()));
    if (Number(a.status) === STATUS.DEGRADED) {
      return degraded(
        CODE.ISSUER_STATUS_DEGRADED,
        "issuer declared DEGRADED status; payment held pending issuer recovery",
      );
    }
    if (t < BigInt(a.leaseStart)) {
      return degraded(CODE.LEASE_NOT_YET_ACTIVE, `lease starts at ${a.leaseStart}; now ${t}`);
    }
    if (t >= BigInt(a.leaseExpiry)) {
      return degraded(CODE.LEASE_EXPIRED, `lease expired at ${a.leaseExpiry}; now ${t}`);
    }

    return {
      decision: DECISION.ALLOW,
      code: CODE.LEASE_ACTIVE,
      reason: "valid v4 capacity lease, active window, trusted issuer",
      recoverable: false,
    };
  }

  return { verify, domain };
}

/**
 * Framework-agnostic pre-payment middleware.
 *
 * ALLOW   -> delegates to next()
 * DEGRADED-> { status: 409, body: decision, recoverable: true }
 * QUARANTINED -> { status: 403, body: decision, recoverable: false }
 *
 * ctx may carry `attestation` + `signature` directly, or nest them under
 * `ctx.request.body`.
 */
export function prePaymentMiddleware(options) {
  const guard = createTrustGuard(options);
  return async function trustGuardMiddleware(ctx, next) {
    const attestation = ctx?.attestation ?? ctx?.request?.body?.attestation;
    const signature = ctx?.signature ?? ctx?.request?.body?.signature;
    if (!attestation || !signature) {
      return {
        status: 403,
        body: {
          decision: DECISION.QUARANTINED,
          code: CODE.ATTESTATION_MALFORMED,
          reason: "missing attestation or signature",
          recoverable: false,
        },
        recoverable: false,
      };
    }
    const decision = guard.verify(attestation, signature);
    if (decision.decision === DECISION.ALLOW) {
      return next ? await next() : undefined;
    }
    return {
      status: decision.decision === DECISION.QUARANTINED ? 403 : 409,
      body: decision,
      recoverable: decision.recoverable,
    };
  };
}
