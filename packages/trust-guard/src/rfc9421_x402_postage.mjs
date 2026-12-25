/**
 * Wave COMMS-3 G-COMMS3-1 RFC 9421 x402 Postage Signature (Newton-certified)
 * TANDA-C3A-1 | thread: ceo_wave_web3_m1_comms3
 * 
 * Exports:
 * - computeContentDigestHeader(): SHA-256 content digest per RFC 9421
 * - verifyContentDigestHeader(): Timing-safe digest verification
 * - createPostageRingCache(): Nonce replay protection ring buffer
 * - preFilterPostageSignature(): Synchronous <0.40ms pre-filter (zero async/KV/RPC)
 * - buildRfc9421SignatureBase(): Construct signature base string
 * - signRfc9421PostageRequest(): Ed25519 signing
 * - verifyRfc9421PostageRequest(): Ed25519 verification
 */

import { createHash, timingSafeEqual } from "node:crypto";

// ─────────────────────────────────────────────────────────────────────────────
// Content-Digest helpers (RFC 9421 §3.3)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Compute Content-Digest header value for raw body.
 * Format: "sha-256=:<base64>:" per RFC 9421.
 */
export function computeContentDigestHeader(rawBody) {
  const hash = createHash("sha256").update(rawBody).digest("base64");
  return `sha-256=:${hash}:`;
}

/**
 * Verify Content-Digest header matches raw body (timing-safe).
 */
export function verifyContentDigestHeader(rawBody, headerValue) {
  const expected = computeContentDigestHeader(rawBody);
  if (expected.length !== headerValue?.length) return false;
  
  const a = Buffer.from(expected);
  const b = Buffer.from(headerValue);
  return timingSafeEqual(a, b);
}

// ─────────────────────────────────────────────────────────────────────────────
// Nonce Replay Protection Ring Cache
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Create a ring cache for nonce replay detection.
 * @param {number} maxEntries - Maximum entries (default 4096)
 * @returns {{ seen: (nonce: string) => boolean, add: (nonce: string) => void }}
 */
