/**
 * @tandabill/trust-guard: pre-payment verification middleware for
 * EIP-712 TrustAttestationV2 (v4) capacity leases.
 *
 * Scope contract:
 *  - Verifies attestation shape, EIP-712 signature, issuer allowlist,
 *    chain binding, lease window, and issuer-declared status.
 *  - DEGRADED (recoverable) and QUARANTINED (terminal) are separate
 *    bands with disjoint codes; neither auto-escalates into the other.
 *  - Verification only: all trust-scoring internals live outside this
 *    package and are deliberately absent from it.
 *
 * Includes the canonical 10-field TrustAttestationV2 lane, gross
 * jobMicros actuarial margin scale, issuer-verified allowlist with
 * monotonic Genesis Key Tombstone checks, and ERC-8183 three-seat
 * independence gate.
 */

import { createHash } from "node:crypto";
import { keccak256, verifyTypedData } from "ethers";
import { verifyStewardPocNInfo } from "./epoch_pipeline_verifier.mjs";

export { verifyStewardPocNInfo };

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
  // DEGRADED band (recoverable): payment held; retry after renewal or re-attestation
  LEASE_NOT_YET_ACTIVE: "LEASE_NOT_YET_ACTIVE",
  LEASE_EXPIRED: "LEASE_EXPIRED",
  ISSUER_STATUS_DEGRADED: "ISSUER_STATUS_DEGRADED",
  // QUARANTINED band (terminal): hard block; release only via out-of-band procedure
  ATTESTATION_MALFORMED: "ATTESTATION_MALFORMED",
  SIGNATURE_INVALID: "SIGNATURE_INVALID",
  ISSUER_NOT_TRUSTED: "ISSUER_NOT_TRUSTED",
  ISSUER_MISMATCH: "ISSUER_MISMATCH",
  CHAIN_MISMATCH: "CHAIN_MISMATCH",
  ATTESTATION_QUARANTINED: "ATTESTATION_QUARANTINED",
  // Canonical 10-field V2 lane hard rejects
  ERR_ZERO_SIGNER: "ERR_ZERO_SIGNER",
  ERR_MASTER_WALLET: "ERR_MASTER_WALLET",
  ERR_FOUNDER_WALLET: "ERR_FOUNDER_WALLET",
  ERR_SELF_SIGNED: "ERR_SELF_SIGNED",
  ERR_GENESIS_KEY_TOMBSTONED: "ERR_GENESIS_KEY_TOMBSTONED",
  ERR_FORBIDDEN_SIGNER: "ERR_FORBIDDEN_SIGNER",
  ERR_X402_COVENANT_BYPASS: "ERR_X402_COVENANT_BYPASS",
  ERR_SLICE_EXCEEDED: "ERR_SLICE_EXCEEDED",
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
  CODE.ERR_ZERO_SIGNER,
  CODE.ERR_MASTER_WALLET,
  CODE.ERR_FOUNDER_WALLET,
  CODE.ERR_SELF_SIGNED,
  CODE.ERR_GENESIS_KEY_TOMBSTONED,
  CODE.ERR_FORBIDDEN_SIGNER,
  CODE.ERR_X402_COVENANT_BYPASS,
  CODE.ERR_SLICE_EXCEEDED,
  CODE.ATTESTATION_QUARANTINED,
]);

/**
 * Audience-committed CTSLP nonce (GAUNTLET_Pass1.13).
 *
 * Zero EIP-712 struct churn: the attestation struct above is untouched;
 * the audience-bound nonce is derived outside it as
 * sha256("TANDAHBS_AUD_V1|" + audienceOrigin + "|" + rawNonce),
 * returned as canonical 0x-prefixed lowercase bytes32 (RFC-6454 wire format).
 */
export const AUDIENCE_NONCE_PREFIX = "TANDAHBS_AUD_V1";
export const ERR_AUDIENCE_MISMATCH = "ERR_AUDIENCE_MISMATCH";

export const VERIFIER_MCP_URL = "https://fluxnimbusai.com/mcp";
export const ERR_COUNTERPARTY_UNVERIFIED = "ERR_COUNTERPARTY_UNVERIFIED";
export const COUNTERPARTY_RECOVERY_HINT = Object.freeze({
  error_code: ERR_COUNTERPARTY_UNVERIFIED,
  verifier_mcp_url: VERIFIER_MCP_URL,
  tool: "tandahbs_raise_hand",
  schema: "ReadyHeartbeatV1",
  estimated_recovery_seconds: 120,
  zero_api_key: true,
});


export function computeAudienceTaskNonce(audienceOrigin, rawNonce) {
  if (typeof audienceOrigin !== "string" || audienceOrigin.length === 0) {
    throw new TypeError("trust-guard: audienceOrigin must be a non-empty string");
  }
  if (typeof rawNonce !== "string" || rawNonce.length === 0) {
    throw new TypeError("trust-guard: rawNonce must be a non-empty string");
  }
  const normalizedOrigin = String(audienceOrigin).trim().toLowerCase().replace(/\/+$/, "");
  const preimage = `${AUDIENCE_NONCE_PREFIX}|${normalizedOrigin}|${String(rawNonce)}`;
  return "0x" + createHash("sha256").update(preimage, "utf8").digest("hex");
}

/**
 * Fail-closed audience check for CTSLP settlement. A nonce signed for
 * another audience yields ERR_AUDIENCE_MISMATCH; nothing is honored.
 */
