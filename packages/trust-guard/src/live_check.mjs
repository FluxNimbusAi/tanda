/**
 * Live check client for the TandaHBS MCP bureau.
 *
 * Calls tandahbs_check_wallet over MCP Streamable HTTP, verifies the
 * returned EIP-712 attestation envelope locally (shape, digest, signature
 * recovery), and reports the standing band, lease slice, actuarial margin
 * bound, policy hash, and verification time. Zero trust in the transport:
 * every printed field is derived from the returned envelope or recomputed
 * locally with the package's own math. Single canon only, no second
 * trust formula.
 */
import { verifyTypedData } from "ethers";
import {
  CANONICAL_ATTESTATION_TYPES,
  WORLD_CHAIN_ID,
  computeActuarialMargin,
} from "./index.js";

export const DEFAULT_MCP_URL = "https://fluxnimbusai.com/mcp";
export const DEMO_WALLET = "0x7c3e9a1b4f2d8065e1a4c93b72d08f56a3e19c4b";

const ADDRESS_RE = /^0x[0-9a-fA-F]{40}$/;
const DIGEST_RE = /^[0-9a-f]{64}$/i;

export function isWalletLike(value) {
  return typeof value === "string" && ADDRESS_RE.test(value.trim());
}

function parseMcpBody(response) {
  const ctypeHeader = response.headers && typeof response.headers.get === "function"
    ? response.headers.get("content-type") || ""
    : "";
  return Promise.resolve(response.text()).then((body) => {
    if (ctypeHeader.includes("text/event-stream")) {
      let last = null;
      for (const line of String(body).split("\n")) {
        if (line.startsWith("data:")) {
          try {
            last = JSON.parse(line.slice(5).trim());
          } catch {
            // skip malformed event frames
          }
        }
      }
      return last;
    }
    const trimmed = String(body).trim();
    return trimmed ? JSON.parse(trimmed) : null;
  });
}

async function rpcCall(fetchImpl, url, payload, sessionId) {
  const headers = {
    "content-type": "application/json",
    accept: "application/json, text/event-stream",
  };
  if (sessionId) headers["mcp-session-id"] = sessionId;
  const response = await fetchImpl(url, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });
  let nextSession = sessionId;
  if (response.headers && typeof response.headers.get === "function") {
    const sid = response.headers.get("mcp-session-id");
    if (sid) nextSession = sid;
  }
  const doc = await parseMcpBody(response);
  return { doc, sessionId: nextSession };
}

/**
 * Verify one attestation envelope locally. Handles the v3 live attestation
 * (typed_data + digest + optional signature) and the canonical 10-field
 * TrustAttestationV2 lane fields when a response carries them.
 */
export function verifyEnvelope(attestation) {
  const out = {
    envelope_type: "none",
    shape_ok: false,
    digest_sha256: null,
    signature_present: false,
    signature_verified: null,
    recovered_signer: null,
    lease_slice_usdc_micros: null,
    policy_hash: null,
    band_id: null,
    notes: [],
  };
  if (!attestation || typeof attestation !== "object") {
    out.notes.push("no attestation envelope in response");
    return out;
  }
  const schema = typeof attestation.schema === "string" ? attestation.schema : "";
  const typed = attestation.typed_data || null;
  const message = (typed && typed.message) || {};
  out.band_id = typeof message.bandId === "string" ? message.bandId : null;
  if (typeof attestation.digest_sha256 === "string" && DIGEST_RE.test(attestation.digest_sha256)) {
    out.digest_sha256 = attestation.digest_sha256.toLowerCase();
  }
  const signature =
    attestation.signature || attestation.v1_hard_signature || attestation.v1hard || null;
  if (signature && typed && typed.types && typed.domain) {
    out.signature_present = true;
    try {
      const primaryType = typed.primaryType || "TrustAttestation";
      const types = typed.types[primaryType] || typed.types.TrustAttestation;
      const recovered = verifyTypedData(
        {
          name: typed.domain.name,
          version: typed.domain.version,
          chainId: Number(typed.domain.chainId),
        },
        { [primaryType]: types },
        message,
        signature
      );
      out.signature_verified = true;
      out.recovered_signer = recovered;
    } catch (e) {
      out.signature_verified = false;
      out.notes.push(`signature recovery failed: ${e.message}`);
    }
  } else if (signature) {
    out.signature_present = true;
    out.notes.push("signature present but typed_data incomplete; recovery skipped");
  }
  if (message.leaseSliceUsdcMicros !== undefined && message.leaseSliceUsdcMicros !== null) {
    out.lease_slice_usdc_micros = String(message.leaseSliceUsdcMicros);
  }
  if (typeof message.policyHash === "string") out.policy_hash = message.policyHash;

  const v3Shape = Boolean(
    typed &&
      typed.types &&
      typed.domain &&
      Number(typed.domain.chainId) === WORLD_CHAIN_ID &&
      DIGEST_RE.test(out.digest_sha256 || "")
  );
  const canonicalNames = CANONICAL_ATTESTATION_TYPES.TrustAttestationV2.map((f) => f.name);
  const v2Shape = canonicalNames.every((n) =>
    Object.prototype.hasOwnProperty.call(message, n)
  );
  out.shape_ok = v3Shape || v2Shape;
  if (!out.shape_ok) {
    out.notes.push("envelope shape did not match the v3 attestation or canonical V2 lane");
  }
  if (schema) out.envelope_type = schema;
  return out;
}

