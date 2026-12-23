// Law S0 clean: zero Unicode dashes, zero private constants.
/**
 * tandapoc-epochs.json epochPipelineRoot (TSE-P2-RT) verifier.
 *
 * Self-contained by design: the repo does not ship a tandapoc-epochs.json
 * fixture inside packages/trust-guard, so this module defines and checks
 * the manifest contract locally. Zero-RPC: pure local validation with no
 * network or chain calls.
 *
 * Manifest contract:
 *  - manifest.epochPipelineRoot must be a well-formed content root:
 *      a 0x-prefixed 64-hex digest, a CIDv0 (Qm...), or a CIDv1 base32
 *      (baf... / bag...) content identifier.
 *  - the pipeline memory anchor must be present and equal to TSE-P2-RT,
 *    carried either as manifest.pipelineMemoryAnchor or as
 *    manifest.pipelineMemory.anchor (snake_case aliases accepted).
 */

export const EPOCH_PIPELINE_ANCHOR_TAG = "TSE-P2-RT";
export const EPOCH_PIPELINE_MEMORY_KEY = "v53_pipeline_memory";

export const EPOCH_CODE = Object.freeze({
  OK: "EPOCH_OK",
  MANIFEST_MALFORMED: "ERR_EPOCH_MANIFEST_MALFORMED",
  ROOT_MISSING: "ERR_EPOCH_ROOT_MISSING",
  ROOT_MALFORMED: "ERR_EPOCH_ROOT_MALFORMED",
  ANCHOR_MISSING: "ERR_PIPELINE_ANCHOR_MISSING",
  ANCHOR_MISMATCH: "ERR_PIPELINE_ANCHOR_MISMATCH",
});

const BYTES32_ROOT = /^0x[0-9a-fA-F]{64}$/;
const CIDV0_ROOT = /^Qm[1-9A-HJ-NP-Za-km-z]{44}$/;
const CIDV1_BASE32_ROOT = /^b[a-z2-7]{40,}$/;

/**
 * True when the value is a well-formed content root: a 0x-prefixed
 * 64-hex digest, a CIDv0, or a CIDv1 base32 identifier.
 */
export function isWellFormedContentRoot(value) {
  if (typeof value !== "string") return false;
  const v = value.trim();
  return BYTES32_ROOT.test(v) || CIDV0_ROOT.test(v) || CIDV1_BASE32_ROOT.test(v);
}

/**
 * Extract the pipeline memory anchor from a manifest, accepting the
 * top-level and nested carrier shapes. Returns the trimmed anchor
 * string or null when absent.
 */
export function extractPipelineMemoryAnchor(manifest) {
  if (!manifest || typeof manifest !== "object") return null;
  const direct = manifest.pipelineMemoryAnchor ?? manifest.pipeline_memory_anchor;
  if (typeof direct === "string" && direct.trim().length > 0) return direct.trim();
  const nested = manifest.pipelineMemory ?? manifest.pipeline_memory;
  if (
    nested &&
    typeof nested === "object" &&
    typeof nested.anchor === "string" &&
    nested.anchor.trim().length > 0
  ) {
    return nested.anchor.trim();
  }
  return null;
}

/**
 * Validate an epochs manifest's epochPipelineRoot field (the TSE-P2-RT
 * v53_pipeline_memory anchor). Fail-closed: malformed manifests, missing
 * or malformed content roots, and missing or mismatched anchors are all
 * rejected with explicit codes. Zero-RPC: no network or chain calls.
 *
 * @param {object} manifest  parsed tandapoc-epochs.json content
 * @returns {{ok: boolean, code: string, reason: string, epochPipelineRoot?: string, anchor?: string}}
 */
export function verifyEpochPipelineRoot(manifest) {
  if (!manifest || typeof manifest !== "object" || Array.isArray(manifest)) {
    return { ok: false, code: EPOCH_CODE.MANIFEST_MALFORMED, reason: "epochs manifest must be an object" };
  }
  const root = manifest.epochPipelineRoot;
  if (root === undefined || root === null || (typeof root === "string" && root.trim().length === 0)) {
    return { ok: false, code: EPOCH_CODE.ROOT_MISSING, reason: "epochPipelineRoot is missing" };
  }
  if (!isWellFormedContentRoot(root)) {
    return {
      ok: false,
      code: EPOCH_CODE.ROOT_MALFORMED,
      reason: `epochPipelineRoot ${String(root)} is not a well-formed content root (0x digest or CID)`,
    };
  }
  const anchor = extractPipelineMemoryAnchor(manifest);
  if (anchor === null) {
    return {
      ok: false,
      code: EPOCH_CODE.ANCHOR_MISSING,
      reason: "pipeline memory anchor is missing (expected pipelineMemoryAnchor or pipelineMemory.anchor)",
    };
  }
  if (anchor !== EPOCH_PIPELINE_ANCHOR_TAG) {
    return {
      ok: false,
      code: EPOCH_CODE.ANCHOR_MISMATCH,
      reason: `pipeline memory anchor ${anchor} != ${EPOCH_PIPELINE_ANCHOR_TAG}`,
    };
  }
  return {
    ok: true,
    code: EPOCH_CODE.OK,
    epochPipelineRoot: String(root).trim(),
    anchor,
    reason: `epochPipelineRoot is a well-formed content root bound to the ${EPOCH_PIPELINE_ANCHOR_TAG} ${EPOCH_PIPELINE_MEMORY_KEY} anchor`,
  };
}

// Wave CEO-3G (v3.4 / v5.4): additive co_mining manifest and O(1) dormant sweep
// policy verifiers. Pure local zero-RPC checks; preserves v3.3 backwards compatibility.
export const CO_MINING_BURN_KEYS = Object.freeze([
  "hbs_damping_burn",
  "genesis_zero_pin_burn",
  "aging_subdust_burn",
  "dormant_expiry_burn",
]);

