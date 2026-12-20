/**
 * Zero-dependency node:test fixture for card t_9d121401.
 * Validates harley_leg1_attestation_vectors.json integrity and ERR band
 * mapping with node builtins only (node:test, node:assert, node:fs).
 * Signature-level checks live in the ethers-backed ephemeral lane; this
 * file is the data gate. packages/trust-guard/src stays strictly JS
 * verification, zero scoring, zero enclave tokens.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const VECTORS_PATH = path.join(__dirname, "harley_leg1_attestation_vectors.json");

const ERR_CODES = ["ERR_QUARANTINED_VETO", "ERR_NONCE_ALREADY_SPENT", "ERR_LEASE_EXPIRED"];

// Contract constants mirrored from src/index.js (fixture stays zero-dep).
const BANDS = {
  DEGRADED: ["ISSUER_STATUS_DEGRADED", "LEASE_NOT_YET_ACTIVE", "LEASE_EXPIRED"],
  QUARANTINED: [
    "ATTESTATION_MALFORMED", "SIGNATURE_INVALID", "ISSUER_NOT_TRUSTED",
    "ISSUER_MISMATCH", "CHAIN_MISMATCH", "ATTESTATION_QUARANTINED",
  ],
};

function loadVectors() {
  const raw = readFileSync(VECTORS_PATH);
  return { raw, doc: JSON.parse(raw.toString("utf8")) };
}

test("vectors file is Law S0 byte-clean (LF, no BOM, trailing LF)", () => {
  const { raw } = loadVectors();
  assert.ok(!raw.includes(13), "no CR bytes");
  assert.ok(!(raw[0] === 0xef && raw[1] === 0xbb && raw[2] === 0xbf), "no BOM");
  assert.equal(raw[raw.length - 1], 10, "trailing LF");
  const s = raw.toString("utf8");
  assert.ok(!s.includes("\u2014") && !s.includes("\u2013"), "no em or en dashes");
});

test("suite carries each ERR code exactly once", () => {
  const { doc } = loadVectors();
  assert.equal(doc.suite, "harley_leg1_attestation_vectors");
  const errs = doc.vectors.map((v) => v.err).sort();
  assert.deepEqual(errs, [...ERR_CODES].sort());
});

test("ERR_LEASE_EXPIRED vector maps to the recoverable DEGRADED band", () => {
  const { doc } = loadVectors();
  const v = doc.vectors.find((x) => x.err === "ERR_LEASE_EXPIRED");
  assert.equal(v.expected.decision, "DEGRADED");
  assert.equal(v.expected.code, "LEASE_EXPIRED");
  assert.equal(v.expected.recoverable, true);
  assert.ok(BANDS.DEGRADED.includes(v.expected.code));
  assert.ok(v.attestation.leaseExpiry < doc.now, "lease window closed before now");
});

test("ERR_QUARANTINED_VETO maps to the terminal QUARANTINED band", () => {
  const { doc } = loadVectors();
  const v = doc.vectors.find((x) => x.err === "ERR_QUARANTINED_VETO");
  assert.equal(v.expected.decision, "QUARANTINED");
  assert.equal(v.expected.code, "ATTESTATION_QUARANTINED");
  assert.equal(v.expected.recoverable, false);
  assert.ok(BANDS.QUARANTINED.includes(v.expected.code));
  assert.equal(v.attestation.status, 2);
  const overlap = BANDS.DEGRADED.filter((c) => BANDS.QUARANTINED.includes(c));
  assert.equal(overlap.length, 0, "bands are disjoint");
});

test("ERR_NONCE_ALREADY_SPENT vector carries a bytes32 nonce for the registry boundary", () => {
  const { doc } = loadVectors();
  const v = doc.vectors.find((x) => x.err === "ERR_NONCE_ALREADY_SPENT");
  assert.equal(v.expected.code, "ERR_NONCE_ALREADY_SPENT");
  assert.match(v.attestation.nonce, /^0x[0-9a-fA-F]{64}$/);
});

test("every vector shape-validates against the src contract", () => {
  const { doc } = loadVectors();
  for (const v of doc.vectors) {
    const a = v.attestation;
    assert.match(a.subject, /^0x[0-9a-fA-F]{40}$/);
    assert.match(a.issuer, /^0x[0-9a-fA-F]{40}$/);
    assert.match(a.nonce, /^0x[0-9a-fA-F]{64}$/);
    assert.ok(a.capacity > 0);
    assert.ok(a.leaseStart < a.leaseExpiry);
    assert.equal(a.chainId, doc.chain_id);
    assert.ok([0, 1, 2].includes(a.status));
  }
});
