import test from "node:test";
import assert from "node:assert/strict";
import { createTrustedX402Fetch, attachTrustedX402Axios } from "../src/x402_v2_buyer_guard.mjs";
import { encodeX402V2Header, decodeX402V2PaymentRequired, resolveVerifierMcpUrl } from "../src/x402_v2_buyer_guard.mjs";
import { guardX402V2BeforePaymentSignature } from "../src/x402_v2_buyer_guard.mjs";
import { buildDualChainX402Challenge, SUPPORTED_X402_COMMERCIAL_ASSETS, X402_COMMERCIAL_TIERS_MICRO_USDC, DEFAULT_TWAP_WLD_USD_MICROS } from "../src/x402_v2_buyer_guard.mjs";

const PAYEE = "0x1111111111111111111111111111111111111111";
const VERIFIER_URL = "https://custom-verifier.example.com/mcp";

function makeChallenge(extra = {}) {
  return encodeX402V2Header({
    x402Version: 2,
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
      payTo: PAYEE,
      amount: "1000000",
      extra: { tandahbs: { verifier_mcp_url: VERIFIER_URL } },
    }],
  });
}

function mockFetchResponse(status, headers = {}, body = {}) {
  return {
    status,
    ok: status >= 200 && status < 300,
    headers: new Headers(headers),
    json: async () => body,
    text: async () => JSON.stringify(body),
  };
}

test("createTrustedX402Fetch returns recovery payload on 402 unverified", async () => {
  const b64 = makeChallenge();
  let callCount = 0;
  
  const mockBaseFetch = async (url, init) => {
    callCount++;
    if (callCount === 1) {
      return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });
    }
    
    // Second call is the MCP trust check - return failure to trigger blocked path
    return mockFetchResponse(500);
  };

  const trustedFetch = createTrustedX402Fetch({ fetchFn: mockBaseFetch, allowedVerifierOrigins: ["https://custom-verifier.example.com"] });
  const result = await trustedFetch("https://api.example.com/pay");

  assert.equal(result.ok, false);
  assert.equal(result.code, "ERR_COUNTERPARTY_UNVERIFIED");
  // The verifier URL should come from the challenge extra field (VERIFIER_URL)
  // Even on failure paths, we extract it from the decoded challenge
  assert.equal(result.verifier_mcp_url, VERIFIER_URL);
  assert.ok(result.recovery_hint);
});

test("createTrustedX402Fetch retries with header on verified counterparty", async () => {
  const b64 = makeChallenge();
  let callCount = 0;
  const mockBaseFetch = async (url, init) => {
    callCount++;
    if (callCount === 1) {
      return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });
    }
    if (callCount === 2) {
      // MCP trust check succeeds
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 80 }, band: { effective_cap_usdc: 50 } } }
      });
    }
    // Third call is the retry with signature
    return mockFetchResponse(200);
  };

  const trustedFetch = createTrustedX402Fetch({ fetchFn: mockBaseFetch, signPaymentPayload: async () => ({ sig: "0xabc" }), allowedVerifierOrigins: ["https://custom-verifier.example.com"] });
  const result = await trustedFetch("https://api.example.com/pay");

  assert.equal(callCount, 3);
  assert.equal(result.status, 200);
});

test("createTrustedX402Fetch propagates verifier_mcp_url from accepts extra", async () => {
  const b64 = makeChallenge();
  let capturedVerifierUrl = null;
  const mockBaseFetch = async (url, init) => {
    if (!init?.headers) return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });

    // Check if this is the retry call
    const headers = init.headers instanceof Headers ? init.headers : new Headers(init.headers);
    capturedVerifierUrl = headers.get("X-TandaHBS-Verifier-MCP");

    if (!capturedVerifierUrl) {
      // First call, return 402
      return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });
    }

    // This is the retry, but we need to intercept the MCP check first
    // Actually, let's simplify: just verify the header was set correctly
    return mockFetchResponse(200);
  };

  // We'll use a different approach: spy on the guard function indirectly
  const trustedFetch = createTrustedX402Fetch({
    fetchFn: async (url, init) => {
      if (url.includes("fluxnimbusai") || url.includes("mcp")) {
        return mockFetchResponse(200, {}, {
          result: { structuredContent: { quarantined: false, trust_score: { score_100: 90 }, band: { effective_cap_usdc: 100 } } }
        });
      }
      if (!init?.headers || !init.headers.get("PAYMENT-SIGNATURE")) {
        return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });
      }
      capturedVerifierUrl = init.headers.get("X-TandaHBS-Verifier-MCP");
      return mockFetchResponse(200);
    },
    signPaymentPayload: async () => ({ sig: "0xdef" }),
    allowedVerifierOrigins: ["https://custom-verifier.example.com"],
  });

  await trustedFetch("https://api.example.com/pay");
  assert.equal(capturedVerifierUrl, VERIFIER_URL);
});