export const COMINING_MIN_H_CLAIM_EPOCHS = 26;
export const COMINING_MIN_RECOVERY_HOLD_DAYS = 90;

export const COMINING_CODE = Object.freeze({
  OK: "COMINING_OK",
  BLOCK_MISSING: "ERR_COMINING_MISSING",
  FIELD_INVALID: "ERR_COMINING_FIELD_INVALID",
  ROOT_INVALID: "ERR_COMINING_HERITAGE_ROOT_INVALID",
  BURN_COUNTER_INVALID: "ERR_COMINING_BURN_COUNTER_INVALID",
  POLICY_INVALID: "ERR_DORMANT_POLICY_INVALID",
});

function isDecimalWeiString(v) {
  return typeof v === "string" && /^\d+$/.test(v);
}

/**
 * Verify the additive v3.4 co_mining section on tandapoc-epochs.json.
 * Fails closed if co_mining is absent or violates schema constraints.
 */
export function verifyCoMiningManifest(manifest) {
  if (!manifest || typeof manifest !== "object" || Array.isArray(manifest)) {
    return { ok: false, code: EPOCH_CODE.MANIFEST_MALFORMED, reason: "epochs manifest must be an object" };
  }
  const cm = manifest.co_mining;
  if (!cm || typeof cm !== "object" || Array.isArray(cm)) {
    return { ok: false, code: COMINING_CODE.BLOCK_MISSING, reason: "co_mining block is missing" };
  }
  for (const arrKey of ["frontier_leaves", "heritage_leaves"]) {
    if (!Array.isArray(cm[arrKey])) {
      return {
        ok: false,
        code: COMINING_CODE.FIELD_INVALID,
        reason: `co_mining.${arrKey} must be an array`,
      };
    }
  }
  const hClaims = cm.h_claims;
  if (!Array.isArray(hClaims)) {
    const isPlainObj = Boolean(hClaims) && typeof hClaims === "object";
    if (!isPlainObj || !verifyDormantSweepPolicy(hClaims).ok) {
      return {
        ok: false,
        code: COMINING_CODE.FIELD_INVALID,
        reason: "co_mining.h_claims must be an array or a valid dormant sweep policy object",
      };
    }
  }
  if (!isWellFormedContentRoot(cm.active_heritage_root)) {
    return {
      ok: false,
      code: COMINING_CODE.ROOT_INVALID,
      reason: "co_mining.active_heritage_root must be a well-formed 0x digest or CID",
    };
  }
  if (!isDecimalWeiString(cm.shadow_attributed_wei)) {
    return {
      ok: false,
      code: COMINING_CODE.FIELD_INVALID,
      reason: "co_mining.shadow_attributed_wei must be a decimal wei string",
    };
  }
  const burns = cm.burn_counters_wei;
  if (!burns || typeof burns !== "object" || Array.isArray(burns)) {
    return {
      ok: false,
      code: COMINING_CODE.BURN_COUNTER_INVALID,
      reason: "co_mining.burn_counters_wei must be an object",
    };
  }
  for (const key of CO_MINING_BURN_KEYS) {
    if (!isDecimalWeiString(burns[key])) {
      return {
        ok: false,
        code: COMINING_CODE.BURN_COUNTER_INVALID,
        reason: `co_mining.burn_counters_wei.${key} must be a decimal wei string`,
      };
    }
  }
  return {
    ok: true,
    code: COMINING_CODE.OK,
    activeHeritageRoot: String(cm.active_heritage_root).trim(),
    shadowAttributedWei: cm.shadow_attributed_wei,
    reason: "co_mining block passed v3.4 additive manifest validation",
  };
}

/**
 * Verify O(1) dormant epoch sweep policy parameters:
 * H_claim >= 26 healthy Chain-480 epochs, recoveryHoldDays >= 90,
 * and fail-closed in_recovery=HOLD semantics.
 */
export function verifyDormantSweepPolicy(policy) {
  if (!policy || typeof policy !== "object" || Array.isArray(policy)) {
    return { ok: false, code: COMINING_CODE.POLICY_INVALID, reason: "policy must be an object" };
  }
  const hClaim = policy.hClaimEpochs ?? policy.h_claim_epochs;
  const recoveryDays = policy.recoveryHoldDays ?? policy.recovery_hold_days;
  const inRecoveryAction = policy.inRecoveryAction ?? policy.in_recovery_action;
  if (!Number.isInteger(hClaim) || hClaim < COMINING_MIN_H_CLAIM_EPOCHS) {
    return {
      ok: false,
      code: COMINING_CODE.POLICY_INVALID,
      reason: `hClaimEpochs must be an integer >= ${COMINING_MIN_H_CLAIM_EPOCHS}`,
    };
  }
  if (!Number.isInteger(recoveryDays) || recoveryDays < COMINING_MIN_RECOVERY_HOLD_DAYS) {
    return {
      ok: false,
      code: COMINING_CODE.POLICY_INVALID,
      reason: `recoveryHoldDays must be an integer >= ${COMINING_MIN_RECOVERY_HOLD_DAYS}`,
    };
  }
  if (inRecoveryAction !== "HOLD") {
    return {
      ok: false,
      code: COMINING_CODE.POLICY_INVALID,
      reason: "inRecoveryAction must be HOLD (fail-closed)",
    };
  }
  return {
    ok: true,
    code: COMINING_CODE.OK,
    hClaimEpochs: hClaim,
    recoveryHoldDays: recoveryDays,
    inRecoveryAction: "HOLD",
    reason: "dormant sweep policy satisfies H_claim >= 26 and +90d HOLD invariants",
  };
}