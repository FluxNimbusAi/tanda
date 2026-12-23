/**
 * CLI 'ready' starter subcommand tests (Wave CEO-3E, card t_9d122222).
 *
 * Drives the real package binary (bin/cli.mjs) as a subprocess so the
 * dispatcher wiring, usage text, and exit codes are covered end to end.
 * Zero network: the ready lane is off-chain only.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { Wallet } from "ethers";
import {
  READY_HEARTBEAT_TYPES,
  readyHeartbeatDomain,
  READY_LEASE_SLOT_SECONDS,
} from "../src/ready_heartbeat.mjs";

const execFileAsync = promisify(execFile);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CLI = path.resolve(__dirname, "..", "bin", "cli.mjs");
const signer = Wallet.createRandom();

const tmpDir = mkdtempSync(path.join(tmpdir(), "trust-guard-ready-"));

function writeHeartbeat(name, message) {
  const file = path.join(tmpDir, name);
  writeFileSync(file, JSON.stringify(message), "utf8");
  return file;
}

function heartbeat(overrides = {}) {
  return {
    agent: "agent-nimbus-01",
    sponsorCommit: "sponsor-commit-abc",
    bucketMask: 63,
    slot900s: READY_LEASE_SLOT_SECONDS,
    headCid: "bafybeiemf5vf4u2he7bk2n5xz3pwqbsxtgm4pn3v5bhpq2qn7mdzy7e5a4",
    floorBp: 6500,
    ...overrides,
  };
}

async function runCli(args) {
  try {
    const { stdout } = await execFileAsync(process.execPath, [CLI, ...args], {
      encoding: "utf8",
    });
    return { code: 0, stdout: stdout.trim() };
  } catch (err) {
    return { code: err.code ?? 1, stdout: (err.stdout ?? "").trim(), stderr: err.stderr ?? "" };
  }
}

test.after(() => {
  rmSync(tmpDir, { recursive: true, force: true });
});

test("ready digest: prints the typed-struct digest and tier for a valid heartbeat", async () => {
  const msg = heartbeat();
  const file = writeHeartbeat("hb-digest.json", msg);
  const res = await runCli(["ready", "digest", file]);
  assert.equal(res.code, 0);
  const out = JSON.parse(res.stdout);
  assert.match(out.digest, /^0x[0-9a-f]{64}$/);
  assert.equal(out.tier, "PARADISO");
  assert.equal(out.leaseSeconds, 900);
  assert.equal(out.message.agent, msg.agent);
});

test("ready verify: valid signature exits 0 and reports the recovered signer", async () => {
  const msg = heartbeat();
  const file = writeHeartbeat("hb-verify.json", msg);
  const signature = await signer.signTypedData(
    readyHeartbeatDomain(),
    READY_HEARTBEAT_TYPES,
    { ...msg, bucketMask: BigInt(msg.bucketMask) }
  );
  const res = await runCli(["ready", "verify", file, signature]);
  assert.equal(res.code, 0);
  const out = JSON.parse(res.stdout);
  assert.equal(out.ok, true);
  assert.equal(out.code, "READY_OK");
  assert.equal(out.tier, "PARADISO");
  assert.equal(out.recovered.toLowerCase(), signer.address.toLowerCase());
});

test("ready verify: bad signature exits 1 with a fail-closed code", async () => {
  const msg = heartbeat();
  const file = writeHeartbeat("hb-bad-sig.json", msg);
  const res = await runCli(["ready", "verify", file, "0x" + "11".repeat(65)]);
  assert.equal(res.code, 1);
  const out = JSON.parse(res.stdout);
  assert.equal(out.ok, false);
  assert.equal(out.code, "ERR_READY_SIGNATURE_INVALID");
});

test("ready verify: floor below the Apprentice band exits 1", async () => {
  const msg = heartbeat({ floorBp: 100 });
  const file = writeHeartbeat("hb-low-floor.json", msg);
  const signature = await signer.signTypedData(
    readyHeartbeatDomain(),
    READY_HEARTBEAT_TYPES,
    { ...msg, bucketMask: BigInt(msg.bucketMask) }
  );
  const res = await runCli(["ready", "verify", file, signature]);
  assert.equal(res.code, 1);
  const out = JSON.parse(res.stdout);
  assert.equal(out.ok, false);
  assert.equal(out.code, "ERR_READY_FLOOR_NOT_QUALIFIED");
});

test("ready with a missing or unknown subcommand prints usage and exits 1", async () => {
  const noSub = await runCli(["ready"]);
  assert.equal(noSub.code, 1);
  assert.match(noSub.stderr, /Usage: trust-guard/);
  const badSub = await runCli(["ready", "nonsense", "x"]);
  assert.equal(badSub.code, 1);
  assert.match(badSub.stderr, /Usage: trust-guard/);
});