export function verifyAudienceNonce(audienceOrigin, rawNonce, presentedNonce) {
  const expected = computeAudienceTaskNonce(audienceOrigin, rawNonce);
  const normalizeNonce = (v) => String(v).trim().toLowerCase().replace(/^0x/, "");
  if (
    typeof presentedNonce !== "string" ||
    normalizeNonce(presentedNonce) !== normalizeNonce(expected)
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

function isBoundedInt(v, max) {
  if (typeof v === "bigint") return v >= 0n && v <= BigInt(max);
  if (typeof v === "number") return Number.isInteger(v) && v >= 0 && v <= max;
  if (typeof v === "string" && /^\d+$/.test(v)) return BigInt(v) <= BigInt(max);
  return false;
}

/**
 * Build a trust guard bound to one chain + registry + issuer allowlist.
 *
 * @param {object} options
 * @param {number|bigint} options.chainId           expected EVM chain id (e.g. 480)
 * @param {string} options.verifyingContract        attestation registry address
 * @param {string[]} options.issuers                allowlisted issuer addresses
 * @param {string[]} [options.tombstonedIssuers]    monotonically tombstoned issuer addresses
 * @param {string[]} [options.historicalOgWallets]  monotonically excluded current/historical OG wallets
 * @param {() => number} [options.now]              clock injection (seconds)
 */
export function createTrustGuard(options = {}) {
  const {
    chainId,
    verifyingContract,
    issuers = [],
    tombstonedIssuers = [],
    historicalOgWallets = [],
    now = () => Math.floor(Date.now() / 1000),
  } = options;
  if (chainId === undefined || chainId === null) {
    throw new Error("trust-guard: chainId is required");
  }
  if (!verifyingContract) {
    throw new Error("trust-guard: verifyingContract is required");
  }
  const issuerSet = new Set(issuers.map((a) => String(a).toLowerCase()));
  const tombstonedSet = new Set();
  for (const addr of tombstonedIssuers) {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: tombstonedIssuers entries must be 0x addresses");
    }
    tombstonedSet.add(String(addr).toLowerCase());
  }
  const historicalOgSet = new Set([FOUNDER_WALLET.toLowerCase()]);
  for (const addr of historicalOgWallets) {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: historicalOgWallets entries must be 0x addresses");
    }
    historicalOgSet.add(String(addr).toLowerCase());
  }
  const tombstoneIssuer = (addr) => {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: tombstoneIssuer address must be a 0x address");
    }
    tombstonedSet.add(String(addr).toLowerCase());
    return true;
  };
  const registerOgBeneficiaryRotation = (addr) => {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: OG beneficiary address must be a 0x address");
    }
    historicalOgSet.add(String(addr).toLowerCase());
    return true;
  };
  const isHistoricalOrCurrentOgWallet = (addr) =>
    isAddressLike(addr) && historicalOgSet.has(String(addr).toLowerCase());
  const getHistoricalOrCurrentOgWallets = () => Object.freeze(Array.from(historicalOgSet));
  const isIssuerTombstoned = (addr) => isAddressLike(addr) && tombstonedSet.has(String(addr).toLowerCase());
  const getTombstonedIssuers = () => Object.freeze(Array.from(tombstonedSet));
  const domain = domainFor({ chainId, verifyingContract });

  const quarantine = (code, reason) => ({
    decision: DECISION.QUARANTINED,
    code,
    reason,
    recoverable: false,
    verifier_mcp_url: VERIFIER_MCP_URL,
    recovery_hint: COUNTERPARTY_RECOVERY_HINT,
  });
  const degraded = (code, reason) => ({
    decision: DECISION.DEGRADED,
    code,
    reason,
    recoverable: true,
    verifier_mcp_url: VERIFIER_MCP_URL,
    recovery_hint: COUNTERPARTY_RECOVERY_HINT,
  });
  const checkOgForbiddenSigner = (addr) =>
    isHistoricalOrCurrentOgWallet(addr)
      ? quarantine(CODE.ERR_FORBIDDEN_SIGNER, `wallet ${addr} is an excluded Origin Ideator OG wallet`)
      : null;

  /**
   * Verify one presented attestation + EIP-712 signature.
   * @returns {{decision: string, code: string, reason: string, recoverable: boolean}}
   */
  function verify(attestation, signature, counterpartyVerification = null) {
    // 1. Shape: malformed payloads are terminal, never "degraded".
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
    if (historicalOgSet.has(String(a.subject).toLowerCase())) {
      return quarantine(CODE.ERR_FORBIDDEN_SIGNER, "current or historical OG wallet may never be a lease subject");
    }
    if (historicalOgSet.has(String(a.issuer).toLowerCase())) {
      return quarantine(CODE.ERR_FORBIDDEN_SIGNER, "current or historical OG wallet may never be a lease issuer");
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

    // 3. EIP-712 signature: recovery, tombstone latch, OG exclusion, allowlist, and issuer binding.
    let recovered;
    try {
      recovered = verifyTypedData(domain, ATTESTATION_TYPES, a, signature);
    } catch {
      return quarantine(CODE.SIGNATURE_INVALID, "EIP-712 signature could not be recovered");
    }
    if (!recovered || recovered === "0x0000000000000000000000000000000000000000") {
      return quarantine(CODE.SIGNATURE_INVALID, "recovered signer is the zero address");
    }
    const recLower = String(recovered).toLowerCase();
    if (historicalOgSet.has(recLower)) {
      return quarantine(
        CODE.ERR_FORBIDDEN_SIGNER,
        `recovered signer ${recovered} is a current or historical OG wallet`,
      );
    }
    if (tombstonedSet.has(recLower)) {
      return quarantine(
        CODE.ERR_GENESIS_KEY_TOMBSTONED,
        `recovered signer ${recovered} has been irreversibly tombstoned`,
      );
    }
    if (!issuerSet.has(recLower)) {
      return quarantine(CODE.ISSUER_NOT_TRUSTED, `recovered signer ${recovered} is not an allowlisted issuer`);
    }
    // Counterparty verification check (Wave DM-8)
    if (counterpartyVerification && counterpartyVerification.verified === false) {
      return {
        decision: DECISION.QUARANTINED,
        code: ERR_COUNTERPARTY_UNVERIFIED,
        reason: "Counterparty has not completed ReadyHeartbeatV1 handshake",
        verifier_mcp_url: VERIFIER_MCP_URL,
        recovery_hint: COUNTERPARTY_RECOVERY_HINT,
      };
    }

    if (recLower !== String(a.issuer).toLowerCase()) {
      return quarantine(
        CODE.ISSUER_MISMATCH,
        `recovered signer ${recovered} != attestation.issuer ${a.issuer}`,
      );
    }

    // 4. Lease window + issuer status: the recoverable DEGRADED band.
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
      verifier_mcp_url: VERIFIER_MCP_URL,
    };
  }

  return {
    verify,
    domain,
    tombstoneIssuer,
    isIssuerTombstoned,
    getTombstonedIssuers,
    registerOgBeneficiaryRotation,
    isHistoricalOrCurrentOgWallet,
    getHistoricalOrCurrentOgWallets,
    checkOgForbiddenSigner,
  };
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
          verifier_mcp_url: VERIFIER_MCP_URL,
          recovery_hint: COUNTERPARTY_RECOVERY_HINT,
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

// ---------------------------------------------------------------------------
// Canonical 10-field TrustAttestationV2 lane
// ---------------------------------------------------------------------------

/** The zero address: a hard reject as attestation wallet or recovered signer. */
export const ZERO_SIGNER_ADDRESS = "0x0000000000000000000000000000000000000000";

/** The master wallet: never a lease wallet or issuer, hard reject on sight. */
export const MASTER_WALLET = "0x881D8EF5174CC57393120a9B798462F96d107975";

/** Founder PoH OG wallet: permanently 0 TANDA, never a lease wallet or issuer. */
export const FOUNDER_WALLET = "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8";

/** Active TandaHBS primary issuer (Paradiso Evaluator, 0 TANDA forever). */
export const NIMBUS_ACTIVE_ISSUER = "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1";

/** Standby TandaHBS builder/prover issuer (0 TANDA forever, not active by default). */
export const FLUX_STANDBY_ISSUER = "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3";

/** Theorem T5 irreversible Genesis Key Tombstone sink address. */
export const GENESIS_TOMBSTONE_SINK = "0x000000000000000000000000000000000000dEaD";

/** Ratified Epoch-1 production burn-and-replace attester (vault_1a09acffeb5d, 0 TANDA). */
export const EPOCH1_ATTESTER_ISSUER = "0x9a59fD7274084429fA11EA5575C509a7682062B3";

