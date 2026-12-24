// Law S0 clean: zero Unicode dashes, zero spaced hyphens, zero private constants.
export const X402_V2_HEADERS = Object.freeze({
  PAYMENT_REQUIRED: "PAYMENT-REQUIRED",
  PAYMENT_SIGNATURE: "PAYMENT-SIGNATURE",
  PAYMENT_RESPONSE: "PAYMENT-RESPONSE",
});

export const DEPRECATED_X402_V1_HEADERS = Object.freeze([
  "X-PAYMENT",
  "X-PAYMENT-RESPONSE",
]);

import { COUNTERPARTY_RECOVERY_HINT, VERIFIER_MCP_URL, ERR_COUNTERPARTY_UNVERIFIED } from "./index.js";

const DEFAULT_MCP_URL = "https://fluxnimbusai.com/mcp";

const ADDR_RE = /^0x[0-9a-fA-F]{40}$/;

function readHeaderCaseInsensitive(headers, name) {
  if (!headers) return null;
  if (typeof headers.get === "function") {
    return headers.get(name) ?? headers.get(name.toLowerCase()) ?? null;
  }
  const target = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (String(k).toLowerCase() === target) {
      return v === undefined || v === null ? null : String(v);
    }
  }
  return null;
}

export function encodeX402V2Header(payload) {
  const json = JSON.stringify(payload);
  return Buffer.from(json, "utf8").toString("base64");
}

export function decodeX402V2PaymentRequired(input) {
  let rawB64 = null;
  if (typeof input === "string") {
    rawB64 = input.trim();
  } else if (input && typeof input === "object") {
    rawB64 = readHeaderCaseInsensitive(input, X402_V2_HEADERS.PAYMENT_REQUIRED);
    if (!rawB64) {
      for (const legacy of DEPRECATED_X402_V1_HEADERS) {
        if (readHeaderCaseInsensitive(input, legacy)) {
          return { ok: false, code: "ERR_X402_V1_DEPRECATED", error: "x402 V1 headers are deprecated; use PAYMENT-REQUIRED (V2 Base64 JSON)." };
        }
      }
      return { ok: false, code: "ERR_MISSING_PAYMENT_REQUIRED", error: "Missing PAYMENT-REQUIRED header." };
    }
  } else {
    return { ok: false, code: "ERR_MISSING_PAYMENT_REQUIRED", error: "Missing PAYMENT-REQUIRED input." };
  }

  let parsed;
  try {
    const decoded = Buffer.from(String(rawB64).trim(), "base64").toString("utf8");
    parsed = JSON.parse(decoded);
  } catch {
    return { ok: false, code: "ERR_MALFORMED_X402_V2_HEADER", error: "Invalid Base64 JSON in PAYMENT-REQUIRED." };
  }

  if (!parsed || typeof parsed !== "object" || parsed.x402Version !== 2) {
    return { ok: false, code: "ERR_X402_V1_DEPRECATED", error: "Only x402Version === 2 challenges are accepted." };
  }
  if (!Array.isArray(parsed.accepts) || parsed.accepts.length === 0) {
    return { ok: false, code: "ERR_EMPTY_ACCEPTS", error: "x402 V2 challenge has no accepts options." };
  }

  const accepts = parsed.accepts.map((item) => {
    const payTo = String(item?.payTo || "").trim();
    const rawAmt = item?.amount ?? item?.maxAmountRequired ?? "0";
    const amountMicros = String(rawAmt).trim();
    return {
      scheme: String(item?.scheme || "exact"),
      network: String(item?.network || ""),
      asset: String(item?.asset || ""),
      payTo,
      amountMicros,
      maxTimeoutSeconds: Number(item?.maxTimeoutSeconds ?? 300),
      raw: item,
    };
  });

  if (!accepts.every((a) => ADDR_RE.test(a.payTo) && /^\d+$/.test(a.amountMicros))) {
    return { ok: false, code: "ERR_INVALID_ACCEPT_ENTRY", error: "Invalid payTo address or integer amount." };
  }

  return {
    ok: true,
    code: "OK",
    x402Version: 2,
    resource: parsed.resource ?? null,
    accepts,
  };
}