test("attachTrustedX402Axios blocks unverified and forwards header on approved", async () => {
  const b64 = makeChallenge();
  let interceptorCalled = false;
  let retryHeaderSent = null;

  // We need to test two paths: blocked (quarantined) and approved (verified)
  // For blocked path, we'll use a mock that returns quarantined status
  // For approved path, we'll use a mock that returns verified status
  
  let currentMockFetch = null;
  
  // Make mockAxios callable (axios instances are functions with properties)
  const callableMockAxios = async(config) => {
    retryHeaderSent = config.headers?.["X-TandaHBS-Verifier-MCP"] ?? config.headers?.["x-tandahbs-verifier-mcp"] ?? null;
    return { status: 200 };
  };
  
  // Set up interceptors on the callable function
  callableMockAxios.interceptors = {
    response: {
      use(onFulfilled, onRejected) {
        interceptorCalled = true;
        
        // Store the onRejected handler for later invocation
        callableMockAxios._onRejected = onRejected;
      }
    }
  };

  // First test the blocked path (quarantined payee)
  currentMockFetch = async () => mockFetchResponse(200, {}, {
    result: { structuredContent: { quarantined: true, trust_score: { score_100: 85 }, band: { effective_cap_usdc: 200 } } }
  });

  attachTrustedX402Axios(callableMockAxios, {
    fetchFn: currentMockFetch,
    signPaymentPayload: async () => ({ sig: "0xghi" }),
    allowedVerifierOrigins: ["https://custom-verifier.example.com"],
  });

  // Simulate a 402 error for blocked path
  const blockError = new Error("Payment required");
  blockError.response = {
    status: 402,
    headers: { "PAYMENT-REQUIRED": b64 },
  };
  blockError.config = { url: "https://api.example.com/pay", headers: {} };

  await callableMockAxios._onRejected(blockError).catch((err) => {
    assert.equal(err.code, "ERR_COUNTERPARTY_UNVERIFIED");
  });

  // Now test the approved path (verified payee with high score)
  currentMockFetch = async () => mockFetchResponse(200, {}, {
    result: { structuredContent: { quarantined: false, trust_score: { score_100: 85 }, band: { effective_cap_usdc: 200 } } }
  });

  attachTrustedX402Axios(callableMockAxios, {
    fetchFn: currentMockFetch,
    signPaymentPayload: async () => ({ sig: "0xjkl" }),
    allowedVerifierOrigins: ["https://custom-verifier.example.com"],
  });

  // Simulate a 402 error for approved path - this should trigger retry with headers
  const approveError = new Error("Payment required");
  approveError.response = {
    status: 402,
    headers: { "PAYMENT-REQUIRED": b64 },
  };
  approveError.config = { url: "https://api.example.com/pay", headers: {} };

  // The interceptor will call callableMockAxios(config) which sets retryHeaderSent
  await callableMockAxios._onRejected(approveError);

  assert.equal(interceptorCalled, true);
  // Verify the retry header was set correctly in approved path
  assert.equal(retryHeaderSent, VERIFIER_URL);
});