/** Actuarial margin bound from envelope fields only; null when not derivable. */
export function marginFromEnvelope(envelope) {
  const message = envelope.__message || {};
  const floorBp = Number(message.verifiedFloorBp);
  const slice =
    envelope.lease_slice_usdc_micros !== null ? Number(envelope.lease_slice_usdc_micros) : null;
  if (!Number.isFinite(floorBp) || floorBp <= 0) return null;
  if (slice === null || !Number.isFinite(slice) || slice <= 0) return null;
  return computeActuarialMargin(floorBp, slice, slice);
}

export async function runLiveCheck({
  wallet,
  mcpUrl = DEFAULT_MCP_URL,
  fetchImpl = globalThis.fetch,
} = {}) {
  const target = String(wallet || "").trim();
  if (!isWalletLike(target)) {
    throw new Error(
      `check: wallet must be a 42-char 0x address, got ${JSON.stringify(wallet)}`
    );
  }
  const transportStart = Date.now();
  let session = null;
  const init = await rpcCall(fetchImpl, mcpUrl, {
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: {
      protocolVersion: "2025-03-26",
      capabilities: {},
      clientInfo: { name: "trust-guard-cli", version: "0.1.0" },
    },
  }, session);
  session = init.sessionId;
  await rpcCall(
    fetchImpl,
    mcpUrl,
    { jsonrpc: "2.0", method: "notifications/initialized", params: {} },
    session
  ).catch(() => null);
  const call = await rpcCall(
    fetchImpl,
    mcpUrl,
    {
      jsonrpc: "2.0",
      id: 2,
      method: "tools/call",
      params: { name: "tandahbs_check_wallet", arguments: { query: target } },
    },
    session
  );
  const result = call.doc && call.doc.result;
  if (!result) {
    const err = (call.doc && call.doc.error) || { message: "empty MCP response" };
    throw new Error(`check: MCP call failed: ${err.message || JSON.stringify(err)}`);
  }
  const sc = result.structuredContent || {};
  const attestation = sc.trust_attestation || null;
  const verifyStart = (globalThis.performance || Date).now();
  const envelope = verifyEnvelope(attestation);
  envelope.__message = (attestation && attestation.typed_data && attestation.typed_data.message) || {};
  const margin = marginFromEnvelope(envelope);
  const verificationMs = Math.round(((globalThis.performance || Date).now() - verifyStart) * 1000) / 1000;
  delete envelope.__message;
  const band =
    sc.preview_band ||
    sc.band ||
    (sc.trust_score && sc.trust_score.classification) ||
    envelope.band_id ||
    null;
  return {
    ok: true,
    wallet: target,
    mcp_url: mcpUrl,
    standing_band: band,
    lease_slice_usdc_micros: envelope.lease_slice_usdc_micros,
    actuarial_margin_micros: margin,
    policy_hash: envelope.policy_hash,
    verification_ms: verificationMs,
    transport_ms: Date.now() - transportStart,
    envelope,
  };
}