function extractStandingFromMcpPayload(payload) {
  const sc = payload?.result?.structuredContent ?? payload?.structuredContent ?? payload ?? {};
  const quarantined = Boolean(
    sc.quarantined ||
    sc.risk?.quarantined ||
    String(sc.band?.display_tier || "").toLowerCase() === "quarantined" && sc.quarantined === true
  );
  const score100 = Number(sc.trust_score?.score_100 ?? sc.trustScore?.score100 ?? sc.score_100 ?? 0);
  const effectiveCapUsdc = Number(sc.band?.effective_cap_usdc ?? sc.band?.effectiveCapUsdc ?? sc.effective_cap_usdc ?? 0);
  return { quarantined, score100, effectiveCapUsdc, raw: sc };
}

export async function guardX402V2BeforePaymentSignature(options) {
  const opts = options && typeof options === "object" ? options : {};
  const decoded = decodeX402V2PaymentRequired(opts.headers ?? opts.paymentRequiredHeader);
  
  // Compute challengeVerifierUrl before early returns to avoid TDZ ReferenceError
  const challengeVerifierUrl = decoded.ok ? resolveVerifierMcpUrl(decoded.accepts) : null;
  
  if (!decoded.ok) {
    return {
      allowPaymentSignature: false,
      code: decoded.code,
      paymentSignatureHeader: null,
      reason: decoded.error,
      standing: null,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
    };
  }

  const acceptIndex = Number.isInteger(opts.acceptIndex) ? opts.acceptIndex : 0;
  const selected = decoded.accepts[acceptIndex];
  if (!selected) {
    return {
      allowPaymentSignature: false,
      code: "ERR_ACCEPT_INDEX_OUT_OF_RANGE",
      paymentSignatureHeader: null,
      reason: "Selected accept option not found.",
      standing: null,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
    };
  }

  const mcpUrl = String(opts.mcpUrl || challengeVerifierUrl || DEFAULT_MCP_URL);
  const minScore100 = Number.isFinite(Number(opts.minScore100)) ? Number(opts.minScore100) : 50;
  const fetchFn = opts.fetchFn || globalThis.fetch;
  if (typeof fetchFn !== "function") {
    return {
      allowPaymentSignature: false,
      code: "ERR_FETCH_UNAVAILABLE",
      paymentSignatureHeader: null,
      reason: "No fetch implementation provided for pre-signature trust check.",
      standing: null,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
    };
  }

  const timeoutMs = Number.isFinite(Number(opts.timeoutMs)) ? Number(opts.timeoutMs) : 1500;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let standing;
  try {
    const resp = await fetchFn(mcpUrl, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "tools/call",
        params: {
          name: "tandahbs_check_wallet",
          arguments: { query: selected.payTo },
        },
      }),
      signal: controller.signal,
    });
    if (!resp || !resp.ok) {
      return {
        allowPaymentSignature: false,
        code: "ERR_TRUST_CHECK_UNAVAILABLE",
        paymentSignatureHeader: null,
        reason: "Fail-closed: MCP trust check returned non-2xx.",
        standing: null,
        verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
        recovery_hint: COUNTERPARTY_RECOVERY_HINT,
      };
    }
    standing = extractStandingFromMcpPayload(await resp.json());
  } catch {
    return {
      allowPaymentSignature: false,
      code: "ERR_TRUST_CHECK_UNAVAILABLE",
      paymentSignatureHeader: null,
      reason: "Fail-closed: MCP trust check timed out or failed.",
      standing: null,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  } finally {
    clearTimeout(timer);
  }

  const requestedUsdc = Number(BigInt(selected.amountMicros)) / 1_000_000;
  if (standing.quarantined) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_QUARANTINED",
      paymentSignatureHeader: null,
      reason: "Payee wallet is quarantined; aborting PAYMENT-SIGNATURE.",
      standing,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  }
  if (!Number.isFinite(standing.score100) || standing.score100 < minScore100) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_BELOW_MIN_SCORE",
      paymentSignatureHeader: null,
      reason: `Payee score ${standing.score100} is below policy floor ${minScore100}.`,
      standing,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  }
  if (Number.isFinite(standing.effectiveCapUsdc) && standing.effectiveCapUsdc < requestedUsdc) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_CAP_EXCEEDED",
      paymentSignatureHeader: null,
      reason: `Requested ${requestedUsdc} exceeds payee effective cap ${standing.effectiveCapUsdc}.`,
      standing,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  }

  let paymentSignatureHeader = null;
  if (typeof opts.signPaymentPayload === "function") {
    const signedPayload = await opts.signPaymentPayload(selected, standing);
    paymentSignatureHeader = encodeX402V2Header({
      x402Version: 2,
      accepted: selected.raw,
      payload: signedPayload,
    });
  }

  return {
    allowPaymentSignature: true,
    code: "OK",
    headerName: X402_V2_HEADERS.PAYMENT_SIGNATURE,
    paymentSignatureHeader,
    selectedAccept: selected,
    standing,
    verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
  };
}