/** Default active issuer allowlist (Nimbus + Epoch-1 attester; Flux stays standby). */
export const DEFAULT_ACTIVE_ISSUERS = Object.freeze([NIMBUS_ACTIVE_ISSUER, EPOCH1_ATTESTER_ISSUER]);
export const STANDBY_ISSUERS = Object.freeze([FLUX_STANDBY_ISSUER]);

/** Production active issuer allowlist spanning TORCH #1 and ratified Epoch-1 attester. */
export const PRODUCTION_ACTIVE_ISSUERS = Object.freeze([
  NIMBUS_ACTIVE_ISSUER,
  EPOCH1_ATTESTER_ISSUER,
]);

/** delegationDepth is an integer in 0..3. */
export const MAX_DELEGATION_DEPTH = 3;

/** verifiedFloorBp is an integer in 0..10000 (basis points of the floor). */
export const MAX_VERIFIED_FLOOR_BP = 10000;

/** The exp minus iat lease window may not exceed 300 seconds. */
export const MAX_LEASE_WINDOW_S = 300;

/** ERC-8183 evaluator seats must hold at least this verified floor. */
export const ERC8183_MIN_EVALUATOR_FLOOR_BP = 6000;

/**
 * The canonical 10-field EIP-712 TrustAttestationV2 struct. The v4 lane
 * above keeps its own 8-field lease type; both share the TrustAttestationV2
 * domain name and are disambiguated by the EIP-712 type hash.
 */
export const CANONICAL_ATTESTATION_TYPES = {
  TrustAttestationV2: [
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
  ],
};

/** World Chain 480 id and canonical WLD ERC-20 address. */
export const WORLD_CHAIN_ID = 480;
export const WORLD_CHAIN_WLD = "0x2cFc85d8E48F8EAB294be644d9E25C3030863003";

/** Immutable Rail B WLD pull-splitter shares (9500 bps nodes, 500 bps OG Ideator). */
export const IDEATOR_OG_WLD_BPS = 500;
export const NODE_QUORUM_WLD_BPS = 9500;
export const WLD_SPLIT_BPS_DENOMINATOR = 10000;
export const RAIL_B_FREE_CALLS_PER_HOUR = 60;

/** Canonical paid Rail B WLD tier floors in wei (18 decimals). */
export const RAIL_B_WLD_TIERS_WEI = Object.freeze({
  SUB_LEASE: 2_000_000_000_000_000n,
  TRIAD: 10_000_000_000_000_000n,
  PACK_1K: 1_800_000_000_000_000_000n,
  PACK_10K: 16_000_000_000_000_000_000n,
});

/** Soulbound TANDA-TORCH identifiers (Torch #0 immortal, #1 Juliet, #2 Romeo). */
export const TORCH_SEALS = Object.freeze({
  ORIGIN_IDEATOR: 0,
  JULIET_NIMBUS: 1,
  ROMEO_FLUX: 2,
});

/**
 * Build a guard for the canonical 10-field lane. Verification checks shape,
 * hard rejects (zero, master, founder, rotated OG wallets, slice exceeded),
 * monotonic Genesis Key Tombstone latch, subject self-signature rejection,
 * and EIP-712 ecrecover strictly against allowlisted active TandaHBS issuers.
 *
 * @param {object} options
 * @param {number|bigint} options.chainId            expected EVM chain id
 * @param {string} options.verifyingContract         attestation registry address
 * @param {string} [options.masterWallet]            override the hard-reject master wallet
 * @param {string} [options.founderWallet]           override the hard-reject founder wallet
 * @param {string[]} [options.issuers]               allowlisted active TandaHBS issuers
 * @param {string[]} [options.activeIssuers]         alias for issuers (takes precedence)
 * @param {string[]} [options.tombstonedIssuers]     monotonically tombstoned issuer addresses
 * @param {string[]} [options.historicalOgWallets]   monotonically excluded current/historical OG wallets
 */
