// Law S0 clean: zero Unicode dashes, zero private constants.
import { createHash } from "node:crypto";
import { keccak256 } from "ethers";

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
// ---------------------------------------------------------------------------
// DML5-A2 (t_d50a0002): verifyStewardPocNInfo — exact JS parity with
// scripts/poc_smt_epoch.py verifyStewardPocNInfo. Fail-closed, zero-RPC.
// ---------------------------------------------------------------------------

export const SIX_ZERO_PINNED_ADDRESSES = Object.freeze([
  "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",
  "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",
  "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",
  "0x9a59fd7274084429fa11ea5575c509a7682062b3",
  "0xfbf30eb4998048d17321fb916366469bc6308acc",
  "0x881d8ef5174cc57393120a9b798462f96d107975",
]);

const RFC6962_DEPTH = 256;

function _rfc6962NodeHash(leftBuf, rightBuf) {
  const payload = Buffer.concat([Buffer.from([0x01]), leftBuf, rightBuf]);
  return Buffer.from(keccak256(payload).replace(/^0x/, ""), "hex");
}

let _rfc6962EmptyChainCache = null;
function _rfc6962EmptyChain() {
  if (_rfc6962EmptyChainCache !== null) return _rfc6962EmptyChainCache;
  const empty = [Buffer.alloc(32)];
  for (let lv = 0; lv < RFC6962_DEPTH; lv++) {
    empty.push(_rfc6962NodeHash(empty[lv], empty[lv]));
  }
  _rfc6962EmptyChainCache = empty;
  return empty;
}

function _sha256Concat(...bufs) {
  return createHash("sha256").update(Buffer.concat(bufs)).digest();
}

function _u64be(value) {
  const buf = Buffer.alloc(8);
  buf.writeBigUInt64BE(BigInt(value));
  return buf;
}

function _u128be(value) {
  const v = BigInt(value);
  const buf = Buffer.alloc(16);
  buf.writeBigUInt64BE(v >> 64n, 0);
  buf.writeBigUInt64BE(v & 0xffffffffffffffffn, 8);
  return buf;
}