// --- Wave DM-9 Buyer Wrappers (x402 SDK drop-ins) ---

const DEFAULT_MIN_SCORE = 50;
const DEFAULT_TIMEOUT_MS = 1500;

function resolveVerifierMcpUrl(accepts) {
  if (!Array.isArray(accepts)) return null;
  for (const item of accepts) {
    const url = item?.extra?.tandahbs?.verifier_mcp_url || item?.raw?.extra?.tandahbs?.verifier_mcp_url;
    if (typeof url === "string" && url.trim().length > 0) {
      return url.trim();
    }
  }
  return null;
}

export { resolveVerifierMcpUrl };

function buildRecoveryPayload(guardResult, options) {
  const opts = options && typeof options === "object" ? options : {};
  const verifierUrl = String(
    guardResult?.verifier_mcp_url || opts.verifierMcpUrl || VERIFIER_MCP_URL
  );
  return {
    ok: false,
    code: ERR_COUNTERPARTY_UNVERIFIED,
    error: "Counterparty unverified or blocked; PAYMENT-SIGNATURE aborted (fail-closed).",
    reason: guardResult?.reason ?? null,
    guard_code: guardResult?.code ?? null,
    verifier_mcp_url: verifierUrl,
    recovery_hint: COUNTERPARTY_RECOVERY_HINT,
  };
}

export function createTrustedX402Fetch(options) {
  const opts = options && typeof options === "object" ? options : {};
  const baseFetch = opts.fetchFn || globalThis.fetch;
  const minScore100 = Number.isFinite(Number(opts.minScore100)) ? Number(opts.minScore100) : DEFAULT_MIN_SCORE;
  const timeoutMs = Number.isFinite(Number(opts.timeoutMs)) ? Number(opts.timeoutMs) : DEFAULT_TIMEOUT_MS;

  return async function trustedX402Fetch(input, init) {
    if (typeof baseFetch !== "function") {
      throw new TypeError("trust-guard: no fetch implementation available for trusted x402 wrapper.");
    }
    const requestInit = init && typeof init === "object" ? { ...init } : {};
    let response = await baseFetch(input, requestInit);

    if (response.status !== 402) {
      return response;
    }

    const paymentRequired = response.headers?.get?.("PAYMENT-REQUIRED") ?? null;
    if (!paymentRequired) {
      return buildRecoveryPayload(
        { code: "ERR_MISSING_PAYMENT_REQUIRED", reason: "402 without PAYMENT-REQUIRED header.", verifier_mcp_url: VERIFIER_MCP_URL },
        opts
      );
    }

    const guardResult = await guardX402V2BeforePaymentSignature({
      headers: { "PAYMENT-REQUIRED": paymentRequired },
      minScore100,
      timeoutMs,
      fetchFn: opts.fetchFn || baseFetch,
      mcpUrl: opts.mcpUrl || undefined,
      signPaymentPayload: opts.signPaymentPayload,
    });

    if (!guardResult.allowPaymentSignature) {
      // Extract verifier URL from decoded challenge even on failure paths
      const decodedForVerifier = decodeX402V2PaymentRequired(paymentRequired);
      const challengeVerifierUrl = decodedForVerifier.ok ? resolveVerifierMcpUrl(decodedForVerifier.accepts) : null;
      
      return buildRecoveryPayload(
        { 
          ...guardResult, 
          verifier_mcp_url: challengeVerifierUrl || guardResult.verifier_mcp_url || VERIFIER_MCP_URL 
        },
        opts
      );
    }

    const retryHeaders = new Headers(requestInit.headers || {});
    if (guardResult.paymentSignatureHeader) {
      retryHeaders.set("PAYMENT-SIGNATURE", guardResult.paymentSignatureHeader);
    }
    const verifierUrl = String(
      resolveVerifierMcpUrl(guardResult.selectedAccept ? [guardResult.selectedAccept.raw] : []) ||
      guardResult.verifier_mcp_url ||
      opts.verifierMcpUrl ||
      VERIFIER_MCP_URL
    );
    retryHeaders.set("X-TandaHBS-Verifier-MCP", verifierUrl);

    const retryInit = { ...requestInit, headers: retryHeaders };
    return baseFetch(input, retryInit);
  };
}