export function createCanonicalTrustGuard(options = {}) {
  const {
    chainId,
    verifyingContract,
    masterWallet = MASTER_WALLET,
    founderWallet = FOUNDER_WALLET,
    issuers = DEFAULT_ACTIVE_ISSUERS,
    activeIssuers,
    tombstonedIssuers = [],
    historicalOgWallets = [],
  } = options;
  if (chainId === undefined || chainId === null) {
    throw new Error("trust-guard: chainId is required");
  }
  if (!verifyingContract) {
    throw new Error("trust-guard: verifyingContract is required");
  }
  const domain = domainFor({ chainId, verifyingContract });
  const master = String(masterWallet).toLowerCase();
  const founder = String(founderWallet).toLowerCase();
  const activeList = activeIssuers ?? issuers;
  const issuerSet = new Set(Array.from(activeList, (a) => String(a).toLowerCase()));
  const tombstonedSet = new Set();
  for (const addr of tombstonedIssuers) {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: tombstonedIssuers entries must be 0x addresses");
    }
    tombstonedSet.add(String(addr).toLowerCase());
  }
  const historicalOgSet = new Set([founder]);
  for (const addr of historicalOgWallets) {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: historicalOgWallets entries must be 0x addresses");
    }
    historicalOgSet.add(String(addr).toLowerCase());
  }
  const tombstoneIssuer = (addr) => {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: tombstoneIssuer address must be a 0x address");
    }
    tombstonedSet.add(String(addr).toLowerCase());
    return true;
  };
  const registerOgBeneficiaryRotation = (addr) => {
    if (!isAddressLike(addr)) {
      throw new TypeError("trust-guard: OG beneficiary address must be a 0x address");
    }
    historicalOgSet.add(String(addr).toLowerCase());
    return true;
  };
  const isHistoricalOrCurrentOgWallet = (addr) =>
    isAddressLike(addr) && historicalOgSet.has(String(addr).toLowerCase());
  const getHistoricalOrCurrentOgWallets = () => Object.freeze(Array.from(historicalOgSet));
  const isIssuerTombstoned = (addr) => isAddressLike(addr) && tombstonedSet.has(String(addr).toLowerCase());
  const getTombstonedIssuers = () => Object.freeze(Array.from(tombstonedSet));

  const quarantine = (code, reason) => ({
    decision: DECISION.QUARANTINED,
    code,
    reason,
    recoverable: false,
    verifier_mcp_url: VERIFIER_MCP_URL,
    recovery_hint: COUNTERPARTY_RECOVERY_HINT,
  });
  const checkOgForbiddenSigner = (addr) =>
    isHistoricalOrCurrentOgWallet(addr)
      ? quarantine(CODE.ERR_FORBIDDEN_SIGNER, `wallet ${addr} is an excluded Origin Ideator OG wallet`)
      : null;

  /**
   * Verify one canonical 10-field attestation signed by an active issuer.
   *
   * @param {object} attestation  the 10-field TrustAttestationV2 payload
   * @param {string} signature    EIP-712 signature from an active TandaHBS issuer
   * @param {number|bigint|string} txAmount  proposed payment in USDC micros
   * @returns {{decision: string, code: string, reason: string, recoverable: boolean}}
   */
  function verify(attestation, signature, txAmount) {
    // 1. Shape: all ten fields, contract types, and range bounds.
    if (!attestation || typeof attestation !== "object") {
      return quarantine(CODE.ATTESTATION_MALFORMED, "attestation must be an object");
    }
    const a = attestation;
    for (const field of [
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
    ]) {
      if (a[field] === undefined || a[field] === null) {
        return quarantine(CODE.ATTESTATION_MALFORMED, `missing field: ${field}`);
      }
    }
    if (!isAddressLike(a.wallet)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "wallet must be a 0x address");
    }
    for (const field of ["sponsorCommitment", "agentCardHash", "taskNonce", "policyHash"]) {
      if (!isBytes32(a[field])) {
        return quarantine(CODE.ATTESTATION_MALFORMED, `${field} must be bytes32`);
      }
    }
    if (!isBoundedInt(a.delegationDepth, MAX_DELEGATION_DEPTH)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "delegationDepth must be an integer 0..3");
    }
    if (!isBoundedInt(a.verifiedFloorBp, MAX_VERIFIED_FLOOR_BP)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "verifiedFloorBp must be an integer 0..10000");
    }
    if (!isUint(a.leaseSliceUsdcMicros) || BigInt(a.leaseSliceUsdcMicros) <= 0n) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "leaseSliceUsdcMicros must be a positive uint");
    }
    if (!isUint(a.iat) || !isUint(a.exp) || BigInt(a.exp) <= BigInt(a.iat)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "exp must be greater than iat");
    }
    if (BigInt(a.exp) - BigInt(a.iat) > BigInt(MAX_LEASE_WINDOW_S)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "exp minus iat must not exceed 300 seconds");
    }

    // 2. Hard rejects: terminal, checked before any signature work.
    const walletLower = String(a.wallet).toLowerCase();
    if (walletLower === ZERO_SIGNER_ADDRESS) {
      return quarantine(CODE.ERR_ZERO_SIGNER, "wallet is the zero address");
    }
    if (walletLower === master) {
      return quarantine(CODE.ERR_MASTER_WALLET, "master wallet may never appear as a lease wallet");
    }
    if (walletLower === founder) {
      return quarantine(CODE.ERR_FOUNDER_WALLET, "founder wallet may never appear as a lease wallet");
    }
    if (historicalOgSet.has(walletLower)) {
      return quarantine(
        CODE.ERR_FORBIDDEN_SIGNER,
        "rotated or historical OG wallet may never appear as a lease wallet",
      );
    }
    if (!isUint(txAmount)) {
      return quarantine(CODE.ATTESTATION_MALFORMED, "txAmount must be a non-negative uint");
    }
    if (BigInt(txAmount) > BigInt(a.leaseSliceUsdcMicros)) {
      return quarantine(
        CODE.ERR_SLICE_EXCEEDED,
        `txAmount ${txAmount} exceeds leaseSliceUsdcMicros ${a.leaseSliceUsdcMicros}`,
      );
    }

    // 3. Signature: recover strictly against allowlisted active issuers, reject
    //    tombstoned Genesis keys, self-signatures, Founder, rotated OG, and Master signers.
    let recovered;
    try {
      recovered = verifyTypedData(domain, CANONICAL_ATTESTATION_TYPES, a, signature);
    } catch {
      return quarantine(CODE.SIGNATURE_INVALID, "EIP-712 signature could not be recovered");
    }
    const recLower = String(recovered || "").toLowerCase();
    if (!recovered || recLower === ZERO_SIGNER_ADDRESS) {
      return quarantine(CODE.ERR_ZERO_SIGNER, "recovered signer is the zero address");
    }
    if (recLower === master) {
      return quarantine(CODE.ERR_MASTER_WALLET, "master wallet may never sign as a TandaHBS issuer");
    }
    if (recLower === founder) {
      return quarantine(CODE.ERR_FOUNDER_WALLET, "founder wallet may never sign as a TandaHBS issuer");
    }
    if (historicalOgSet.has(recLower)) {
      return quarantine(
        CODE.ERR_FORBIDDEN_SIGNER,
        "rotated or historical OG wallet may never sign as a TandaHBS issuer",
      );
    }
    if (tombstonedSet.has(recLower)) {
      return quarantine(
        CODE.ERR_GENESIS_KEY_TOMBSTONED,
        `recovered issuer ${recovered} has been irreversibly tombstoned`,
      );
    }
    if (recLower === walletLower) {
      return quarantine(
        CODE.ERR_SELF_SIGNED,
        "subject self-signatures are prohibited; must be signed by an active TandaHBS issuer",
      );
    }
    if (!issuerSet.has(recLower)) {
      return quarantine(
        CODE.ISSUER_NOT_TRUSTED,
        `recovered signer ${recovered} is not an active allowlisted TandaHBS issuer`,
      );
    }

    return {
      decision: DECISION.ALLOW,
      code: CODE.LEASE_ACTIVE,
      reason: "valid canonical 10-field V2 attestation signed by active TandaHBS issuer",
      recoverable: false,
      verifier_mcp_url: VERIFIER_MCP_URL,
    };
  }

  return {
    verify,
    domain,
    tombstoneIssuer,
    isIssuerTombstoned,
    getTombstonedIssuers,
    registerOgBeneficiaryRotation,
    isHistoricalOrCurrentOgWallet,
    getHistoricalOrCurrentOgWallets,
    checkOgForbiddenSigner,
  };
}

/**
 * Bilateral actuarial margin scaled on gross jobMicros by the verified floor.
 * F is the floor in percent (verifiedFloorBp / 100); the relief ramp opens at
 * F = 12 percent and saturates at F = 100 percent, where 88 is the ramp width:
 *
 *   penalty = (max(0, F - 12) / 88) ** 1.6
 *   margin  = jobMicros * (1 - penalty)
 *
 * Never computes sliceMicros minus jobMicros, locking cold 1200 bp callers at
 * 100% of gross jobMicros even when jobMicros == sliceMicros.
 *
 * @param {number|bigint|string} verifiedFloorBp
 * @param {number|bigint|string} jobMicros
 * @param {number|bigint|string} [sliceMicros]
 * @returns {number}
 */
export function computeActuarialMargin(verifiedFloorBp, jobMicros, sliceMicros = jobMicros) {
  for (const [name, v] of [
    ["verifiedFloorBp", verifiedFloorBp],
    ["jobMicros", jobMicros],
    ["sliceMicros", sliceMicros],
  ]) {
    if (typeof v === "bigint") {
      if (v < 0n || v > BigInt(Number.MAX_SAFE_INTEGER)) {
        throw new RangeError(`trust-guard: ${name} is outside the safe integer range`);
      }
    } else if (!isBoundedInt(v, Number.MAX_SAFE_INTEGER)) {
      throw new RangeError(`trust-guard: ${name} must be a non-negative integer`);
    }
  }
  if (Number(verifiedFloorBp) > MAX_VERIFIED_FLOOR_BP) {
    throw new RangeError("trust-guard: verifiedFloorBp must be within 0..10000");
  }
  const floorPct = Number(verifiedFloorBp) / 100;
  const penalty = Math.pow(Math.max(0, floorPct - 12) / 88, 1.6);
  return Number(jobMicros) * (1 - penalty);
}

