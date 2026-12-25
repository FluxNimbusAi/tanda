/**
 * Manifest Doctor for TandaHBS Trust Guard
 * Offline zero-network validator for agent cards, attestations, heartbeats, and x402 headers.
 * Pure ESM, zero new dependencies. UTF-8 LF. 0 U+2014/U+2013.
 */

export const PROTOCOL_VERSION = "1.0.1";
export const MAX_LEASE_TTL_SEC = 300;
export const MIN_FLOOR_BP = 4500;
export const MAX_FLOOR_BP = 10000;
export const SLOT900S_MAX = 900;

const DASH_RE = /[\u2014\u2013]/; // U+2014 (em dash) and U+2013 (en dash)

/**
 * Diagnose a manifest or header payload offline.
 * @param {string} kind - One of: "agent_card", "trust_attestation", "ready_heartbeat", "x402_header"
 * @param {Object|string} payload - The payload to validate
 * @returns {Object} p1-doctor-report/v1 object
 */
export function diagnoseManifestOrHeader(kind, payload) {
  const errors = [];
  let pass_count = 0;
  let total_count = 0;

  // Check for forbidden Unicode dashes in string payloads
  if (typeof payload === "string" && DASH_RE.test(payload)) {
    errors.push({ message: "Payload contains forbidden Unicode dashes (U+2014 or U+2013)", hint: "Replace with ASCII hyphens" });
  }

  let result;
  switch (kind) {
    case "agent_card":
      result = validateAgentCard(payload);
      break;
    case "trust_attestation":
      result = validateTrustAttestation(payload);
      break;
    case "ready_heartbeat":
      result = validateReadyHeartbeat(payload);
      break;
    case "x402_header":
      result = validateX402Header(payload);
      break;
    default:
      throw new Error(`Unknown kind: ${kind}. Must be one of: agent_card, trust_attestation, ready_heartbeat, x402_header`);
  }

  total_count = result.total_count;
  pass_count = result.pass_count;
  errors.push(...result.errors);

  return {
    schema: "p1-doctor-report/v1",
    kind,
    ok: errors.length === 0,
    pass_count,
    total_count,
    errors,
    fix_hints: errors.map(e => e.hint).filter(Boolean),
    pii_bytes: 0,
  };
}

/**
 * Validate an Agent Card manifest.
 */
function validateAgentCard(card) {
  const errors = [];
  let pass_count = 0;
  let total_count = 0;

  // Check protocolVersion
  total_count++;
  if (card.protocolVersion === PROTOCOL_VERSION) {
    pass_count++;
  } else {
    errors.push({
      message: `protocolVersion must be ${PROTOCOL_VERSION}, got ${card.protocolVersion}`,
      hint: `Set protocolVersion to "${PROTOCOL_VERSION}"`,
    });
  }

  // Check skills array exists and is non-empty
  total_count++;
  if (Array.isArray(card.skills) && card.skills.length > 0) {
    pass_count++;
  } else {
    errors.push({
      message: "skills must be a non-empty array",
      hint: "Add at least one skill to the skills array",
    });
  }

  // Check jws_verification metadata (RFC 8785 JSON Canonicalization)
  total_count++;
  if (card.jws_verification && typeof card.jws_verification === "object") {
    // Check for required fields in JWS verification metadata
    const hasJwsFields = 
      typeof card.jws_verification.alg === "string" ||
      typeof card.jws_verification.kid === "string" ||
      typeof card.jws_verification.cert === "string";
    
    if (hasJwsFields) {
      pass_count++;
    } else {
      errors.push({
        message: "jws_verification missing required fields (alg, kid, or cert)",
        hint: "Add alg, kid, or cert field to jws_verification",
      });
    }
  } else {
    errors.push({
      message: "jws_verification object is required",
      hint: "Add jws_verification object with signing metadata",
    });
  }

  // Check for forbidden Unicode dashes in any string values
  total_count++;
  const cardStr = JSON.stringify(card);
  if (!DASH_RE.test(cardStr)) {
    pass_count++;
  } else {
    errors.push({
      message: "Agent card contains forbidden Unicode dashes (U+2014 or U+2013)",
      hint: "Replace all em/en dashes with ASCII hyphens",
    });
  }

  return { total_count, pass_count, errors };
}