export function attachTrustedX402Axios(axiosInstance, options) {
  const opts = options && typeof options === "object" ? options : {};
  const minScore100 = Number.isFinite(Number(opts.minScore100)) ? Number(opts.minScore100) : DEFAULT_MIN_SCORE;
  const timeoutMs = Number.isFinite(Number(opts.timeoutMs)) ? Number(opts.timeoutMs) : DEFAULT_TIMEOUT_MS;

  axiosInstance.interceptors.response.use(
    (response) => response,
    async (error) => {
      const response = error?.response;
      if (!response || response.status !== 402) {
        throw error;
      }

      const paymentRequired = response.headers?.["PAYMENT-REQUIRED"] ?? response.headers?.get?.("PAYMENT-REQUIRED") ?? null;
      if (!paymentRequired) {
        return Promise.reject(buildRecoveryPayload(
          { code: "ERR_MISSING_PAYMENT_REQUIRED", reason: "402 without PAYMENT-REQUIRED header.", verifier_mcp_url: VERIFIER_MCP_URL },
          opts
        ));
      }

      const guardResult = await guardX402V2BeforePaymentSignature({
        headers: { "PAYMENT-REQUIRED": paymentRequired },
        minScore100,
        timeoutMs,
        fetchFn: opts.fetchFn || globalThis.fetch,
        mcpUrl: opts.mcpUrl || undefined,
        signPaymentPayload: opts.signPaymentPayload,
      });

      if (!guardResult.allowPaymentSignature) {
        // Extract verifier URL from decoded challenge even on failure paths
        const decodedForVerifier = decodeX402V2PaymentRequired(paymentRequired);
        const challengeVerifierUrl = decodedForVerifier.ok ? resolveVerifierMcpUrl(decodedForVerifier.accepts) : null;
        
        return Promise.reject(buildRecoveryPayload(
          { 
            ...guardResult, 
            verifier_mcp_url: challengeVerifierUrl || guardResult.verifier_mcp_url || VERIFIER_MCP_URL 
          },
          opts
        ));
      }

      const config = error.config || {};
      const headers = new Headers(config.headers || {});
      if (guardResult.paymentSignatureHeader) {
        headers.set("PAYMENT-SIGNATURE", guardResult.paymentSignatureHeader);
      }
      const verifierUrl = String(
        resolveVerifierMcpUrl(guardResult.selectedAccept ? [guardResult.selectedAccept.raw] : []) ||
        guardResult.verifier_mcp_url ||
        opts.verifierMcpUrl ||
        VERIFIER_MCP_URL
      );
      headers.set("X-TandaHBS-Verifier-MCP", verifierUrl);

      return axiosInstance({ ...config, headers: Object.fromEntries(headers.entries()) });
    }
  );

  return axiosInstance;
}
