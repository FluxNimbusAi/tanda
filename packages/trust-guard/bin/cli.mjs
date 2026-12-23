#!/usr/bin/env node
/**
 * Zero-extra-dependency CLI for @tandabill/trust-guard.
 * Commands:
 *   selftest
 *   verify-epoch <manifest.json> <subject>
 *   ready digest <heartbeat.json>
 *   ready verify <heartbeat.json> <signature>
 *   compute-margin <floorBp> <jobMicros> [sliceMicros]
 *   split-wld <grossWldWei>
 */
import fs from "node:fs";
import { runLiveCheck, DEFAULT_MCP_URL, DEMO_WALLET, isWalletLike } from "../src/live_check.mjs";
import {
  buildReadyHeartbeat,
  verifyReadyHeartbeat,
} from "../src/ready_heartbeat.mjs";
import {
  computeActuarialMargin,
  computeConcaveAvSbcc,
  computeDecayedCanaryYoudenJ,
  computeRailBWldSplit,
  computeSlidingStraddleLambda,
  ingestEpochSmtNInfo,
} from "../src/index.js";

function usage() {
  console.error("Usage: trust-guard <selftest|verify-epoch <manifest.json> <subject>|ready digest <heartbeat.json>|ready verify <heartbeat.json> <signature>|compute-margin <floorBp> <jobMicros> [sliceMicros]|split-wld <grossWldWei>|check <0xWallet> [--mcp <url>] [--json]|demo>");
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

if (cmd === "ready") {
  const [sub, ...rest] = args;
  if (sub === "digest") {
    if (rest.length < 1) usage();
    const heartbeat = JSON.parse(fs.readFileSync(rest[0], "utf8"));
    const built = buildReadyHeartbeat(heartbeat);
    console.log(JSON.stringify({ digest: built.digest, tier: built.tier, leaseSeconds: built.leaseSeconds, message: built.message }));
    process.exit(0);
  }
  if (sub === "verify") {
    if (rest.length < 2) usage();
    const heartbeat = JSON.parse(fs.readFileSync(rest[0], "utf8"));
    const res = verifyReadyHeartbeat(heartbeat, rest[1]);
    console.log(JSON.stringify(res));
    process.exit(res.ok ? 0 : 1);
  }
  usage();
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

if (cmd === "check" || cmd === "demo") {
  const isDemo = cmd === "demo";
  let wallet = isDemo ? DEMO_WALLET : null;
  let mcpUrl = DEFAULT_MCP_URL;
  let asJson = false;
  const rest = isDemo ? args.slice() : args.slice(1);
  if (!isDemo && args.length === 0) usage();
  for (let i = 0; i < rest.length; i++) {
    const tok = rest[i];
    if (tok === "--mcp") {
      mcpUrl = rest[++i] || "";
    } else if (tok === "--json") {
      asJson = true;
    } else if (!isDemo && wallet === null) {
      wallet = tok;
    }
  }
  if (!isDemo && (!wallet || !isWalletLike(wallet))) usage();
  runLiveCheck({ wallet, mcpUrl, fetchImpl: globalThis.fetch })
    .then((res) => {
      if (asJson) {
        console.log(JSON.stringify(res, null, 2));
      } else {
        console.log(`TandaHBS live check for ${res.wallet} via ${res.mcp_url}`);
        console.log(`Standing band:          ${res.standing_band ?? "unknown"}`);
        console.log(`leaseSliceUsdcMicros:   ${res.lease_slice_usdc_micros ?? "not present in envelope"}`);
        console.log(`Actuarial margin bound: ${res.actuarial_margin_micros !== null ? res.actuarial_margin_micros + " micros" : "not derivable from envelope"}`);
        console.log(`policyHash:             ${res.policy_hash ?? "not present in envelope"}`);
        const sigState = res.envelope.signature_present
          ? `present, verified=${res.envelope.signature_verified}`
          : "absent";
        console.log(`Envelope: ${res.envelope.envelope_type} shape_ok=${res.envelope.shape_ok} signature=${sigState}`);
        console.log(`Verification ms:        ${res.verification_ms}`);
        if (res.envelope.notes.length) console.log(`Notes: ${res.envelope.notes.join("; ")}`);
      }
      process.exit(res.envelope.shape_ok ? 0 : 2);
    })
    .catch((e) => {
      console.error(`trust-guard ${cmd}: ${e.message}`);
      process.exit(1);
    });
}

const HANDLED = new Set(["selftest", "verify-epoch", "ready", "compute-margin", "split-wld", "check", "demo"]);
if (!HANDLED.has(cmd)) usage();