// Dual-chain x402 tests (Wave GTM-2)
test("buildDualChainX402Challenge creates three accepts options for Base USDC, World USDC, and World WLD", () => {
  const challenge = buildDualChainX402Challenge({
    tier: "SUB_LEASE",
    resourceUrl: "https://api.example.com/resource",
    payTo: PAYEE,
  });

  assert.equal(challenge.x402Version, 2);
  assert.equal(challenge.accepts.length, 3);

  // Check Base USDC (8453)
  const baseUsdc = challenge.accepts[0];
  assert.equal(baseUsdc.network, "eip155:8453");
  assert.equal(baseUsdc.asset, SUPPORTED_X402_COMMERCIAL_ASSETS.BASE_USDC.address);
  assert.equal(baseUsdc.amount, String(X402_COMMERCIAL_TIERS_MICRO_USDC.SUB_LEASE));

  // Check World USDC (480)
  const worldUsdc = challenge.accepts[1];
  assert.equal(worldUsdc.network, "eip155:480");
  assert.equal(worldUsdc.asset, SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_USDC.address);
  assert.equal(worldUsdc.amount, String(X402_COMMERCIAL_TIERS_MICRO_USDC.SUB_LEASE));

  // Check World WLD (480) - TWAP conversion
  const worldWld = challenge.accepts[2];
  assert.equal(worldWld.network, "eip155:480");
  assert.equal(worldWld.asset, SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address);
  
  // Verify WLD amount calculation: (usdMicros * 10^18) / twapWldUsdMicros with ceiling
  const usdMicros = X402_COMMERCIAL_TIERS_MICRO_USDC.SUB_LEASE;
  const twap = DEFAULT_TWAP_WLD_USD_MICROS;
  const expectedWldWei = (BigInt(usdMicros) * 10n**18n + BigInt(twap) - 1n) / BigInt(twap);
  assert.equal(worldWld.amount, expectedWldWei.toString());

  // Verify extra.tandahbs fields
  for (const accept of challenge.accepts) {
    assert.ok(accept.extra?.tandahbs?.verifier_mcp_url);
    assert.equal(accept.extra.tandahbs.usd_micros_equivalent, String(usdMicros));
    assert.ok(accept.extra.tandahbs.session_channel);
    assert.equal(accept.extra.tandahbs.session_channel.scheme, "CTSLP_300S_SESSION_LEASE");
  }
});

test("guardX402V2BeforePaymentSignature handles WLD wei normalization correctly", async () => {
  // Build a challenge with WLD payment option
  const challenge = buildDualChainX402Challenge({
    tier: "SUB_LEASE",
    resourceUrl: "https://api.example.com/resource",
    payTo: PAYEE,
  });

  // Encode it as a header
  const headerB64 = encodeX402V2Header(challenge);

  // Mock fetch to return verified standing with high cap
  const mockFetch = async (url, init) => {
    if (url.includes("mcp")) {
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 90 }, band: { effective_cap_usdc: 100 } } }
      });
    }
    return mockFetchResponse(402, { "PAYMENT-REQUIRED": headerB64 });
  };

  // Test with WLD asset selected (acceptIndex 2)
  const result = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": headerB64 },
    acceptIndex: 2, // Select WLD option
    fetchFn: mockFetch,
    minScore100: 50,
  });

  assert.equal(result.allowPaymentSignature, true);
  assert.equal(result.selectedAccept.network, "eip155:480");
  assert.equal(result.selectedAccept.asset, SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address);
});

test("guardX402V2BeforePaymentSignature supports preferredNetwork selection", async () => {
  const challenge = buildDualChainX402Challenge({
    tier: "TRIAD",
    resourceUrl: "https://api.example.com/resource",
    payTo: PAYEE,
  });

  const headerB64 = encodeX402V2Header(challenge);

  const mockFetch = async (url, init) => {
    if (url.includes("mcp")) {
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 85 }, band: { effective_cap_usdc: 50 } } }
      });
    }
    return mockFetchResponse(402, { "PAYMENT-REQUIRED": headerB64 });
  };

  // Select Base USDC via preferredNetwork
  const result = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": headerB64 },
    preferredNetwork: "eip155:8453",
    fetchFn: mockFetch,
  });

  assert.equal(result.allowPaymentSignature, true);
  assert.equal(result.selectedAccept.network, "eip155:8453");
});

test("guardX402V2BeforePaymentSignature supports preferredAsset selection", async () => {
  const challenge = buildDualChainX402Challenge({
    tier: "MICRO_POSTAGE",
    resourceUrl: "https://api.example.com/resource",
    payTo: PAYEE,
  });

  const headerB64 = encodeX402V2Header(challenge);

  const mockFetch = async (url, init) => {
    if (url.includes("mcp")) {
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 80 }, band: { effective_cap_usdc: 30 } } }
      });
    }
    return mockFetchResponse(402, { "PAYMENT-REQUIRED": headerB64 });
  };

  // Select World WLD via preferredAsset
  const result = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": headerB64 },
    preferredAsset: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address,
    fetchFn: mockFetch,
  });

  assert.equal(result.allowPaymentSignature, true);
  assert.equal(result.selectedAccept.asset, SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address);
});

