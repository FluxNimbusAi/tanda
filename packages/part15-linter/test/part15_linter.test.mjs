import test from "node:test";
import assert from "node:assert/strict";
import { lintPart15 } from "../src/index.mjs";

test("lintPart15 passes clean input", () => {
  const result = lintPart15({});
  assert.equal(result.ok, true);
  assert.equal(result.verdict, "PASS");
  assert.equal(result.rules_checked, 3);
});

test("lintPart15 flags P15-CUSTODY violation", () => {
  const result = lintPart15({ refundExpired: true });
  assert.equal(result.ok, false);
  assert.ok(result.findings.some(f => f.rule === 'P15-CUSTODY'));
});

test("lintPart15 flags P15-PASSIVE violation", () => {
  const result = lintPart15({ description: "high APY returns" });
  assert.equal(result.ok, false);
  assert.ok(result.findings.some(f => f.rule === 'P15-PASSIVE'));
});

test("lintPart15 flags P15-PII violation", () => {
  const result = lintPart15({ publicSchema: ["email"] });
  assert.equal(result.ok, false);
  assert.ok(result.findings.some(f => f.rule === 'P15-PII'));
});
