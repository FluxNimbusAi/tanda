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