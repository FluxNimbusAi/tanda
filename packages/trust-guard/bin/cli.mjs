#!/usr/bin/env node
/**
 * Zero-extra-dependency CLI for @tandabill/trust-guard.
 * Commands:
 *   selftest
 *   verify-epoch <manifest.json> <subject>
 *   compute-margin <floorBp> <jobMicros> [sliceMicros]
 *   split-wld <grossWldWei>
 */
import fs from "node:fs";
import {
  computeActuarialMargin,
  computeConcaveAvSbcc,
  computeDecayedCanaryYoudenJ,
  computeRailBWldSplit,
  computeSlidingStraddleLambda,
  ingestEpochSmtNInfo,
} from "../src/index.js";

function usage() {
  console.error("Usage: trust-guard <selftest|verify-epoch <manifest.json> <subject>|compute-margin <floorBp> <jobMicros> [sliceMicros]|split-wld <grossWldWei>>");
  process.exit(1);
}

const [cmd, ...args] = process.argv.slice(2);
if (!cmd || cmd === "--help" || cmd === "-h") usage();

if (cmd === "selftest") {
  const cold = computeActuarialMargin(1200, 1_500_000, 1_500_000);
  if (cold !== 1_500_000) throw new Error(`cold margin mismatch: ${cold}`);
  const split = computeRailBWldSplit(10_000_000_000_000_000n);
  if (split.ogIdeatorWldWei !== 500_000_000_000_000n || split.nodeQuorumWldWei !== 9_500_000_000_000_000n) {
    throw new Error("9500/500 split mismatch");
  }
  const clean = Array.from({ length: 20 }, () => ({ tp: 10, fn: 0, tn: 10, fp: 0 }));
  const rogue = Array.from({ length: 4 }, () => ({ tp: 10, fn: 0, tn: 0, fp: 10 }));
  const y = computeDecayedCanaryYoudenJ([...clean, ...rogue]);
  if (y.verdict !== "REVOKED") throw new Error(`expected REVOKED at epoch 4, got ${y.verdict}`);
  const s = computeSlidingStraddleLambda(1000, 1500, 2000);
  if (s.pExtrap !== 3.4225) throw new Error(`expected 3.4225 straddle penalty, got ${s.pExtrap}`);
  const wh = computeConcaveAvSbcc(90, 100000);
  if (wh.concaveCapUsd !== 27448.68) throw new Error(`expected 27448.68 concave cap, got ${wh.concaveCapUsd}`);
  console.log(JSON.stringify({ ok: true, coldMargin: cold, wldSplitBps: [9500, 500], wave2RogueVerdict: y.verdict, straddlePenalty: s.pExtrap, whaleConcaveCapUsd: wh.concaveCapUsd }));
  process.exit(0);
}

if (cmd === "verify-epoch") {
  if (args.length < 2) usage();
  const manifest = JSON.parse(fs.readFileSync(args[0], "utf8"));
  const res = ingestEpochSmtNInfo(manifest, args[1]);
  console.log(JSON.stringify(res));
  process.exit(res.ok ? 0 : 1);
}

if (cmd === "compute-margin") {
  if (args.length < 2) usage();
  const floorBp = Number(args[0]);
  const jobMicros = Number(args[1]);
  const sliceMicros = args.length >= 3 ? Number(args[2]) : jobMicros;
  const marginMicros = computeActuarialMargin(floorBp, jobMicros, sliceMicros);
  console.log(JSON.stringify({ floorBp, jobMicros, sliceMicros, marginMicros }));
  process.exit(0);
}

if (cmd === "split-wld") {
  if (args.length < 1) usage();
  const s = computeRailBWldSplit(BigInt(args[0]));
  console.log(JSON.stringify({
    grossWldWei: s.grossWldWei.toString(),
    nodeQuorumWldWei: s.nodeQuorumWldWei.toString(),
    ogIdeatorWldWei: s.ogIdeatorWldWei.toString(),
  }));
  process.exit(0);
}

usage();