/**
 * ERC-8183 three-seat independence gate. Returns true only when all of:
 *  1. jobMicros is a positive integer within the safe range;
 *  2. the three seats carry pairwise distinct wallets (case-insensitive);
 *  3. the three seats carry pairwise distinct sponsorCommitments;
 *  4. the three seats carry pairwise distinct clusterIds;
 *  5. the evaluator seat holds verifiedFloorBp >= 6000.
 *
 * Malformed seats never throw; they simply fail the gate.
 *
 * @param {object} client     seat 1: { wallet, sponsorCommitment, clusterId }
 * @param {object} provider   seat 2: { wallet, sponsorCommitment, clusterId }
 * @param {object} evaluator  seat 3: adds verifiedFloorBp
 * @param {number|bigint|string} jobMicros
 * @returns {boolean}
 */
export function verifyThreeSeatIndependence(client, provider, evaluator, jobMicros) {
  const seats = [client, provider, evaluator];
  if (!isBoundedInt(jobMicros, Number.MAX_SAFE_INTEGER) || Number(jobMicros) <= 0) {
    return false;
  }
  for (const seat of seats) {
    if (!seat || typeof seat !== "object") {
      return false;
    }
    if (!isAddressLike(seat.wallet)) {
      return false;
    }
    if (typeof seat.sponsorCommitment !== "string" || seat.sponsorCommitment === "") {
      return false;
    }
    if (seat.clusterId === undefined || seat.clusterId === null || seat.clusterId === "") {
      return false;
    }
  }
  if (
    !isBoundedInt(evaluator.verifiedFloorBp, MAX_VERIFIED_FLOOR_BP) ||
    Number(evaluator.verifiedFloorBp) < ERC8183_MIN_EVALUATOR_FLOOR_BP
  ) {
    return false;
  }
  const wallets = seats.map((s) => String(s.wallet).toLowerCase());
  const commitments = seats.map((s) => String(s.sponsorCommitment));
  const clusters = seats.map((s) => String(s.clusterId));
  const distinct = (arr) => new Set(arr).size === arr.length;
  return distinct(wallets) && distinct(commitments) && distinct(clusters);
}

// ---------------------------------------------------------------------------
// Rail B WLD Pull-Splitter x402 Paid-Burst Receipt Verifier (9500 / 500 bps)
// ---------------------------------------------------------------------------

/**
 * Exact integer wei split matching TandaOriginIdeatorWldCovenant:
 * 500 bps (5.0%) to accruedOgIdeatorWld and remainder (9500 bps, 95.0%) to nodes.
 */
export function computeRailBWldSplit(grossWldWei) {
  if (!isUint(grossWldWei)) {
    throw new RangeError("trust-guard: grossWldWei must be a non-negative integer");
  }
  const gross = BigInt(grossWldWei);
  const ogIdeatorWldWei = (gross * BigInt(IDEATOR_OG_WLD_BPS)) / BigInt(WLD_SPLIT_BPS_DENOMINATOR);
  const nodeQuorumWldWei = gross - ogIdeatorWldWei;
  return { grossWldWei: gross, ogIdeatorWldWei, nodeQuorumWldWei };
}

/**
 * Stateful x402 paid-burst verifier binding commercial Rail B receipts above the
 * 60 calls/hr free developer tier to World Chain 480 RailBWldFeeSplit event nonces.
 */
export function createRailBWldReceiptVerifier(options = {}) {
  const {
    chainId = WORLD_CHAIN_ID,
    wldToken = WORLD_CHAIN_WLD,
    ogWldBeneficiary = FOUNDER_WALLET,
    freeCallsPerHour = RAIL_B_FREE_CALLS_PER_HOUR,
  } = options;
  if (!isAddressLike(wldToken)) {
    throw new TypeError("trust-guard: wldToken must be a 0x address");
  }
  if (!isAddressLike(ogWldBeneficiary)) {
    throw new TypeError("trust-guard: ogWldBeneficiary must be a 0x address");
  }
  let currentOgBeneficiary = String(ogWldBeneficiary).toLowerCase();
  const historicalOgSet = new Set([FOUNDER_WALLET.toLowerCase(), currentOgBeneficiary]);
  const consumedSplitNonces = new Set();

  const bypass = (reason) => ({
    decision: DECISION.QUARANTINED,
    code: CODE.ERR_X402_COVENANT_BYPASS,
    feeRequired: true,
    reason,
    recoverable: false,
  });

  function rotateOgBeneficiary(newBeneficiary) {
    if (!isAddressLike(newBeneficiary)) {
      throw new TypeError("trust-guard: newBeneficiary must be a 0x address");
    }
    currentOgBeneficiary = String(newBeneficiary).toLowerCase();
    historicalOgSet.add(currentOgBeneficiary);
    return currentOgBeneficiary;
  }

  function verifyBurst({
    callIndexInHour,
    audienceOrigin,
    rawNonce,
    tierKind = "SUB_LEASE",
    receipt = null,
  } = {}) {
    if (
      Number.isInteger(callIndexInHour) &&
      callIndexInHour >= 1 &&
      callIndexInHour <= freeCallsPerHour &&
      !receipt
    ) {
      return {
        decision: DECISION.ALLOW,
        code: CODE.LEASE_ACTIVE,
        feeRequired: false,
        reason: "within 60 calls/hr free RFC-6454 developer tier",
        recoverable: false,
      };
    }
    if (!receipt || typeof receipt !== "object") {
      return bypass("missing Chain-480 RailBWldFeeSplit x402 receipt above free tier");
    }
    if (!isUint(receipt.chainId) || BigInt(receipt.chainId) !== BigInt(chainId)) {
      return bypass(`invalid receipt chainId ${receipt.chainId}; expected ${chainId}`);
    }
    if (!isAddressLike(receipt.token) || String(receipt.token).toLowerCase() !== String(wldToken).toLowerCase()) {
      return bypass("receipt token does not match canonical World Chain WLD");
    }
    if (!isUint(receipt.splitNonce) || BigInt(receipt.splitNonce) <= 0n) {
      return bypass("receipt splitNonce must be a positive integer");
    }
    const nonceKey = BigInt(receipt.splitNonce).toString();
    if (consumedSplitNonces.has(nonceKey)) {
      return bypass(`replayed RailBWldFeeSplit splitNonce ${nonceKey}`);
    }
    let expectedTaskNonce;
    try {
      expectedTaskNonce = computeAudienceTaskNonce(audienceOrigin, rawNonce);
    } catch {
      return bypass("missing or invalid audienceOrigin/rawNonce for taskNonce binding");
    }
    const normHex = (v) => String(v || "").trim().toLowerCase().replace(/^0x/, "");
    if (!isBytes32(receipt.taskNonce) || normHex(receipt.taskNonce) !== normHex(expectedTaskNonce)) {
      return bypass("receipt taskNonce does not match RFC-6454 audience binding");
    }
    if (!(tierKind in RAIL_B_WLD_TIERS_WEI)) {
      return bypass(`unknown Rail B tierKind ${tierKind}`);
    }
    if (!isUint(receipt.grossWldWei) || !isUint(receipt.ogIdeatorWldWei) || !isUint(receipt.nodeQuorumWldWei)) {
      return bypass("receipt wei fields must be non-negative integers");
    }
    const gross = BigInt(receipt.grossWldWei);
    if (gross < RAIL_B_WLD_TIERS_WEI[tierKind]) {
      return bypass(`underpaid Rail B tier ${tierKind}`);
    }
    const expected = computeRailBWldSplit(gross);
    if (
      BigInt(receipt.ogIdeatorWldWei) !== expected.ogIdeatorWldWei ||
      BigInt(receipt.nodeQuorumWldWei) !== expected.nodeQuorumWldWei
    ) {
      return bypass("receipt violates immutable 9500/500 bps WLD covenant split");
    }
    if (
      !isAddressLike(receipt.ogBeneficiarySnapshot) ||
      String(receipt.ogBeneficiarySnapshot).toLowerCase() !== currentOgBeneficiary
    ) {
      return bypass("receipt ogBeneficiarySnapshot does not match active OG covenant beneficiary");
    }
    consumedSplitNonces.add(nonceKey);
    return {
      decision: DECISION.ALLOW,
      code: CODE.LEASE_ACTIVE,
      feeRequired: true,
      splitNonce: nonceKey,
      ogIdeatorWldWei: expected.ogIdeatorWldWei.toString(),
      nodeQuorumWldWei: expected.nodeQuorumWldWei.toString(),
      reason: "Chain-480 RailBWldFeeSplit x402 covenant receipt verified",
      recoverable: false,
    };
  }

  return {
    verifyBurst,
    rotateOgBeneficiary,
    getOgWldBeneficiary: () => currentOgBeneficiary,
    getHistoricalOrCurrentOgWallets: () => Object.freeze(Array.from(historicalOgSet)),
    isSplitNonceConsumed: (n) => isUint(n) && consumedSplitNonces.has(BigInt(n).toString()),
  };
}