function _coerceManifest(raw) {
  if (typeof raw === "string" || raw instanceof Uint8Array) {
    try {
      const text = typeof raw === "string" ? raw : Buffer.from(raw).toString("utf-8");
      const parsed = JSON.parse(text);
      if (parsed !== null && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
      return null;
    } catch {
      return null;
    }
  }
  if (raw !== null && typeof raw === "object" && !Array.isArray(raw)) return raw;
  return null;
}

function _manifestExclusionAddresses(manifest) {
  const addrs = new Set();
  for (const key of ["zero_pinned_exclusions_v34", "sovereign_trinity_exclusions"]) {
    const entries = manifest[key];
    if (!Array.isArray(entries)) continue;
    for (const entry of entries) {
      let addr = null;
      if (typeof entry === "string") addr = entry;
      else if (entry !== null && typeof entry === "object") addr = entry.address;
      if (typeof addr === "string" && /^0x/i.test(addr)) addrs.add(addr.toLowerCase());
    }
  }
  return addrs;
}

function _flattenEpochBlocks(node, out, depth = 0) {
  if (depth > 12 || node === null || typeof node !== "object") return;
  if (Array.isArray(node)) {
    for (const item of node) _flattenEpochBlocks(item, out, depth + 1);
    return;
  }
  const hasEpochId = Object.prototype.hasOwnProperty.call(node, "epoch_id");
  if (
    hasEpochId &&
    ("smt" in node || "epoch_root" in node || "leaves" in node || "proofs" in node || "stewards" in node)
  ) {
    out.push(node);
  }
  for (const value of Object.values(node)) _flattenEpochBlocks(value, out, depth + 1);
}

function _epochBlockRootHex(block) {
  let root = null;
  const smt = block.smt;
  if (smt !== null && typeof smt === "object") root = smt.epoch_root;
  if (root === undefined || root === null) root = block.epoch_root;
  if (typeof root !== "string" || !/^0x/i.test(root)) return null;
  return root.toLowerCase();
}

function _verifyRfc6962InclusionProof(leafHashHex, claimCommitmentHex, sparseSibs, expectedRootHex) {
  try {
    if (typeof leafHashHex !== "string" || !/^0x/i.test(leafHashHex)) return false;
    const running = Buffer.from(leafHashHex.replace(/^0x/i, ""), "hex");
    if (running.length !== 32) return false;
    if (typeof claimCommitmentHex !== "string" || !/^0x/i.test(claimCommitmentHex)) return false;
    const claimText = claimCommitmentHex.replace(/^0x/i, "");
    if (!/^[0-9a-fA-F]{64}$/.test(claimText)) return false;
    const key = BigInt("0x" + claimText);
    const empty = _rfc6962EmptyChain();
    const sibMap = new Map();
    const sibs = Array.isArray(sparseSibs) ? sparseSibs : [];
    for (const item of sibs) {
      const lv = item?.level;
      const hHex = item?.hash;
      if (!Number.isInteger(lv) || lv < 0 || lv >= RFC6962_DEPTH || sibMap.has(lv)) return false;
      if (typeof hHex !== "string" || !/^0x/i.test(hHex)) return false;
      const hRaw = Buffer.from(hHex.replace(/^0x/i, ""), "hex");
      if (hRaw.length !== 32) return false;
      // Non-canonical sibling: an explicit empty-subtree hash is rejected
      // (mirrors Python h_bytes == empty[lv] and index.js sibRaw.equals(curZ)).
      if (hRaw.equals(empty[lv])) return false;
      sibMap.set(lv, hRaw);
    }
    let cur = running;
    for (let lv = 0; lv < RFC6962_DEPTH; lv++) {
      const sib = sibMap.get(lv) ?? empty[lv];
      const bit = (key >> BigInt(lv)) & 1n;
      cur = bit === 1n ? _rfc6962NodeHash(sib, cur) : _rfc6962NodeHash(cur, sib);
    }
    return "0x" + cur.toString("hex") === String(expectedRootHex).toLowerCase();
  } catch {
    return false;
  }
}

function _verifyV1StewardRow(row, smt, rootHex) {
  try {
    const nTag = Buffer.from(String(smt.node_tag), "utf-8");
    const depth = Number(smt.depth);
    const rawN = Buffer.from(String(row.nullifier_commitment).replace(/^0x/i, ""), "hex");
    const pools = [1, 2, 3].map((i) => BigInt(row[`pool${i}_wei`]));
    const epochId = BigInt(row.epoch_id);
    if (depth !== RFC6962_DEPTH || rawN.length !== 32) return [false, 0];
    if (epochId < 0n || epochId >= 1n << 64n) return [false, 0];
    if (pools.some((v) => v < 0n || v >= 1n << 128n)) return [false, 0];
    const empty = [Buffer.alloc(32)];
    for (let lv = 0; lv < depth; lv++) empty.push(_sha256Concat(nTag, empty[lv], empty[lv]));
    const leaf = _sha256Concat(
      Buffer.from(String(smt.leaf_tag), "utf-8"),
      _u64be(epochId),
      rawN,
      _u128be(pools[0]),
      _u128be(pools[1]),
      _u128be(pools[2])
    );
    const siblings = Array.isArray(row.siblings) ? row.siblings : [];
    const sibs = new Map();
    for (const s of siblings) {
      sibs.set(Number(s.level), Buffer.from(String(s.hash).replace(/^0x/i, ""), "hex"));
    }
    if ("0x" + leaf.toString("hex") !== String(row.leaf).toLowerCase()) return [false, 0];
    if (sibs.size !== siblings.length) return [false, 0];
    for (const [lv, h] of sibs) {
      if (!(lv >= 0 && lv < depth) || h.length !== 32) return [false, 0];
    }
    let run = leaf;
    const k = BigInt("0x" + rawN.toString("hex"));
    for (let lv = 0; lv < depth; lv++) {
      const sib = sibs.get(lv) ?? empty[lv];
      const bit = (k >> BigInt(lv)) & 1n;
      run = _sha256Concat(nTag, bit === 1n ? Buffer.concat([sib, run]) : Buffer.concat([run, sib]));
    }
    const nInfoRaw = row.n_info ?? 0;
    const nInfo = Number.isInteger(Number(nInfoRaw)) ? Number(nInfoRaw) : 0;
    return ["0x" + run.toString("hex") === String(rootHex).toLowerCase(), nInfo];
  } catch {
    return [false, 0];
  }
}

/**
 * Verify a subject's PoC n_info claim across every epoch block in a manifest.
 *
 * Exact parity with scripts/poc_smt_epoch.py verifyStewardPocNInfo:
 *  - accepts a parsed manifest object or raw JSON string/bytes (invalid ->
 *    reason "bad_manifest");
 *  - rejects non-0x subjects (reason "bad_subject");
 *  - subjects inside the union of SIX_ZERO_PINNED_ADDRESSES,
 *    zero_pinned_exclusions_v34 and sovereign_trinity_exclusions are excluded
 *    at 0 TANDA ({ok: true, n_info: 0, claimable_wei: 0, excluded: true});
 *  - epoch blocks are recursively flattened from epochs[],
 *    smt_v2_rfc6962_chain480.{epoch1_dogfood_rollup, epoch1_3steward_sample,
 *    epoch_rollup, current_rollup, epochs}, top-level proofs/leaves (v2) and
 *    top-level stewards/smt (v1), filtered by options.epochId when given,
 *    sorted descending by epoch_id;
 *  - root_hex resolves from block.smt.epoch_root || block.epoch_root; any
 *    tampered matching epoch halts fail-closed immediately with no fallback
 *    to older epochs;
 *  - returns the latest match plus matched_epochs (sorted unique ascending)
 *    and cumulative_n_info (sum of n_info).
 *
 * @param {object|string|Buffer} manifestInput parsed manifest or raw JSON
 * @param {string} subject 0x-prefixed claim commitment / nullifier / address
 * @param {{epochId?: number}} [options]
 */
export function verifyStewardPocNInfo(manifestInput, subject, options = {}) {
  const manifest = _coerceManifest(manifestInput);
  if (manifest === null) return { ok: false, n_info: 0, reason: "bad_manifest" };
  if (typeof subject !== "string" || !/^0x/i.test(subject)) {
    return { ok: false, n_info: 0, reason: "bad_subject" };
  }
  const subjectLower = subject.toLowerCase();
  if (
    SIX_ZERO_PINNED_ADDRESSES.includes(subjectLower) ||
    _manifestExclusionAddresses(manifest).has(subjectLower)
  ) {
    return { ok: true, n_info: 0, claimable_wei: 0, excluded: true };
  }

  const epochIdFilter = options && options.epochId !== undefined && options.epochId !== null
    ? Number(options.epochId)
    : null;
  const blocks = [];
  _flattenEpochBlocks(manifest, blocks);
  const candidates = [];
  for (const block of blocks) {
    const eidRaw = block.epoch_id;
    if (!Number.isInteger(eidRaw) || eidRaw < 0 || eidRaw >= 2 ** 53) continue;
    if (epochIdFilter !== null && !Number.isInteger(epochIdFilter)) continue;
    if (epochIdFilter !== null && eidRaw !== epochIdFilter) continue;
    const rootHex = _epochBlockRootHex(block);
    if (rootHex === null) continue;
    const leaves = Array.isArray(block.leaves) ? block.leaves : [];
    const proofs = Array.isArray(block.proofs) ? block.proofs : [];
    const leavesByClaim = new Map();
    for (const l of leaves) {
      if (l !== null && typeof l === "object" && typeof l.claim_commitment === "string" && /^0x/i.test(l.claim_commitment)) {
        leavesByClaim.set(l.claim_commitment.toLowerCase(), l);
      }
    }
    const proofsByClaim = new Map();
    for (const p of proofs) {
      if (p !== null && typeof p === "object" && typeof p.claim_commitment === "string" && /^0x/i.test(p.claim_commitment)) {
        proofsByClaim.set(p.claim_commitment.toLowerCase(), p);
      }
    }
    if (leavesByClaim.has(subjectLower) || proofsByClaim.has(subjectLower)) {
      candidates.push({ eid: eidRaw, block, rootHex, kind: "v2", leavesByClaim, proofsByClaim });
      continue;
    }
    const stewards = Array.isArray(block.stewards) ? block.stewards : [];
    const rows = stewards.filter(
      (r) => r !== null && typeof r === "object" &&
        typeof r.nullifier_commitment === "string" &&
        r.nullifier_commitment.toLowerCase() === subjectLower
    );
    if (rows.length > 0) {
      candidates.push({ eid: eidRaw, block, rootHex, kind: "v1", rows });
    }
  }

  // Newest-first: any tampered matching epoch halts fail-closed immediately.
  candidates.sort((a, b) => b.eid - a.eid);
  const matched = [];
  for (const cand of candidates) {
    if (cand.kind === "v2") {
      const leaf = cand.leavesByClaim.get(subjectLower);
      const proof = cand.proofsByClaim.get(subjectLower);
      if (leaf === undefined || proof === undefined) {
        return { ok: false, n_info: 0, reason: "invalid_proof", epoch_id: cand.eid };
      }
      const flags = Number(leaf.flags ?? 0);
      if (!Number.isInteger(flags) || flags < 0 || flags >= 256) {
        return { ok: false, n_info: 0, reason: "bounds", epoch_id: cand.eid };
      }
      const origin = leaf.leaf_origin;
      if (origin === undefined || origin === null) {
        return { ok: false, n_info: 0, reason: "bad_leaf_origin", epoch_id: cand.eid };
      }
      const ok = _verifyRfc6962InclusionProof(
        String(proof.leaf_hash ?? ""),
        String(proof.claim_commitment ?? ""),
        proof.non_empty_bitmap ?? [],
        cand.rootHex
      );
      if (!ok) {
        return { ok: false, n_info: 0, reason: "invalid_proof", epoch_id: cand.eid };
      }
      matched.push({ eid: cand.eid, rootHex: cand.rootHex, nInfo: 1, extra: { leaf_origin: origin, flags } });
    } else {
      const row = cand.rows[0];
      const smt = cand.block.smt !== null && typeof cand.block.smt === "object" ? cand.block.smt : {};
      const [ok, nInfo] = _verifyV1StewardRow(row, smt, cand.rootHex);
      if (!ok) {
        return { ok: false, n_info: 0, reason: "invalid_proof", epoch_id: cand.eid };
      }
      matched.push({ eid: cand.eid, rootHex: cand.rootHex, nInfo, extra: {} });
    }
  }

  if (matched.length === 0) {
    return { ok: false, n_info: 0, reason: "not_found" };
  }

  matched.sort((a, b) => b.eid - a.eid);
  const latest = matched[0];
  const matchedEpochs = Array.from(new Set(matched.map((m) => m.eid))).sort((a, b) => a - b);
  const result = {
    ok: true,
    n_info: latest.nInfo,
    claimable_wei: 0,
    excluded: false,
    epoch_id: latest.eid,
    root_hex: latest.rootHex,
    matched_epochs: matchedEpochs,
    cumulative_n_info: matched.reduce((acc, m) => acc + m.nInfo, 0),
  };
  Object.assign(result, latest.extra);
  return result;
}