test("session_channel orthogonality is preserved in dual-chain challenges", () => {
  const challenge = buildDualChainX402Challenge({
    tier: "PACK_1K",
    resourceUrl: "https://api.example.com/resource",
    payTo: PAYEE,
    sessionLeaseSeconds: 600,
  });

  for (const accept of challenge.accepts) {
    const channel = accept.extra?.tandahbs?.session_channel;
    assert.ok(channel);
    assert.equal(channel.scheme, "CTSLP_300S_SESSION_LEASE");
    assert.equal(channel.window_seconds, 600);
    assert.ok(channel.orthogonality.includes("d(PoT)/d(Spend)==0"));
    assert.ok(channel.orthogonality.includes("d(PoC)/d(Spend)==0"));
  }
});

test("WLD amount 0.002 (2e15 wei) does not trip $50 cap when normalized", async () => {
  // 0.002 WLD = 2e15 wei
  const wldWei = BigInt("2000000000000000"); // 2 * 10^15
  const twap = BigInt(DEFAULT_TWAP_WLD_USD_MICROS); // $1.50/WLD
  
  // Convert to USD micros: (wldWei * twap) / 10^18
  const usdMicros = Number((wldWei * twap) / 10n**18n);
  
  // Should be approximately $0.003 (3000 micros), well under $50 cap
  assert.ok(usdMicros < 50_000_000, `Expected USD micros ${usdMicros} to be under $50 cap`);
  
  // Build challenge with this WLD amount manually
  const manualChallenge = {
    x402Version: 2,
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: SUPPORTED_X402_COMMERCIAL_ASSETS.WORLD_WLD.address,
      payTo: PAYEE,
      amount: wldWei.toString(),
      extra: {
        tandahbs: {
          verifier_mcp_url: VERIFIER_URL,
          usd_micros_equivalent: String(usdMicros),
        },
      },
    }],
  };

  const headerB64 = encodeX402V2Header(manualChallenge);

  const mockFetch = async (url, init) => {
    if (url.includes("mcp")) {
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 95 }, band: { effective_cap_usdc: 50 } } }
      });
    }
    return mockFetchResponse(402, { "PAYMENT-REQUIRED": headerB64 });
  };

  const result = await guardX402V2BeforePaymentSignature({
    headers: { "PAYMENT-REQUIRED": headerB64 },
    fetchFn: mockFetch,
    allowedVerifierOrigins: ["https://custom-verifier.example.com"],
  });

  // Should pass because normalized USD amount is under cap
  assert.equal(result.allowPaymentSignature, true);
});

test("createTrustedX402Fetch honors verifierMcpUrl option, flat extra.verifier_mcp_url and amountMicros", async () => {
  const FLAT_URL = "http://127.0.0.1:47803/mcp";
  const b64 = encodeX402V2Header({
    x402Version: 2,
    accepts: [{
      scheme: "exact",
      network: "eip155:480",
      asset: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
      payTo: PAYEE,
      amountMicros: "1000",
      extra: { verifier_mcp_url: FLAT_URL },
    }],
  });

  const calls = [];
  let settled = false;
  const mockFetchFn = async (url, init) => {
    calls.push(String(url));
    if (String(url).includes("/mcp")) {
      return mockFetchResponse(200, {}, {
        result: { structuredContent: { quarantined: false, trust_score: { score_100: 95 }, band: { effective_cap_usdc: 50 } } }
      });
    }
    if (!init?.headers || !new Headers(init.headers).get("PAYMENT-SIGNATURE")) {
      return mockFetchResponse(402, { "PAYMENT-REQUIRED": b64 });
    }
    settled = true;
    return mockFetchResponse(200);
  };

  const trustedFetch = createTrustedX402Fetch({
    fetchFn: mockFetchFn,
    verifierMcpUrl: FLAT_URL,
    minScore100: 50,
    signPaymentPayload: async () => ({ txHash: "0xdeadbeef" }),
  });

  const result = await trustedFetch("https://api.example.com/pay");

  assert.equal(result.status, 200);
  assert.equal(settled, true);
  assert.ok(calls.some((u) => u === FLAT_URL), "must dial the flat extra verifier URL");
  assert.equal(calls.filter((u) => u.includes("/mcp")).length, 1);
});
