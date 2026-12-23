/**
 * tandapoc-epochs.json epochPipelineRoot (TSE-P2-RT) verifier tests
 * (Wave CEO-3E, card t_9d122222).
 *
 * The repo ships no epochs fixture inside packages/trust-guard, so these
 * tests define the manifest contract locally: a well-formed content root
 * (0x digest, CIDv0, or CIDv1 base32) plus a present TSE-P2-RT pipeline
 * memory anchor. All checks are pure local validation (zero-RPC).
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  EPOCH_PIPELINE_ANCHOR_TAG,
  EPOCH_CODE,
  isWellFormedContentRoot,
  extractPipelineMemoryAnchor,
  verifyEpochPipelineRoot,
} from "../src/epoch_pipeline_verifier.mjs";

const DIGEST_ROOT = "0x" + "ab".repeat(32);
const CIDV0_ROOT = "Qm" + "T78zSuB7SdhKiZeLQEgrwzcwLAckfgXsgvky5UQQSBV7"; // 46 chars total
const CIDV1_ROOT = "bafybeiemf5vf4u2he7bk2n5xz3pwqbsxtgm4pn3v5bhpq2qn7mdzy7e5a4";

function manifest(overrides = {}) {
  return {
    registry: "tandapoc-epochs",
    version: "53",
    epochPipelineRoot: DIGEST_ROOT,
    pipelineMemoryAnchor: EPOCH_PIPELINE_ANCHOR_TAG,
    ...overrides,
  };
}

test("content root shapes: 0x digest, CIDv0, and CIDv1 base32 are well formed", () => {
  assert.equal(isWellFormedContentRoot(DIGEST_ROOT), true);
  assert.equal(isWellFormedContentRoot(CIDV0_ROOT), true);
  assert.equal(isWellFormedContentRoot(CIDV1_ROOT), true);
  assert.equal(isWellFormedContentRoot("not-a-root"), false);
  assert.equal(isWellFormedContentRoot("0x1234"), false);
  assert.equal(isWellFormedContentRoot(""), false);
  assert.equal(isWellFormedContentRoot(null), false);
  assert.equal(isWellFormedContentRoot(42), false);
});

test("verifier: well-formed manifest with TSE-P2-RT anchor passes", () => {
  const res = verifyEpochPipelineRoot(manifest());
  assert.equal(res.ok, true);
  assert.equal(res.code, EPOCH_CODE.OK);
  assert.equal(res.epochPipelineRoot, DIGEST_ROOT);
  assert.equal(res.anchor, EPOCH_PIPELINE_ANCHOR_TAG);
});

test("verifier: CID roots pass the same gate as 0x digests", () => {
  for (const root of [CIDV0_ROOT, CIDV1_ROOT]) {
    const res = verifyEpochPipelineRoot(manifest({ epochPipelineRoot: root }));
    assert.equal(res.ok, true, `root ${root} should verify`);
  }
});

test("verifier: nested pipelineMemory.anchor carrier is accepted", () => {
  const res = verifyEpochPipelineRoot(
    manifest({ pipelineMemoryAnchor: undefined, pipelineMemory: { anchor: EPOCH_PIPELINE_ANCHOR_TAG } })
  );
  assert.equal(res.ok, true);
  assert.equal(res.anchor, EPOCH_PIPELINE_ANCHOR_TAG);
});

test("verifier: missing or malformed epochPipelineRoot is rejected", () => {
  const missing = verifyEpochPipelineRoot(manifest({ epochPipelineRoot: undefined }));
  assert.equal(missing.ok, false);
  assert.equal(missing.code, EPOCH_CODE.ROOT_MISSING);
  const malformed = verifyEpochPipelineRoot(manifest({ epochPipelineRoot: "TSE-P2-RT" }));
  assert.equal(malformed.ok, false);
  assert.equal(malformed.code, EPOCH_CODE.ROOT_MALFORMED);
});

test("verifier: missing or mismatched pipeline memory anchor is rejected", () => {
  const missing = verifyEpochPipelineRoot(manifest({ pipelineMemoryAnchor: undefined }));
  assert.equal(missing.ok, false);
  assert.equal(missing.code, EPOCH_CODE.ANCHOR_MISSING);
  const mismatch = verifyEpochPipelineRoot(manifest({ pipelineMemoryAnchor: "TSE-P1-LF" }));
  assert.equal(mismatch.ok, false);
  assert.equal(mismatch.code, EPOCH_CODE.ANCHOR_MISMATCH);
});

test("verifier: malformed manifests are rejected fail-closed", () => {
  for (const bad of [null, undefined, "tandapoc-epochs", [1, 2, 3]]) {
    const res = verifyEpochPipelineRoot(bad);
    assert.equal(res.ok, false);
    assert.equal(res.code, EPOCH_CODE.MANIFEST_MALFORMED);
  }
});

test("anchor extractor: top-level, nested, and snake_case carriers", () => {
  assert.equal(extractPipelineMemoryAnchor(manifest()), EPOCH_PIPELINE_ANCHOR_TAG);
  assert.equal(
    extractPipelineMemoryAnchor(manifest({ pipelineMemoryAnchor: undefined, pipeline_memory: { anchor: EPOCH_PIPELINE_ANCHOR_TAG } })),
    EPOCH_PIPELINE_ANCHOR_TAG
  );
  assert.equal(extractPipelineMemoryAnchor({}), null);
  assert.equal(extractPipelineMemoryAnchor(null), null);
});