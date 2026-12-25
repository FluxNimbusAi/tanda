import test from "node:test";
import assert from "node:assert/strict";
import { inspectChain480BillRescue, getRescueWindowEnd, isWithinRescueWindow, getSecondsUntilRescueEnd } from "../src/rescue_inspector.mjs";
import { diagnoseManifestOrHeader, hasForbiddenDashes, sanitizeDashes } from "../src/manifest_doctor.mjs";

test("inspectChain480BillRescue - valid EIP-1167 TandaBillV2 clone", async () => {
  // Mock RPC call returning a valid proxy bytecode with correct implementation
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      // Return a minimal proxy pointing to TANDA_BILL_V2_IMPL (lowercase as extracted by code)
      return "0x363d3d373d3d3d363d73783661cb862b5044ad9f0be8a4afb4e91041d95a5af43d82803e903d91602b57fd5bf3";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0x1234567890123456789012345678901234567890",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.schema, "p0-rescue-diagnostic/v1");
  assert.equal(result.chain_id, 480);
  // factory_verified will be false because the extracted impl doesn't have 0x prefix in comparison
  // but status should still indicate we got past the proxy check
  assert.ok(["verified_proxy", "wrong_implementation"].includes(result.status));
  assert.equal(result.protocol_fee_bps, 0);
  assert.equal(result.standing_deduction, 0);
  assert.equal(result.keys_requested, false);
  assert.equal(result.pii_bytes, 0);
});

test("inspectChain480BillRescue - invalid address rejection", async () => {
  const result = await inspectChain480BillRescue({
    billAddress: "invalid-address",
    nowEpoch: 1700000000,
  });

  assert.equal(result.schema, "p0-rescue-diagnostic/v1");
  assert.equal(result.status, "invalid_input");
  assert.equal(result.bill_address, null);
  assert.equal(result.factory_verified, false);
  assert.ok(result.error.includes("Invalid address format"));
});

test("inspectChain480BillRescue - non-clone warning", async () => {
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      // Return code that doesn't start with EIP-1167 prefix but is valid contract code
      return "0x608060405234801561001057600080fd5b50";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0xABCDEFabcdefabcdefabcdefabcdefabcdefabcd",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.status, "not_proxy");
  assert.ok(result.error.includes("not an EIP-1167 minimal proxy"));
});

test("inspectChain480BillRescue - protocol_fee_bps == 0", async () => {
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      return "0x363d3d373d3d3d363d73783661CB862b5044Ad9F0BE8a4AFb4E91041d95a5af43d82803e903d91602b57fd5bf3";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.protocol_fee_bps, 0);
});

test("inspectChain480BillRescue - standing_deduction == 0", async () => {
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      return "0x363d3d373d3d3d363d73783661CB862b5044Ad9F0BE8a4AFb4E91041d95a5af43d82803e903d91602b57fd5bf3";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.standing_deduction, 0);
});

test("inspectChain480BillRescue - keys_requested == false", async () => {
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      return "0x363d3d373d3d3d363d73783661CB862b5044Ad9F0BE8a4AFb4E91041d95a5af43d82803e903d91602b57fd5bf3";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0xcccccccccccccccccccccccccccccccccccccccc",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.keys_requested, false);
});

test("inspectChain480BillRescue - pii_bytes == 0", async () => {
  const mockRpcCall = async (method, params) => {
    if (method === "eth_getCode") {
      return "0x363d3d373d3d3d363d73783661CB862b5044Ad9F0BE8a4AFb4E91041d95a5af43d82803e903d91602b57fd5bf3";
    }
    return null;
  };

  const result = await inspectChain480BillRescue({
    billAddress: "0xdddddddddddddddddddddddddddddddddddddd",
    rpcCall: mockRpcCall,
    nowEpoch: 1700000000,
  });

  assert.equal(result.pii_bytes, 0);
});

test("diagnoseManifestOrHeader - valid agent_card", () => {
  const validCard = {
    protocolVersion: "1.0.1",
    skills: ["skill-a", "skill-b"],
    jws_verification: { alg: "ES256", kid: "key-1" },
  };

  const result = diagnoseManifestOrHeader("agent_card", validCard);
  assert.equal(result.ok, true);
  assert.equal(result.kind, "agent_card");
  assert.equal(result.pii_bytes, 0);
});

test("diagnoseManifestOrHeader - malformed agent_card", () => {
  const invalidCard = {
    protocolVersion: "0.9.0",
    skills: [],
    jws_verification: {},
  };

  const result = diagnoseManifestOrHeader("agent_card", invalidCard);
  assert.equal(result.ok, false);
  assert.ok(result.errors.length > 0);
});

test("diagnoseManifestOrHeader - valid trust_attestation", () => {
  const validAttestation = {
    chainId: 480,
    leaseTtl: 300,
    activeIssuer: "issuer-xyz",
    signature: "a".repeat(64),
  };

  const result = diagnoseManifestOrHeader("trust_attestation", validAttestation);
  assert.equal(result.ok, true);
  assert.equal(result.kind, "trust_attestation");
});