/**
 * Validate a Trust Attestation.
 */
function validateTrustAttestation(attestation) {
  const errors = [];
  let pass_count = 0;
  let total_count = 0;

  // Check chainId is 480 (World Chain)
  total_count++;
  if (attestation.chainId === 480 || attestation.chain_id === 480) {
    pass_count++;
  } else {
    errors.push({
      message: `chainId must be 480, got ${attestation.chainId || attestation.chain_id}`,
      hint: "Set chainId to 480 for World Chain",
    });
  }

  // Check lease TTL <= 300 seconds
  total_count++;
  const ttl = attestation.leaseTtl ?? attestation.lease_ttl ?? attestation.ttl;
  if (typeof ttl === "number" && ttl > 0 && ttl <= MAX_LEASE_TTL_SEC) {
    pass_count++;
  } else {
    errors.push({
      message: `leaseTtl must be between 1 and ${MAX_LEASE_TTL_SEC} seconds, got ${ttl}`,
      hint: `Set leaseTtl to a value <= ${MAX_LEASE_TTL_SEC}`,
    });
  }

  // Check active issuer is non-empty
  total_count++;
  const issuer = attestation.activeIssuer ?? attestation.active_issuer ?? attestation.issuer;
  if (typeof issuer === "string" && issuer.trim().length > 0) {
    pass_count++;
  } else {
    errors.push({
      message: "activeIssuer must be a non-empty string",
      hint: "Provide a valid issuer identifier",
    });
  }

  // Check signature format (basic validation)
  total_count++;
  const signature = attestation.signature ?? attestation.sig;
  if (typeof signature === "string" && signature.length >= 64) {
    pass_count++;
  } else {
    errors.push({
      message: "signature must be a valid string (at least 64 characters)",
      hint: "Provide a valid cryptographic signature",
    });
  }

  return { total_count, pass_count, errors };
}

/**
 * Validate a Ready Heartbeat message.
 */
function validateReadyHeartbeat(heartbeat) {
  const errors = [];
  let pass_count = 0;
  let total_count = 0;

  // Check slot900s <= 900
  total_count++;
  const slot900s = heartbeat.slot900s ?? heartbeat.slot_900s;
  if (typeof slot900s === "number" && slot900s > 0 && slot900s <= SLOT900S_MAX) {
    pass_count++;
  } else {
    errors.push({
      message: `slot900s must be between 1 and ${SLOT900S_MAX}, got ${slot900s}`,
      hint: `Set slot900s to a value <= ${SLOT900S_MAX}`,
    });
  }

  // Check floorBp is between 4500 and 10000
  total_count++;
  const floorBp = heartbeat.floorBp ?? heartbeat.floor_bp;
  if (typeof floorBp === "number" && floorBp >= MIN_FLOOR_BP && floorBp <= MAX_FLOOR_BP) {
    pass_count++;
  } else {
    errors.push({
      message: `floorBp must be between ${MIN_FLOOR_BP} and ${MAX_FLOOR_BP}, got ${floorBp}`,
      hint: `Set floorBp to a value in range [${MIN_FLOOR_BP}, ${MAX_FLOOR_BP}]`,
    });
  }

  // Check signature is present
  total_count++;
  const signature = heartbeat.signature ?? heartbeat.sig;
  if (typeof signature === "string" && signature.length > 0) {
    pass_count++;
  } else {
    errors.push({
      message: "signature must be present and non-empty",
      hint: "Sign the heartbeat message",
    });
  }

  return { total_count, pass_count, errors };
}

/**
 * Validate an x402 V2 PAYMENT-REQUIRED header.
 */
