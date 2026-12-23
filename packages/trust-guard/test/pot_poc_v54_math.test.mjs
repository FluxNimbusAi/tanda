import { test } from "node:test";
import assert from "node:assert/strict";
import {
  POT_POC_V54_VECTORS,
  POT_POC_V54_VECTORS_SHA256,
  DYAD_ZERO_PINNED_PRINCIPALS,
  verifyPotPocV54Vectors,
  verifyBootstrapDyadCycle,
  computeAntiHitAndRunCapMicros,
  computeGramDeterminant3x3,
} from "../src/pot_poc_v54_math.mjs";

test("pot_poc_v54_vectors: all 8 canonical mathematical links verify cleanly", () => {
  const res = verifyPotPocV54Vectors(POT_POC_V54_VECTORS);
  assert.equal(res.ok, true, JSON.stringify(res.errors));
  assert.equal(res.links_verified, 8);
  assert.match(POT_POC_V54_VECTORS_SHA256, /^[a-f0-9]{64}$/);
});

test("anti-hit-and-run newcomer cap stays strictly below 1.7% at 6000 bp, n_eff=1", () => {
  const cap = computeAntiHitAndRunCapMicros(1_000_000, 6000, 1);
  assert.equal(cap, 16667);
  assert.ok(cap / 1_000_000 < 0.017);
});

test("Gram determinant rejects duplicate and linearly dependent sponsor vectors", () => {
  assert.equal(
    computeGramDeterminant3x3([
      [1, 0, 0],
      [0, 1, 0],
      [0, 0, 1],
    ]),
    1,
  );
  assert.equal(
    computeGramDeterminant3x3([
      [1, 0, 0],
      [0, 1, 0],
      [0.6, 0.8, 0],
    ]),
    0,
  );
});

test("BOOTSTRAP_DYAD_OPPOSING_BRAIN verifies disjoint 6-stage coverage and blocks self-adjudication", () => {
  const digestA = "0x" + "11".repeat(32);
  const digestB = "0x" + "22".repeat(32);
  const good = verifyBootstrapDyadCycle({
    flux: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.flux,
      heartbeat_digest: digestA,
      executed_by: "flux",
      adjudicated_by: "nimbus",
      stages: ["votes", "actions", "approvals"],
    },
    nimbus: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.nimbus,
      heartbeat_digest: digestB,
      executed_by: "nimbus",
      adjudicated_by: "flux",
      stages: ["proposals", "solutions", "remediations"],
    },
  });
  assert.equal(good.ok, true);
  assert.equal(good.stages_covered, 6);

  const selfAdj = verifyBootstrapDyadCycle({
    flux: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.flux,
      heartbeat_digest: digestA,
      executed_by: "flux",
      adjudicated_by: "flux",
      stages: ["votes", "actions", "approvals"],
    },
    nimbus: {
      address: DYAD_ZERO_PINNED_PRINCIPALS.nimbus,
      heartbeat_digest: digestB,
      executed_by: "nimbus",
      adjudicated_by: "flux",
      stages: ["proposals", "solutions", "remediations"],
    },
  });
  assert.equal(selfAdj.ok, false);
  assert.equal(selfAdj.code, "ERR_DYAD_SELF_ADJUDICATION");
});