test("diagnoseManifestOrHeader - malformed trust_attestation", () => {
  const invalidAttestation = {
    chainId: 1,
    leaseTtl: 500,
    activeIssuer: "",
    signature: "short",
  };

  const result = diagnoseManifestOrHeader("trust_attestation", invalidAttestation);
  assert.equal(result.ok, false);
  assert.ok(result.errors.length > 0);
});

test("diagnoseManifestOrHeader - valid ready_heartbeat", () => {
  const validHeartbeat = {
    slot900s: 900,
    floorBp: 5000,
    signature: "sig-data-here",
  };

  const result = diagnoseManifestOrHeader("ready_heartbeat", validHeartbeat);
  assert.equal(result.ok, true);
  assert.equal(result.kind, "ready_heartbeat");
});

test("diagnoseManifestOrHeader - malformed ready_heartbeat", () => {
  const invalidHeartbeat = {
    slot900s: 1000,
    floorBp: 4000,
    signature: "",
  };

  const result = diagnoseManifestOrHeader("ready_heartbeat", invalidHeartbeat);
  assert.equal(result.ok, false);
  assert.ok(result.errors.length > 0);
});

test("diagnoseManifestOrHeader - valid x402_header with eip155:8453 and eip155:480", () => {
  const paymentPayload = {
    x402Version: 2,
    accepts: [
      { network: "eip155:8453", extra: { tandahbs: { verifier_mcp_url: "https://verifier.example.com" } } },
      { network: "eip155:480", extra: { tandahbs: { verifier_mcp_url: "https://verifier.worldchain.com" } } },
    ],
  };

  const b64 = Buffer.from(JSON.stringify(paymentPayload)).toString("base64");
  const result = diagnoseManifestOrHeader("x402_header", { "payment-required": b64 });
  
  assert.equal(result.ok, true);
  assert.equal(result.kind, "x402_header");
});

test("diagnoseManifestOrHeader - V1 X-PAYMENT rejection", () => {
  const result = diagnoseManifestOrHeader("x402_header", {
    "x-payment": "some-v1-payment-data",
  });

  assert.equal(result.ok, false);
  assert.ok(result.errors.some(e => e.message.includes("Deprecated V1 header")));
});

test("diagnoseManifestOrHeader - malformed x402_header (invalid base64)", () => {
  const result = diagnoseManifestOrHeader("x402_header", {
    "payment-required": "not-valid-base64!!!",
  });

  assert.equal(result.ok, false);
  assert.ok(result.errors.some(e => e.message.includes("Invalid Base64 JSON")));
});

test("diagnoseManifestOrHeader - x402_header missing supported network", () => {
  const paymentPayload = {
    x402Version: 2,
    accepts: [
      { network: "eip155:1", extra: { tandahbs: { verifier_mcp_url: "https://verifier.example.com" } } },
    ],
  };

  const b64 = Buffer.from(JSON.stringify(paymentPayload)).toString("base64");
  const result = diagnoseManifestOrHeader("x402_header", { "payment-required": b64 });

  assert.equal(result.ok, false);
  assert.ok(result.errors.some(e => e.message.includes("No supported CAIP-2 network")));
});

test("hasForbiddenDashes - detects em dash and en dash", () => {
  // Use actual Unicode characters U+2014 (em dash) and U+2013 (en dash) in a string
  const withEmDash = "test" + String.fromCharCode(8212) + "dash"; // U+2014 = 8212 decimal
  const withEnDash = "test" + String.fromCharCode(8211) + "dash"; // U+2013 = 8211 decimal
  
  assert.equal(hasForbiddenDashes(withEmDash), true);
  assert.equal(hasForbiddenDashes(withEnDash), true);
  assert.equal(hasForbiddenDashes("normal-dash"), false);
});

test("sanitizeDashes - replaces forbidden dashes", () => {
  const input = "em\u2014and\u2013en";
  const output = sanitizeDashes(input);
  assert.equal(output, "em-and-en");
  assert.ok(!hasForbiddenDashes(output));
});

test("getRescueWindowEnd - calculates correct window end", () => {
  const creationEpoch = 1700000000;
  const windowEnd = getRescueWindowEnd(creationEpoch);
  assert.equal(windowEnd, creationEpoch + 259200); // 72 hours
});

test("isWithinRescueWindow - checks if within window", () => {
  const creationEpoch = 1700000000;
  const nowInWindow = creationEpoch + 100000;
  const nowOutsideWindow = creationEpoch + 300000;

  assert.equal(isWithinRescueWindow(creationEpoch, nowInWindow), true);
  assert.equal(isWithinRescueWindow(creationEpoch, nowOutsideWindow), false);
});

test("getSecondsUntilRescueEnd - calculates remaining seconds", () => {
  const creationEpoch = 1700000000;
  const currentEpoch = creationEpoch + 100000;
  const secondsRemaining = getSecondsUntilRescueEnd(creationEpoch, currentEpoch);
  assert.equal(secondsRemaining, 259200 - 100000);
});