function validateX402Header(headerInput) {
  const errors = [];
  let pass_count = 0;
  let total_count = 0;

  // Handle both raw Base64 string and headers object
  let rawB64 = null;
  
  if (typeof headerInput === "string") {
    rawB64 = headerInput.trim();
  } else if (headerInput && typeof headerInput === "object") {
    // Try to find PAYMENT-REQUIRED header (case-insensitive)
    const headers = headerInput;
    for (const [key, value] of Object.entries(headers)) {
      if (key.toLowerCase() === "payment-required") {
        rawB64 = String(value).trim();
        break;
      }
    }
    
    // Reject deprecated V1 X-PAYMENT header
    if (!rawB64) {
      for (const legacy of ["x-payment", "x-payment-response"]) {
        if (headers[legacy]) {
          errors.push({
            message: `Deprecated V1 header '${legacy}' found; use PAYMENT-REQUIRED (V2 Base64 JSON)`,
            hint: "Migrate to x402 V2 with PAYMENT-REQUIRED header",
          });
          return { total_count, pass_count, errors };
        }
      }
    }
  }

  if (!rawB64) {
    errors.push({
      message: "Missing PAYMENT-REQUIRED header or input",
      hint: "Provide a valid x402 V2 PAYMENT-REQUIRED header",
    });
    return { total_count, pass_count, errors };
  }

  // Decode Base64 JSON
  let parsed;
  try {
    const decoded = Buffer.from(rawB64, "base64").toString("utf8");
    parsed = JSON.parse(decoded);
  } catch (err) {
    errors.push({
      message: "Invalid Base64 JSON in PAYMENT-REQUIRED header",
      hint: "Ensure the header contains valid Base64-encoded JSON",
    });
    return { total_count, pass_count, errors };
  }

  // Check x402Version is 2
  total_count++;
  if (parsed.x402Version === 2) {
    pass_count++;
  } else {
    errors.push({
      message: `x402Version must be 2, got ${parsed.x402Version}`,
      hint: "Use x402 V2 protocol version",
    });
  }

  // Check accepts array exists and is non-empty
  total_count++;
  if (Array.isArray(parsed.accepts) && parsed.accepts.length > 0) {
    pass_count++;
  } else {
    errors.push({
      message: "accepts array must be present and non-empty",
      hint: "Add at least one payment accept option",
    });
    return { total_count, pass_count, errors };
  }

  // Validate each accept entry supports CAIP-2 networks
  const supportedNetworks = new Set([
    "eip155:8453", // Base USDC
    "eip155:480",  // World Chain USDC/WLD
  ]);

  let hasValidNetwork = false;
  let hasVerifierUrl = false;

  for (const accept of parsed.accepts) {
    const network = String(accept.network || "");
    if (supportedNetworks.has(network)) {
      hasValidNetwork = true;
    }

    // Check for verifier_mcp_url in extra.tandahbs
    const tandahbsExtra = accept.extra?.tandahbs || {};
    if (tandahbsExtra.verifier_mcp_url && typeof tandahbsExtra.verifier_mcp_url === "string") {
      hasVerifierUrl = true;
    }
  }

  total_count++;
  if (hasValidNetwork) {
    pass_count++;
  } else {
    errors.push({
      message: "No supported CAIP-2 network found (expected eip155:8453 or eip155:480)",
      hint: "Add accepts for Base USDC (eip155:8453) or World USDC/WLD (eip155:480)",
    });
  }

  total_count++;
  if (hasVerifierUrl) {
    pass_count++;
  } else {
    errors.push({
      message: "Missing verifier_mcp_url in accepts[].extra.tandahbs",
      hint: "Add verifier_mcp_url to each accept option's extra.tandahbs object",
    });
  }

  return { total_count, pass_count, errors };
}

/**
 * Helper: Check if a string contains forbidden Unicode dashes.
 * @param {string} str - String to check
 * @returns {boolean} True if contains U+2014 or U+2013
 */
export function hasForbiddenDashes(str) {
  return DASH_RE.test(String(str));
}

/**
 * Helper: Replace forbidden dashes with ASCII hyphens.
 * @param {string} str - String to sanitize
 * @returns {string} Sanitized string
 */
export function sanitizeDashes(str) {
  return String(str).replace(/[\u2014\u2013]/g, "-");
}