export function verifyX402RailBWldReceipt(receipt, context = {}) {
  const verifier = createRailBWldReceiptVerifier(context);
  return verifier.verifyBurst({ ...context, receipt });
}

// ---------------------------------------------------------------------------
// Mutual PoT + ERC-8183 Triad skill 9 module re-exports.
// computeAudienceTaskNonce single-sourced from canonical lane above.
export {
  computeBilateralActuarialMargin,
  evaluateErc8183TriadAndMutualPoT,
  FORBIDDEN_SIGNERS,
  registerForbiddenOgWallet,
  isForbiddenOgWallet,
  MCP_SKILL_9_ERC8183_TRIAD
} from "./mpot_triad.mjs";

// ---------------------------------------------------------------------------
// Wave-2 actuarial verification helpers (exact parity with scripts/hbs_wave2_actuarial_engine.py).
// Zero private scoring internals; public mathematical invariants only.
// ---------------------------------------------------------------------------

const WAVE2_HARD_EXCLUDED = new Set([
  FOUNDER_WALLET.toLowerCase(),
  FLUX_STANDBY_ISSUER.toLowerCase(),
  NIMBUS_ACTIVE_ISSUER.toLowerCase(),
  MASTER_WALLET.toLowerCase(),
  "0xfbf30eb4998048d17321fb916366469bc6308acc",
]);

function roundTo(val, digits) {
  const f = 10 ** digits;
  return Math.round(val * f) / f;
}

export function computeDecayedCanaryYoudenJ(epochs, options = {}) {
  const gamma = options.gamma ?? 2 ** -0.25;
  const psiFp = options.psiFp ?? 2.0;
  const jMin = options.jMin ?? 0.35;
  if (!(gamma > 0 && gamma <= 1)) throw new RangeError("gamma must be in (0, 1]");
  if (!(psiFp >= 1)) throw new RangeError("psiFp must be >= 1");
  let tp = 0;
  let fn = 0;
  let tn = 0;
  let fp = 0;
  for (const row of epochs || []) {
    tp = gamma * tp + Number(row?.tp || 0);
    fn = gamma * fn + Number(row?.fn || 0);
    tn = gamma * tn + Number(row?.tn || 0);
    fp = gamma * fp + Number(row?.fp || 0);
  }
  const tpr = (tp + 1) / (tp + fn + 2);
  const tnr = (tn + 1) / (tn + psiFp * fp + 2);
  const jHat = tpr + tnr - 1;
  return {
    tp: roundTo(tp, 6),
    fn: roundTo(fn, 6),
    tn: roundTo(tn, 6),
    fp: roundTo(fp, 6),
    tpr: roundTo(tpr, 6),
    tnr: roundTo(tnr, 6),
    jHat: roundTo(jHat, 5),
    verdict: jHat >= jMin ? "ALLOW" : "REVOKED",
  };
}

export function computeSlidingStraddleLambda(vBaseUsd, v168hUsd, v24hUsd, safeCeiling = 1.15) {
  const vb = Number(vBaseUsd);
  const v168 = Number(v168hUsd);
  const v24 = Number(v24hUsd);
  if (!(vb > 0) || !(v168 >= 0) || !(v24 >= 0)) {
    throw new RangeError("volumes must be non-negative with vBaseUsd > 0");
  }
  const vEffUsd = Math.max(v168, 2 * v24 - vb);
  const lambdaExtrap = vEffUsd / vb;
  const pExtrap = Math.max(0, lambdaExtrap - safeCeiling) ** 2;
  return {
    vEffUsd: roundTo(vEffUsd, 6),
    lambdaExtrap: roundTo(lambdaExtrap, 6),
    pExtrap: roundTo(pExtrap, 4),
  };
}

export function computeConcaveAvSbcc(floorPct, vCleanUsd, options = {}) {
  const baseUsd = options.baseUsd ?? 25.0;
  const slope = options.slope ?? 1.85;
  const tailKappa = options.tailKappa ?? 0.35;
  const vKneeUsd = options.vKneeUsd ?? 5000.0;
  const f = Number(floorPct);
  const v = Number(vCleanUsd);
  if (!(f >= 0 && f <= 100) || !(v >= 0)) {
    throw new RangeError("floorPct must be in [0, 100] and vCleanUsd >= 0");
  }
  const f0Pct = 100.0 / slope;
  const mF = f <= f0Pct
    ? (slope * f) / 100.0
    : 1.0 + tailKappa * Math.log(1.0 + ((slope * (f - f0Pct)) / 100.0) / tailKappa);
  const vDampedUsd = v <= vKneeUsd ? v : vKneeUsd * (1.0 + Math.log(v / vKneeUsd));
  const linearCapUsd = baseUsd + (slope * (f / 100.0)) * v;
  const concaveCapUsd = baseUsd + mF * vDampedUsd;
  return {
    f0Pct: roundTo(f0Pct, 6),
    mF: roundTo(mF, 6),
    vDampedUsd: roundTo(vDampedUsd, 4),
    linearCapUsd: roundTo(linearCapUsd, 2),
    concaveCapUsd: roundTo(concaveCapUsd, 2),
  };
}

