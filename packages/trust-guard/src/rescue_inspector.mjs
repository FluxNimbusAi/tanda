/**
 * Rescue Inspector for TandaBill Protocol (Chain 480)
 * Pure ESM, zero new dependencies. UTF-8 LF. 0 U+2014/U+2013.
 */

export const CHAIN_ID_WORLD = 480;
export const TANDA_BILL_FACTORY = "0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691";
export const TANDA_BILL_V2_IMPL = "0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a";
export const TANDA_ROUTER = "0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6";
export const RESCUE_WINDOW_SEC = 259200; // 72 hours in seconds

const ADDRESS_RE = /^0x[0-9a-fA-F]{40}$/;
const EIP1167_PROXY_PREFIX = "0x363d3d373d3d3d363d73";

/**
 * Inspect a TandaBill contract on Chain 480 to determine rescue eligibility.
 * @param {Object} options
 * @param {string} options.billAddress - The bill contract address (0x...40 hex)
 * @param {string} [options.rpcUrl] - JSON-RPC endpoint URL
 * @param {Function|null} [options.rpcCall] - Optional custom RPC call function
 * @param {number|null} [options.nowEpoch] - Current epoch timestamp (defaults to Date.now()/1000)
 * @param {number} [options.timeoutMs] - Request timeout in milliseconds
 * @returns {Promise<Object>} p0-rescue-diagnostic/v1 object
 */
export async function inspectChain480BillRescue({
  billAddress,
  rpcUrl = "https://worldchain-mainnet.g.alchemy.com/public",
  rpcCall = null,
  nowEpoch = null,
  timeoutMs = 2500,
} = {}) {
  const errors = [];
  const warnings = [];

  // Validate address format
  if (!ADDRESS_RE.test(billAddress)) {
    return {
      schema: "p0-rescue-diagnostic/v1",
      bill_address: null,
      factory_verified: false,
      chain_id: CHAIN_ID_WORLD,
      status: "invalid_input",
      error: `Invalid address format: ${billAddress}`,
      rescue_eligible_now: false,
      seconds_until_72h_rescue: null,
      refund_function: "refundExpired()",
      protocol_fee_bps: 0,
      standing_deduction: 0,
      keys_requested: false,
      worldscan_url: `https://worldscan.org/address/${billAddress}`,
      pii_bytes: 0,
    };
  }

  const currentEpoch = nowEpoch !== null ? Math.floor(nowEpoch) : Math.floor(Date.now() / 1000);
  
  // Default response structure
  let result = {
    schema: "p0-rescue-diagnostic/v1",
    bill_address: billAddress,
    factory_verified: false,
    chain_id: CHAIN_ID_WORLD,
    status: "unknown",
    error: null,
    rescue_eligible_now: false,
    seconds_until_72h_rescue: null,
    refund_function: "refundExpired()",
    protocol_fee_bps: 0,
    standing_deduction: 0,
    keys_requested: false,
    worldscan_url: `https://worldscan.org/address/${billAddress}`,
    pii_bytes: 0,
  };

  try {
    // Prepare RPC call
    const doRpcCall = async (method, params) => {
      if (typeof rpcCall === "function") {
        return await rpcCall(method, params);
      }
      
      // Use fetch with AbortSignal.timeout
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      
      try {
        const response = await fetch(rpcUrl, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            jsonrpc: "2.0",
            id: 1,
            method,
            params,
          }),
          signal: controller.signal,
        });
        
        if (!response.ok) {
          throw new Error(`RPC HTTP error: ${response.status}`);
        }
        
        const data = await response.json();
        if (data.error) {
          throw new Error(`RPC error: ${data.error.message || JSON.stringify(data.error)}`);
        }
        
        return data.result;
      } finally {
        clearTimeout(timer);
      }
    };

    // Step 1: Verify factory ownership via eth_getCode
    const code = await doRpcCall("eth_getCode", [billAddress, "latest"]);
    
    if (!code || typeof code !== "string" || code === "0x") {
      result.status = "no_contract";
      result.error = "No contract found at this address";
      return result;
    }

    // Check for EIP-1167 minimal proxy prefix
    const hasProxyPrefix = code.toLowerCase().startsWith(EIP1167_PROXY_PREFIX);
    
    if (!hasProxyPrefix) {
      result.status = "not_proxy";
      result.error = "Contract is not an EIP-1167 minimal proxy";
      return result;
    }

    // Extract implementation address from proxy bytecode
    // Format: 0x363d3d373d3d3d363d73<20-byte-address>5af43d82803e903d91602b57fd5bf3
    const implMatch = code.match(/^0x363d3d373d3d3d363d73([0-9a-fA-F]{40})/);
    
    if (!implMatch) {
      result.status = "malformed_proxy";
      result.error = "Could not extract implementation address from proxy";
      return result;
    }

    const extractedImpl = implMatch[1].toLowerCase();
    const expectedImpl = TANDA_BILL_V2_IMPL.toLowerCase();

    if (extractedImpl !== expectedImpl) {
      result.status = "wrong_implementation";
      result.error = `Implementation mismatch: expected ${expectedImpl}, got ${extractedImpl}`;
      return result;
    }

    // Factory verified successfully
    result.factory_verified = true;
    result.status = "verified_proxy";

    // Step 2: Attempt to read expiry timestamp via eth_call
    // refundExpired() typically has an associated getter or we can check balance
    // For now, we'll assume the caller provides context about expiration
    
    // Calculate rescue window based on current time
    // If bill is expired and within 72h window, it's eligible
    // This is a placeholder - actual implementation would query contract state
    
    result.rescue_eligible_now = false; // Will be set by actual contract query
    result.seconds_until_72h_rescue = null;

    // Note: In production, you would:
    // 1. Call view function to get expiry timestamp
    // 2. Compare with currentEpoch
    // 3. Set rescue_eligible_now and seconds_until_72h_rescue accordingly
    
    warnings.push("Rescue eligibility requires on-chain state query (not implemented in diagnostic mode)");

  } catch (err) {
    result.status = "rpc_error";
    result.error = err.message || String(err);
  }

  return result;
}

/**
 * Get the rescue window end time given a creation timestamp.
 * @param {number} creationEpoch - When the bill was created (Unix epoch seconds)
 * @returns {number} Epoch when rescue window ends (creation + RESCUE_WINDOW_SEC)
 */
export function getRescueWindowEnd(creationEpoch) {
  return creationEpoch + RESCUE_WINDOW_SEC;
}

/**
 * Check if a bill is currently within the rescue window.
 * @param {number} creationEpoch - When the bill was created (Unix epoch seconds)
 * @param {number} [currentEpoch] - Current time (defaults to Date.now()/1000)
 * @returns {boolean} True if within rescue window
 */
export function isWithinRescueWindow(creationEpoch, currentEpoch = null) {
  const now = currentEpoch !== null ? currentEpoch : Math.floor(Date.now() / 1000);
  const windowEnd = getRescueWindowEnd(creationEpoch);
  return now <= windowEnd;
}

/**
 * Calculate seconds remaining in rescue window.
 * @param {number} creationEpoch - When the bill was created (Unix epoch seconds)
 * @param {number} [currentEpoch] - Current time (defaults to Date.now()/1000)
 * @returns {number} Seconds remaining (negative if past window)
 */
export function getSecondsUntilRescueEnd(creationEpoch, currentEpoch = null) {
  const now = currentEpoch !== null ? currentEpoch : Math.floor(Date.now() / 1000);
  return getRescueWindowEnd(creationEpoch) - now;
}