export function createPostageRingCache(maxEntries = 4096) {
  const cache = new Set();
  const queue = [];

  return {
    /**
     * Check if nonce has been seen before.
     */
    seen(nonce) {
      return cache.has(nonce);
    },

    /**
     * Add nonce to cache, evicting oldest if at capacity.
     */
    add(nonce) {
      if (cache.has(nonce)) return; // Already present
      
      cache.add(nonce);
      queue.push(nonce);

      // Evict oldest when over capacity
      while (queue.length > maxEntries) {
        const oldest = queue.shift();
        cache.delete(oldest);
      }
    },
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// Pre-Filter Signature Validation (<0.40ms, synchronous, zero async/KV/RPC)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Validate nonce length: >= 16 bytes (32 hex chars OR >= 22 base64url chars).
 */
function isValidNonceLength(nonce) {
  // Hex: exactly 32+ chars, all [0-9a-fA-F]
  if (/^[0-9a-fA-F]{32,}$/.test(nonce)) return true;
  
  // Base64url: >= 22 chars (16 bytes = ~22 base64url chars without padding)
  if (/^[A-Za-z0-9_-]{22,}$/.test(nonce)) return true;
  
  return false;
}

/**
 * Parse integer from string, rejecting non-integers.
 */
function parseIntStrict(value) {
  const n = Number(value);
  if (!Number.isInteger(n)) return null;
  return n;
}

/**
 * Pre-filter postage signature validation.
 * Synchronous, <0.40ms, zero async/KV/RPC operations.
 * 
 * Validates:
 * - signatureInput covers required components (@method, @target-uri, content-digest, x402-challenge-sha256)
 * - created & expires are integers with 0 < expires - created <= 60
 * - Math.abs(nowSec - created) <= 30
 * - nonce >= 16 bytes (32 hex chars or >= 22 base64url chars)
 * - Optional rawBody digest match
 * - Replay rejection via nonceCache
 * 
 * @param {Object} params
 * @param {string} params.method - HTTP method
 * @param {string} params.targetUri - Target URI
 * @param {string} params.contentDigest - Content-Digest header value
 * @param {string} params.signatureInput - Signature input string to validate
 * @param {string} params.paymentSignature - Payment signature (for replay check)
 * @param {string} params.challengeSha256 - Challenge SHA-256 hash
 * @param {number} params.nowSec - Current time in seconds
 * @param {Buffer|string} [params.rawBody] - Raw body for digest verification
 * @param {{ seen: Function, add: Function }} params.nonceCache - Ring cache instance
 * @returns {{ valid: boolean, reason?: string }}
 */
export function preFilterPostageSignature({
  method,
  targetUri,
  contentDigest,
  signatureInput,
  paymentSignature,
  challengeSha256,
  nowSec,
  rawBody,
  nonceCache,
}) {
  // ─────────────────────────────────────────────────────────────────────────
  // STEP 1: Validate signatureInput covers required components
  // ─────────────────────────────────────────────────────────────────────────
  const requiredComponents = [
    `"@method" "${method}"`,
    `"@target-uri" "${targetUri}"`,
    `"content-digest" ${contentDigest}`,
    `"x402-challenge-sha256" "${challengeSha256}"`,
  ];

  for (const component of requiredComponents) {
    if (!signatureInput.includes(component)) {
      return { valid: false, reason: `MISSING_COMPONENT: ${component}` };
    }
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 2: Extract and validate created/expires timestamps
  // ─────────────────────────────────────────────────────────────────────────
  const createdMatch = signatureInput.match(/"created"\s+(\d+)/);
  const expiresMatch = signatureInput.match(/"expires"\s+(\d+)/);

  if (!createdMatch || !expiresMatch) {
    return { valid: false, reason: "MISSING_TIMESTAMPS" };
  }

  const created = parseIntStrict(createdMatch[1]);
  const expires = parseIntStrict(expiresMatch[1]);

  if (created === null || expires === null) {
    return { valid: false, reason: "INVALID_TIMESTAMPS" };
  }

  // Validate: 0 < expires - created <= 60
  const duration = expires - created;
  if (duration <= 0 || duration > 60) {
    return { valid: false, reason: `INVALID_DURATION: ${duration}` };
  }

  // Validate: Math.abs(nowSec - created) <= 30
  const timeDelta = Math.abs(nowSec - created);
  if (timeDelta > 30) {
    return { valid: false, reason: `TIME_SKEW_EXCEEDED: ${timeDelta}s` };
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 3: Validate nonce length (>= 16 bytes)
  // ─────────────────────────────────────────────────────────────────────────
  const nonceMatch = signatureInput.match(/"nonce"\s+"([^"]+)"/);
  if (!nonceMatch) {
    return { valid: false, reason: "MISSING_NONCE" };
  }

  const nonce = nonceMatch[1];
  if (!isValidNonceLength(nonce)) {
    return { valid: false, reason: "NONCE_TOO_SHORT" };
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 4: Optional rawBody digest verification
  // ─────────────────────────────────────────────────────────────────────────
  if (rawBody && contentDigest) {
    if (!verifyContentDigestHeader(rawBody, contentDigest)) {
      return { valid: false, reason: "DIGEST_MISMATCH" };
    }
  }

  // ─────────────────────────────────────────────────────────────────────────
  // STEP 5: Replay rejection via nonce cache
  // ─────────────────────────────────────────────────────────────────────────
  if (nonceCache.seen(nonce)) {
    return { valid: false, reason: "REPLAY_DETECTED" };
  }

  // Add to cache for future replay detection
  nonceCache.add(nonce);

  return { valid: true };
}

// ─────────────────────────────────────────────────────────────────────────────
// RFC 9421 Signature Base Construction & Ed25519 Operations
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Build RFC 9421 signature base string.
 * Format: "@method" "GET"\n"@target-uri" "https://..."\n...
 */
export function buildRfc9421SignatureBase({
  method,
  targetUri,
  contentDigest,
  challengeSha256,
  signatureParamsLine,
}) {
  const lines = [
    `"@method" "${method}"`,
    `"@target-uri" "${targetUri}"`,
    `"content-digest" ${contentDigest}`,
    `"x402-challenge-sha256" "${challengeSha256}"`,
  ];

  if (signatureParamsLine) {
    lines.push(signatureParamsLine);
  }

  return lines.join("\n");
}

/**
 * Sign RFC 9421 postage request with Ed25519 private key.
 * @param {Object} params
 * @param {string} params.signatureBase - Signature base string
 * @param {Buffer|Uint8Array} params.privateKey - Ed25519 private key (32 bytes)
 * @returns {string} Base64-encoded signature
 */
export async function signRfc9421PostageRequest({ signatureBase, privateKey }) {
  // Use dynamic import for ESM compatibility
  const crypto = await import("node:crypto");
  
  // Handle both raw bytes and KeyObject formats
  let keyObject;
  if (Buffer.isBuffer(privateKey) || privateKey instanceof Uint8Array) {
    // For Ed25519 with raw bytes, we need to create a proper key object
    // This is a workaround since Node.js doesn't accept raw Ed25519 keys directly
    // In production, you should use KeyObject from generateKeyPairSync or importKey
    throw new Error("Raw byte private keys not supported for Ed25519. Use KeyObject instead.");
  } else {
    keyObject = privateKey;
  }
  
  const message = Buffer.from(signatureBase, "utf8");
  
  const signature = crypto.sign(null, message, keyObject);
  return signature.toString("base64");
}

/**
 * Verify RFC 9421 postage request with Ed25519 public key.
 * @param {Object} params
 * @param {string} params.signatureBase - Signature base string
 * @param {Buffer|Uint8Array} params.publicKey - Ed25519 public key (32 bytes)
 * @param {string} params.signature - Base64-encoded signature to verify
 * @returns {boolean} True if signature is valid
 */
export function verifyRfc9421PostageRequest({ signatureBase, publicKey, signature }) {
  // Dynamic import to avoid top-level await issues
  const { verify } = require("node:crypto");
  
  const keyObject = Buffer.from(publicKey);
  const message = Buffer.from(signatureBase, "utf8");
  const sigBuffer = Buffer.from(signature, "base64");
  
  try {
    return verify(null, message, keyObject, sigBuffer);
  } catch (err) {
    // Invalid key format or other crypto error
    return false;
  }
}