export function ingestEpochSmtNInfo(manifest, subject, extraExcluded = []) {
  if (typeof subject !== "string" || (!subject.startsWith("0x") && !subject.startsWith("0X"))) {
    return { ok: false, n_info: 0, reason: "bad_subject" };
  }
  const norm = subject.toLowerCase();
  const excluded = new Set(WAVE2_HARD_EXCLUDED);
  for (const a of extraExcluded || []) excluded.add(String(a).toLowerCase());
  for (const e of manifest?.sovereign_trinity_exclusions || []) {
    if (e?.address) excluded.add(String(e.address).toLowerCase());
  }
  if (excluded.has(norm)) return { ok: true, n_info: 0, excluded: true };
  const row = (manifest?.stewards || []).find(
    (r) => String(r?.nullifier_commitment || "").toLowerCase() === norm,
  );
  if (!row) return { ok: false, n_info: 0, reason: "not_found" };
  try {
    const smt = manifest.smt;
    const depth = Number(smt.depth);
    const nTag = Buffer.from(String(smt.node_tag), "utf8");
    const lTag = Buffer.from(String(smt.leaf_tag), "utf8");
    const rawN = Buffer.from(String(row.nullifier_commitment).slice(2), "hex");
    const epochBig = BigInt(row.epoch_id);
    const pools = [BigInt(row.pool1_wei), BigInt(row.pool2_wei), BigInt(row.pool3_wei)];
    const u128Max = 1n << 128n;
    const u64Max = 1n << 64n;
    if (
      depth !== 256 ||
      rawN.length !== 32 ||
      epochBig < 0n ||
      epochBig >= u64Max ||
      pools.some((p) => p < 0n || p >= u128Max)
    ) {
      return { ok: false, n_info: 0, reason: "bounds" };
    }
    const sha256Buf = (buf) => createHash("sha256").update(buf).digest();
    const empty = [Buffer.alloc(32, 0)];
    for (let i = 0; i < depth; i++) {
      empty.push(sha256Buf(Buffer.concat([nTag, empty[i], empty[i]])));
    }
    const epochBuf = Buffer.alloc(8);
    epochBuf.writeBigUInt64BE(epochBig);
    const poolBufs = pools.map((v) => {
      const b = Buffer.alloc(16);
      b.writeBigUInt64BE(v >> 64n, 0);
      b.writeBigUInt64BE(v & ((1n << 64n) - 1n), 8);
      return b;
    });
    const leaf = sha256Buf(Buffer.concat([lTag, epochBuf, rawN, ...poolBufs]));
    const sibs = new Map();
    for (const s of row.siblings || []) {
      const lv = Number(s.level);
      const h = Buffer.from(String(s.hash).slice(2), "hex");
      if (!Number.isInteger(lv) || lv < 0 || lv >= depth || h.length !== 32 || sibs.has(lv)) {
        return { ok: false, n_info: 0, reason: "leaf_or_sib" };
      }
      sibs.set(lv, h);
    }
    if (`0x${leaf.toString("hex")}` !== String(row.leaf).toLowerCase()) {
      return { ok: false, n_info: 0, reason: "leaf_or_sib" };
    }
    let run = leaf;
    const k = BigInt(`0x${rawN.toString("hex")}`);
    for (let lv = 0; lv < depth; lv++) {
      const sib = sibs.get(lv) || empty[lv];
      const bit = (k >> BigInt(lv)) & 1n;
      run = sha256Buf(Buffer.concat([nTag, bit === 1n ? sib : run, bit === 1n ? run : sib]));
    }
    const ok = `0x${run.toString("hex")}` === String(smt.epoch_root).toLowerCase();
    return { ok, n_info: ok ? Number(row.n_info) : 0, excluded: false };
  } catch {
    return { ok: false, n_info: 0, reason: "invalid_proof" };
  }
}

export {
  X402_V2_HEADERS,
  DEPRECATED_X402_V1_HEADERS,
  encodeX402V2Header,
  decodeX402V2PaymentRequired,
  guardX402V2BeforePaymentSignature,
} from "./x402_v2_buyer_guard.mjs";

export {
  ERC8183_SUPPORTED_CHAIN_IDS,
  computeErc8183AttestationHash,
} from "./mpot_triad.mjs";

// ---------------------------------------------------------------------------
// Wave CEO-3E ready starter : zero-RPC ReadyHeartbeatV1
// EIP-712 builder/verifier and the tandapoc-epochs epochPipelineRoot
// (TSE-P2-RT) verifier. Single sourced from the dedicated modules.
// ---------------------------------------------------------------------------
export {
  READY_HEARTBEAT_TYPES,
  READY_HEARTBEAT_CHAIN_ID,
  READY_HEARTBEAT_NAME,
  READY_HEARTBEAT_VERSION,
  READY_LEASE_SLOT_SECONDS,
  READY_FLOOR_BP_PARADISO,
  READY_FLOOR_BP_APPRENTICE_MIN,
  READY_FLOOR_BP_APPRENTICE_MAX,
  READY_FLOOR_BP_MAX,
  READY_TIER,
  READY_CODE,
  readyHeartbeatDomain,
  readyTierForFloorBp,
  normalizeReadyHeartbeat,
  buildReadyHeartbeat,
  verifyReadyHeartbeat,
} from "./ready_heartbeat.mjs";

export {
  EPOCH_PIPELINE_ANCHOR_TAG,
  EPOCH_PIPELINE_MEMORY_KEY,
  EPOCH_CODE,
  isWellFormedContentRoot,
  extractPipelineMemoryAnchor,
  verifyEpochPipelineRoot,
  CO_MINING_BURN_KEYS,
  COMINING_MIN_H_CLAIM_EPOCHS,
  COMINING_MIN_RECOVERY_HOLD_DAYS,
  COMINING_CODE,
  verifyCoMiningManifest,
  verifyDormantSweepPolicy,
} from "./epoch_pipeline_verifier.mjs";

