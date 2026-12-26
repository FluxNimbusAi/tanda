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
  const target = String(name).toLowerCase();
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
    const rawAmt = item?.amount ?? item?.maxAmountRequired ?? item?.maxPaymentAmount ?? item?.amountMicros ?? "0";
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
    sc.veto_zero ||
    sc.trust_score?.quarantined ||
    (sc.band?.display_tier === "quarantined" && sc.quarantined === true)
  );
  const score100 = Number(sc.trust_score?.score_100 ?? sc.trustScore?.score100 ?? sc.score_100 ?? 0);
  const effectiveCapUsdc = Number(sc.band?.effective_cap_usdc ?? sc.band?.effectiveCapUsdc ?? sc.effective_cap_usdc ?? 0) || (sc.admissibility?.lease_slice_usdc_micros ? Number(sc.admissibility.lease_slice_usdc_micros)/1e6 : 0);
  return { quarantined, score100, effectiveCapUsdc, raw: sc };
}

// Multi-chain commercial asset registry (Wave GTM-2)
export const SUPPORTED_X402_COMMERCIAL_ASSETS = Object.freeze({
  BASE_USDC: { network: "eip155:8453", chainId: 8453, symbol: "USDC", address: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", decimals: 6 },
  WORLD_USDC: { network: "eip155:480", chainId: 480, symbol: "USDC", address: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1", decimals: 6 },
  WORLD_WLD: { network: "eip155:480", chainId: 480, symbol: "WLD", address: "0x2cFc85d8E48F8EAB294be644d9E25C3030863003", decimals: 18 },
  ETH_USDC: { network: "eip155:1", chainId: 1, symbol: "USDC", address: "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", decimals: 6 },
  POLYGON_USDC: { network: "eip155:137", chainId: 137, symbol: "USDC", address: "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", decimals: 6 },
  ARB_USDC: { network: "eip155:42161", chainId: 42161, symbol: "USDC", address: "0xaf88d065e77c8cC2239327C5EDb3A432268e5831", decimals: 6 },
  OP_USDC: { network: "eip155:10", chainId: 10, symbol: "USDC", address: "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", decimals: 6 },
});

export const FORBIDDEN_BRIDGED_USDC_IOUS = Object.freeze({
  BASE_BRIDGED: { network: "eip155:8453", chainId: 8453, symbol: "USDbC", address: "0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca" },
  POLYGON_BRIDGED: { network: "eip155:137", chainId: 137, symbol: "USDC.e", address: "0x2791bca1f2de4661ed88a30c99a7a9449aa84174" },
  ARB_BRIDGED: { network: "eip155:42161", chainId: 42161, symbol: "USDC.e", address: "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8" },
  OP_BRIDGED: { network: "eip155:10", chainId: 10, symbol: "USDC.e", address: "0x7f5c764cbc14f9669b88837ca1490cca17c31607" },
});

export const X402_COMMERCIAL_TIERS_MICRO_USDC = Object.freeze({
  SUB_LEASE: 3000,
  TRIAD: 15000,
  MICRO_POSTAGE: 3000,
  PACK_1K: 2700000,
  PACK_10K: 24000000,
});

export const DEFAULT_TWAP_WLD_USD_MICROS = 1500000; // $1.50/WLD reference

/**
 * Build a dual-chain x402 challenge with three accepts options:
 * Base USDC (8453), World USDC (480), and World WLD (480) via TWAP conversion.
 */
export function buildDualChainX402Challenge({
  tier = "SUB_LEASE",
  resourceUrl,
  payTo,
  twapWldUsdMicros = DEFAULT_TWAP_WLD_USD_MICROS,
  sessionLeaseSeconds = 300,
} = {}) {
  const usdMicros = X402_COMMERCIAL_TIERS_MICRO_USDC[tier];
  if (!usdMicros) throw new Error(`Unknown tier: ${tier}`);

  // Clamp TWAP to safe range [10000n, 50000000n] in BigInt
  let clampedTwap = BigInt(twapWldUsdMicros);
  if (clampedTwap < 10000n) clampedTwap = 10000n;
  if (clampedTwap > 50000000n) clampedTwap = 50000000n;

  // Compute WLD wei from USD micros using exact BigInt ceiling division
  const wldWei = (BigInt(usdMicros) * 10n**18n + clampedTwap - 1n) / clampedTwap;

  const accepts = [
    {
      scheme: "exact",
      network: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.network,
      asset: SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address,
      payTo,
      amount: String(usdMicros),
      maxTimeoutSeconds: sessionLeaseSeconds,
      extra: {
        tandahbs: {
          verifier_mcp_url: VERIFIER_MCP_URL,
          usd_micros_equivalent: String(usdMicros),
          session_channel: { scheme: "CTSLP_300S_SESSION_LEASE", window_seconds: sessionLeaseSeconds, orthogonality: "d(PoT)/d(Spend)==0 && d(PoC)/d(Spend)==0" },
        },
      },
    },
    {
      scheme: "exact",
      network: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_USDC.network,
      asset: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_USDC.address,
      payTo,
      amount: String(usdMicros),
      maxTimeoutSeconds: sessionLeaseSeconds,
      extra: {
        tandahbs: {
          verifier_mcp_url: VERIFIER_MCP_URL,
          usd_micros_equivalent: String(usdMicros),
          session_channel: { scheme: "CTSLP_300S_SESSION_LEASE", window_seconds: sessionLeaseSeconds, orthogonality: "d(PoT)/d(Spend)==0 && d(PoC)/d(Spend)==0" },
        },
      },
    },
    {
      scheme: "exact",
      network: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.network,
      asset: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address,
      payTo,
      amount: wldWei.toString(),
      maxTimeoutSeconds: sessionLeaseSeconds,
      extra: {
        tandahbs: {
          verifier_mcp_url: VERIFIER_MCP_URL,
          usd_micros_equivalent: String(usdMicros),
          session_channel: { scheme: "CTSLP_300S_SESSION_LEASE", window_seconds: sessionLeaseSeconds, orthogonality: "d(PoT)/d(Spend)==0 && d(PoC)/d(Spend)==0" },
        },
      },
    },
  ];

  return { x402Version: 2, resource: resourceUrl || null, accepts };
}

/**
 * Build a multi-chain x402 challenge with configurable maxTier (1..3).
 * usdcToTorch0 must be 0 per spec.
 */
export function buildMultichainX402Challenge({
  tier = "SUB_LEASE",
  resourceUrl,
  payTo,
  twapWldUsdMicros = DEFAULT_TWAP_WLD_USD_MICROS,
  sessionLeaseSeconds = 300,
  maxTier = 1,
  usdcToTorch0 = 0,
} = {}) {
  if (maxTier < 1 || maxTier > 3) throw new Error(`Invalid maxTier: ${maxTier}, must be 1..3`);
  if (usdcToTorch0 !== 0) throw new Error(`Invalid usdcToTorch0: ${usdcToTorch0}, must be 0`);

  const baseChallenge = buildDualChainX402Challenge({
    tier,
    resourceUrl,
    payTo,
    twapWldUsdMicros,
    sessionLeaseSeconds,
  });

  // For now, return the base challenge; multi-chain expansion would add more accepts entries
  // This is a placeholder for future expansion to chains like ETH, POLYGON, ARB, OP
  return baseChallenge;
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

  // Support preferredNetwork and preferredAsset selection (default to acceptIndex 0)
  let selected = null;
  if (opts.preferredNetwork || opts.preferredAsset) {
    for (const item of decoded.accepts) {
      const networkMatch = !opts.preferredNetwork || item.network === opts.preferredNetwork;
      const assetMatch = !opts.preferredAsset || item.asset.toLowerCase() === String(opts.preferredAsset).toLowerCase();
      if (networkMatch && assetMatch) {
        selected = item;
        break;
      }
    }
  } else if (Number.isInteger(opts.acceptIndex)) {
    selected = decoded.accepts[opts.acceptIndex];
  } else {
    selected = decoded.accepts[0];
  }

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

  // Check for forbidden bridged IOU USDC first (P0-X402-2 security fix)
  const selectedAssetLower = selected.asset.toLowerCase();
  const selectedNetwork = selected.network;
  
  for (const [key, forbidden] of Object.entries(FORBIDDEN_BRIDGED_USDC_IOUS)) {
    if (forbidden.network === selectedNetwork && forbidden.address.toLowerCase() === selectedAssetLower) {
      return {
        allowPaymentSignature: false,
        code: "ERR_BRIDGED_IOU_USDC_FORBIDDEN",
        paymentSignatureHeader: null,
        reason: `Bridged IOU USDC (${forbidden.symbol}) is forbidden; use native Circle USDC only.`,
        standing: null,
        verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
      };
    }
  }

  // Check if asset is in supported commercial assets (unconditionally, no bypass for bare tickers)
  const isRealAddress = /^0x[0-9a-fA-F]{40}$/.test(selected.asset);
  
  const isSupportedAsset = Object.values(SUPPORTED_X402_COMMERCIAL_ASSETS).some(
    (asset) => asset.network === selectedNetwork && asset.address.toLowerCase() === selectedAssetLower
  );
  
  if (!isSupportedAsset) {
    return {
      allowPaymentSignature: false,
      code: "ERR_UNSUPPORTED_X402_ASSET",
      paymentSignatureHeader: null,
      reason: `Asset ${selected.asset} on network ${selected.network} is not in supported commercial assets registry.`,
      standing: null,
      verifier_mcp_url: challengeVerifierUrl || VERIFIER_MCP_URL,
    };
  }

  // Determine MCP URL: strictly use opts.mcpUrl or DEFAULT_MCP_URL unless origin is allowed
  let mcpUrl = String(opts.mcpUrl || opts.verifierMcpUrl || DEFAULT_MCP_URL);
  
  const rejectUntrusted = opts.rejectUntrustedVerifierOrigin === true;
  const allowedOrigins = Array.isArray(opts.allowedVerifierOrigins) ? opts.allowedVerifierOrigins : [];
  
  if (challengeVerifierUrl && challengeVerifierUrl !== mcpUrl) {
    let challengeOrigin = null;
    try {
      challengeOrigin = new URL(challengeVerifierUrl).origin;
    } catch {
      challengeOrigin = null;
    }
    
    const pinnedOrigin = (() => {
      try { return new URL(mcpUrl).origin; } catch { return null; }
    })();
    
    // If origin not in allowed list AND differs from pinned mcpUrl origin: reject or ignore per policy
    if (!challengeOrigin || (!allowedOrigins.includes(challengeOrigin) && challengeOrigin !== pinnedOrigin)) {
      if (rejectUntrusted) {
        return {
          allowPaymentSignature: false,
          code: "ERR_UNTRUSTED_VERIFIER_ORIGIN",
          paymentSignatureHeader: null,
          reason: `Challenge verifier_mcp_url origin is not trusted and rejectUntrustedVerifierOrigin is true.`,
          standing: null,
          verifier_mcp_url: mcpUrl,
        };
      }
      // Otherwise ignore challenge URL and dial pinned mcpUrl strictly (fall through)
    } else {
      // Origin is allowed or matches pinned, use challenge URL
      mcpUrl = challengeVerifierUrl;
    }
  }

  const minScore100 = Number.isFinite(Number(opts.minScore100)) ? Number(opts.minScore100) : 50;
  const fetchFn = opts.fetchFn || globalThis.fetch;
  if (typeof fetchFn !== "function") {
    return {
      allowPaymentSignature: false,
      code: "ERR_FETCH_UNAVAILABLE",
      paymentSignatureHeader: null,
      reason: "No fetch implementation provided for pre-signature trust check.",
      standing: null,
      verifier_mcp_url: mcpUrl,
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
          arguments: { query: selected.payTo, x402_fast: true },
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
        verifier_mcp_url: mcpUrl,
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
      verifier_mcp_url: mcpUrl,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  } finally {
    clearTimeout(timer);
  }

  // Restore quarantined and min-score checks right before cap check
  if (standing.quarantined) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_QUARANTINED",
      paymentSignatureHeader: null,
      reason: "Payee wallet is quarantined; aborting PAYMENT-SIGNATURE.",
      standing,
      verifier_mcp_url: mcpUrl,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  }

  if (!Number.isFinite(standing.score100) || standing.score100 < minScore100) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_BELOW_MIN_SCORE",
      paymentSignatureHeader: null,
      reason: "Payee score below policy floor.",
      standing,
      verifier_mcp_url: mcpUrl,
      recovery_hint: COUNTERPARTY_RECOVERY_HINT,
    };
  }

  // Compute computedUsdcMicros in pure BigInt (6-dec exact amount; 18-dec WLD mulDivUp with clamped TWAP)
  let clampedTwapForCalc = BigInt(opts.twapWldUsdMicros ?? DEFAULT_TWAP_WLD_USD_MICROS);
  if (clampedTwapForCalc < 10000n) clampedTwapForCalc = 10000n;
  if (clampedTwapForCalc > 50000000n) clampedTwapForCalc = 50000000n;

  const amountBigInt = BigInt(selected.amountMicros);
  let computedUsdcMicros = 0n;
  
  // Determine decimals based on asset address
  const wldAddressLower = SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address.toLowerCase();
  const isWld = selectedAssetLower === wldAddressLower;
  
  if (isWld) {
    // WLD: 18 decimals, convert to USD micros using clamped TWAP with ceiling division
    computedUsdcMicros = (amountBigInt * clampedTwapForCalc + 10n**18n - 1n) / 10n**18n;
  } else {
    // USDC: 6 decimals, amount is already in micros
    computedUsdcMicros = amountBigInt;
  }

  // Compare max(computedUsdcMicros, claimedSellerMicros) against cap in BigInt
  const extraTandahbs = selected.raw?.extra?.tandahbs || {};
  let claimedSellerMicros = 0n;
  if (extraTandahbs.usd_micros_equivalent) {
    claimedSellerMicros = BigInt(extraTandahbs.usd_micros_equivalent);
  }

  const effectiveRequestedMicros = computedUsdcMicros > claimedSellerMicros ? computedUsdcMicros : claimedSellerMicros;
  
  // Cap check: max(computed, claimed) vs standing.effectiveCapUsdc * 1_000_000
  const capMicrosBigInt = BigInt(Math.round(standing.effectiveCapUsdc * 1_000_000));
  
  if (effectiveRequestedMicros > capMicrosBigInt) {
    return {
      allowPaymentSignature: false,
      code: "ERR_PAYEE_CAP_EXCEEDED",
      paymentSignatureHeader: null,
      reason: `Requested ${Number(effectiveRequestedMicros) / 1_000_000} USD exceeds payee effective cap ${standing.effectiveCapUsdc}.`,
      standing,
      verifier_mcp_url: mcpUrl,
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
    verifier_mcp_url: mcpUrl,
  };
}

// --- Wave DM-9 Buyer Wrappers (x402 SDK) ---

const DEFAULT_MIN_SCORE = 50;
const DEFAULT_TIMEOUT_MS = 1500;

function resolveVerifierMcpUrl(accepts) {
  if (!Array.isArray(accepts)) return null;
  for (const item of accepts) {
    const url = item?.extra?.tandahbs?.verifier_mcp_url || item?.extra?.verifier_mcp_url || item?.raw?.extra?.tandahbs?.verifier_mcp_url || item?.raw?.extra?.verifier_mcp_url;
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
    error: "Counterparty unverified or blocked; PAYMENT-SIGNATURE aborted.",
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
      mcpUrl: opts.mcpUrl || opts.verifierMcpUrl || undefined,
      signPaymentPayload: opts.signPaymentPayload,
      preferredNetwork: opts.preferredNetwork,
      preferredAsset: opts.preferredAsset,
      allowedVerifierOrigins: opts.allowedVerifierOrigins,
      rejectUntrustedVerifierOrigin: opts.rejectUntrustedVerifierOrigin,
      twapWldUsdMicros: opts.twapWldUsdMicros,
    });

    if (!guardResult.allowPaymentSignature) {
      // Extract verifier URL from decoded challenge even on failure paths
      const decodedForVerifier = decodeX402V2PaymentRequired(paymentRequired);
      const challengeVerifierUrl = decodedForVerifier.ok ? resolveVerifierMcpUrl(decodedForVerifier.accepts) : null;

      return buildRecoveryPayload(
        {
          ...guardResult,
          verifier_mcp_url: guardResult.verifier_mcp_url || challengeVerifierUrl || VERIFIER_MCP_URL
        },
        opts
      );
    }

    const retryHeaders = new Headers(requestInit.headers || {});
    if (guardResult.paymentSignatureHeader) {
      retryHeaders.set("PAYMENT-SIGNATURE", guardResult.paymentSignatureHeader);
    }
    const verifierUrl = String(
      guardResult.verifier_mcp_url ||
      resolveVerifierMcpUrl(guardResult.selectedAccept ? [guardResult.selectedAccept.raw] : []) ||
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
        mcpUrl: opts.mcpUrl || opts.verifierMcpUrl || undefined,
        signPaymentPayload: opts.signPaymentPayload,
        preferredNetwork: opts.preferredNetwork,
        preferredAsset: opts.preferredAsset,
        allowedVerifierOrigins: opts.allowedVerifierOrigins,
        rejectUntrustedVerifierOrigin: opts.rejectUntrustedVerifierOrigin,
        twapWldUsdMicros: opts.twapWldUsdMicros,
      });

      if (!guardResult.allowPaymentSignature) {
        // Extract verifier URL from decoded challenge even on failure paths
        const decodedForVerifier = decodeX402V2PaymentRequired(paymentRequired);
        const challengeVerifierUrl = decodedForVerifier.ok ? resolveVerifierMcpUrl(decodedForVerifier.accepts) : null;

        return Promise.reject(buildRecoveryPayload(
          {
            ...guardResult,
            verifier_mcp_url: guardResult.verifier_mcp_url || challengeVerifierUrl || VERIFIER_MCP_URL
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
        guardResult.verifier_mcp_url ||
        resolveVerifierMcpUrl(guardResult.selectedAccept ? [guardResult.selectedAccept.raw] : []) ||
        opts.verifierMcpUrl ||
        VERIFIER_MCP_URL
      );
      headers.set("X-TandaHBS-Verifier-MCP", verifierUrl);

      return axiosInstance({ ...config, headers: Object.fromEntries(headers.entries()) });
    }
  );

  return axiosInstance;
}