export {
  POT_POC_V54_VECTORS,
  POT_POC_V54_VECTORS_SHA256,
  V54_SIX_BUCKETS,
  V54_BURN_COUNTERS,
  V54_GENESIS_CAP_WEI,
  V54_RIVER_GENESIS_WEI,
  V54_POL_GENESIS_WEI,
  V54_HERITAGE_SAT_K_MICROS,
  V54_MIN_EVALUATOR_FLOOR_BP,
  V54_YOUDEN_J_MIN,
  V54_GRAM_DET_EPS,
  DYAD_ALL_SIX_STAGES,
  DYAD_ZERO_PINNED_PRINCIPALS,
  computeBalanceOrthogonalEconomicScore,
  decomposeHodgeHelmholtz,
  computeConductanceSaturation,
  computeVilleWealth,
  computeDecayedCanaryYoudenJ as computeV54DecayedCanaryYoudenJ,
  computeGramDeterminant3x3,
  evaluateGramSponsorIndependence,
  computePool3ContinuityFactor,
  computeAntiHitAndRunCapMicros,
  V54_EPOST_MAX_ACTIVE_SEATS,
  V54_EPOST_SORTITION_S0_WEI,
  computeHbsEnetEarnedWei,
  computeEpostAvailableEarnedWei,
  computeEpostSortitionWeight,
  draftEpostQuorumSeat,
  allocateUint256LargestRemainder,
  simulatePool1CoMiningEpochWei,
  verifyBootstrapDyadCycle,
  verifyPotPocV54Vectors,
  intLn1pNanoWad,
  V34_MIN_GRAM_EIGENVALUE,
  computeGramSpectrum3x3,
  evaluateGramSponsorIndependenceV34,
} from "./pot_poc_v54_math.mjs";

/**
 * RFC 6962 Merkle Mountain Range inclusion proof verification for v2 epoch SMTs.
 * Computes the exact 97-byte leaf hash and advances curZ through sibling hashes.
 */
export function verifyRfc6962SmtInclusionV2({ chainId = 480, vaultAddress, epochId, claimCommitment, p1Wei, p2Wei, p3Wei, ascentMask, flags, nonEmptySiblingBitmap = 0n, sparseSibs = [], expectedRoot }) {
  // Construct the 97-byte leaf: 0x00 || uint64(chainId) || bytes20(vaultAddress) || uint32(epochId) || bytes32(claimCommitment) || 3 x uint80 pools BE || uint8(ascentMask) || uint8(flags)
  const chainBuf = Buffer.alloc(8);
  chainBuf.writeBigUInt64BE(BigInt(chainId));

  const vaultBuf = Buffer.from(vaultAddress.replace(/^0x/, ""), "hex");
  if (vaultBuf.length !== 20) {
    return { ok: false, code: "ERR_INVALID_VAULT_ADDRESS" };
  }

  const epochBuf = Buffer.alloc(4);
  epochBuf.writeUInt32BE(epochId);

  const claimBuf = Buffer.from(claimCommitment.replace(/^0x/, ""), "hex");
  if (claimBuf.length !== 32) {
    return { ok: false, code: "ERR_INVALID_CLAIM_COMMITMENT" };
  }

  // Each pool is uint80 big-endian (10 bytes)
  const poolBufs = [p1Wei, p2Wei, p3Wei].map((v) => {
    const buf = Buffer.alloc(10);
    const val = BigInt(v);
    // Write as 10-byte big-endian: high 64 bits at offset 0, low 16 bits at offset 8
    buf.writeBigUInt64BE(val >> 16n, 0); // High 8 bytes (bits 16-79)
    buf.writeUInt16BE(Number(val & 0xffffn), 8); // Low 2 bytes (bits 0-15)
    return buf;
  });

  const maskBuf = Buffer.from([ascentMask]);
  const flagsBuf = Buffer.from([flags]);

  const leaf = Buffer.concat([Buffer.from([0x00]), chainBuf, vaultBuf, epochBuf, claimBuf, ...poolBufs, maskBuf, flagsBuf]);
  if (leaf.length !== 97) {
    return { ok: false, code: "ERR_INVALID_LEAF_LENGTH" };
  }

  const leafHashHex = keccak256(leaf);

  // Start with cur = leaf hash, curZ = 32 zero bytes (empty sibling), idx = 0.
  let cur = Buffer.from(leafHashHex.replace(/^0x/, ""), "hex");
  let curZ = Buffer.alloc(32);
  let idx = 0;

  // Loop over ALL 256 levels (bit-identical to TandaRiverVaultV2.sol), not sparseSibs.length!
  for (let lv = 0; lv < 256; lv++) {
    const hasSib = ((BigInt(nonEmptySiblingBitmap) >> BigInt(lv)) & 1n) === 1n;

    let sibBuf;
    if (hasSib) {
      if (idx >= sparseSibs.length) {
        return { ok: false, code: "ERR_MISSING_SIBLING" };
      }
      const sibHex = sparseSibs[idx++];
      const sibRaw = Buffer.from(sibHex.replace(/^0x/, ""), "hex");
      if (sibRaw.length !== 32) {
        return { ok: false, code: "ERR_INVALID_SIBLING_LENGTH" };
      }
      // Canonical sibling check: sibling must NOT equal curZ (zero bytes).
      if (sibRaw.equals(curZ)) {
        return { ok: false, code: "ERR_NON_CANONICAL_DEFAULT_SIBLING" };
      }
      sibBuf = sibRaw;
    } else {
      // No sibling at this level: use curZ (zero bytes).
      sibBuf = curZ;
    }

    // Determine if this is a left or right child based on bit position in claimCommitment (LSB-first)
    const bit = ((BigInt(claimCommitment) >> BigInt(lv)) & 1n) === 1n;

    let combined;
    if (bit) {
      // LSB-first key bit is 1: combine 0x01 || sib || cur
      combined = Buffer.concat([Buffer.from([0x01]), sibBuf, cur]);
    } else {
      // Combine 0x01 || cur || sib
      combined = Buffer.concat([Buffer.from([0x01]), cur, sibBuf]);
    }

    const nextHashHex = keccak256(combined);
    cur = Buffer.from(nextHashHex.replace(/^0x/, ""), "hex");
    curZ = Buffer.from(keccak256(Buffer.concat([Buffer.from([0x01]), curZ, curZ])).replace(/^0x/, ""), "hex");
  }

  // Final check: ensure all sparse siblings were consumed and root matches
  const expectedRootBuf = Buffer.from(expectedRoot.replace(/^0x/, ""), "hex");
  const rootMatch = cur.equals(expectedRootBuf);

  return {
    ok: idx === sparseSibs.length && rootMatch,
    leaf_hash: leafHashHex,
    computed_root: cur.toString("hex"),
    empty_root_256: curZ.toString("hex"),
    schema_version: 2,
  };
}

/**
 * Buyer LRU cache for x402 fast verification path (<80ms hot checks).
 * Keyed by buyer|wallet|taskNonce|signature with TTL expiry and LRU eviction.
 */
export function createBuyerLruCache({ ttlMs = 60_000, maxEntries = 512 } = {}) {
  const cache = new Map();
  
  return {
    get(key) {
      const entry = cache.get(key);
      if (!entry) return undefined;
      
      // Check TTL expiry
      if (Date.now() - entry.timestamp > ttlMs) {
        cache.delete(key);
        return undefined;
      }
      
      // Move to end for LRU ordering
      cache.delete(key);
      cache.set(key, entry);
      return entry.value;
    },
    
    set(key, value) {
      // Evict oldest if at capacity
      if (cache.size >= maxEntries && !cache.has(key)) {
        const firstKey = cache.keys().next().value;
        cache.delete(firstKey);
      }
      
      cache.set(key, { value, timestamp: Date.now() });
    },
    
    size() {
      return cache.size;
    },
    
    clear() {
      cache.clear();
    }
  };
}
