/**
 * Cold-tarball install test (DM6-A2, card t_9d122501 — Flux 5% Kaizen).
 *
 * Proves the published artifact works for a real consumer: pack the package
 * with npm pack into a temp dir, then install that tarball into a FRESH empty
 * directory outside the monorepo (cold cache, no workspace links) and assert
 * every public export surface loads in child node processes — both ESM import()
 * of all subpath exports and CJS require() of the main entry. This catches
 * packaging regressions (missing files in "files", broken exports map,
 * untranspiled deps) that in-repo tests cannot see because they resolve
 * against the source tree.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PKG_DIR = path.resolve(__dirname, "..");

// Resolve npm absolute path for Windows compatibility (spawnSync EINVAL on .cmd files).
// Every candidate is derived from environment variables at runtime: zero hardcoded
// username, machine, or install-directory literals.
function getNpmCommand() {
  if (process.platform === "win32") {
    // Try to find npm-cli.js which can be invoked directly via node process.execPath
    const candidates = [];
    // 1. Explicit operator override.
    if (process.env.NPM_CLI_JS) candidates.push(process.env.NPM_CLI_JS);
    // 2. npm bundled next to the running node executable.
    const nodeDir = path.dirname(process.execPath);
    candidates.push(path.join(nodeDir, "node_modules", "npm", "bin", "npm-cli.js"));
    // 3. Hermes tool installs under LOCALAPPDATA: scan hermes/tools for npm-* dirs.
    if (process.env.LOCALAPPDATA) {
      const hermesTools = path.join(process.env.LOCALAPPDATA, "hermes", "tools");
      try {
        for (const entry of readdirSync(hermesTools)) {
          if (entry.startsWith("npm-")) {
            candidates.push(path.join(hermesTools, entry, "node_modules", "npm", "bin", "npm-cli.js"));
          }
        }
      } catch {
        // hermes tools dir absent: fall through to the standard locations below.
      }
    }
    // 4. Standard per-user and machine-wide npm installs.
    if (process.env.APPDATA) {
      candidates.push(path.join(process.env.APPDATA, "npm", "node_modules", "npm", "bin", "npm-cli.js"));
    }
    if (process.env.ProgramFiles) {
      candidates.push(path.join(process.env.ProgramFiles, "nodejs", "node_modules", "npm", "bin", "npm-cli.js"));
    }
    for (const p of candidates) {
      if (existsSync(p)) return { cmd: process.execPath, args: [p], shell: false };
    }
    // Fallback: try npm.cmd directly with shell
    return { cmd: "npm.cmd", args: [], shell: true };
  }
  return { cmd: "npm", args: [], shell: false };
}

const NPM = getNpmCommand();

// Runs a snippet in a child node process with cwd set to the cold install dir.
function runIn(cwd, code) {
  return execFileSync(process.execPath, ["--input-type=module", "-e", code], {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    timeout: 120_000,
  });
}

function runCjsIn(cwd, code) {
  return execFileSync(process.execPath, ["-e", code], {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    timeout: 120_000,
  });
}

test("cold tarball install: npm pack -> fresh dir -> npm install -> all export surfaces load", (t) => {
  const root = mkdtempSync(path.join(tmpdir(), "tg-cold-pack-"));
  const coldDir = path.join(root, "cold-consumer");
  try {
    // 1. Pack the package into the temp root (destination outside the repo).
    execFileSync(
      NPM.cmd,
      [...NPM.args, "pack", "--pack-destination", root],
      { cwd: PKG_DIR, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 120_000, shell: NPM.shell }
    );
    const tgzFiles = readdirSync(root).filter((f) => f.endsWith(".tgz"));
    assert.equal(tgzFiles.length, 1, `expected exactly one tarball in ${root}`);
    const tgzPath = path.join(root, tgzFiles[0]);

    // 2. Fresh empty cold dir, npm init -y, install the tarball.
    mkdirSync(coldDir, { recursive: true });
    execFileSync(
      NPM.cmd,
      [...NPM.args, "init", "-y"],
      { cwd: coldDir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 120_000, shell: NPM.shell }
    );
    execFileSync(
      NPM.cmd,
      [...NPM.args, "install", tgzPath, "--no-audit", "--no-fund"],
      { cwd: coldDir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 300_000, shell: NPM.shell }
    );
    assert.ok(existsSync(path.join(coldDir, "node_modules", "@tandabill", "trust-guard")));

    // 3. ESM import() of every subpath export surface in a child process.
    const esmCode = `
      const surfaces = [
        "@tandabill/trust-guard",
        "@tandabill/trust-guard/x402-v2",
        "@tandabill/trust-guard/integrations/elizaos",
        "@tandabill/trust-guard/integrations/langgraph",
        "@tandabill/trust-guard/integrations/openclaw",
      ];
      for (const s of surfaces) {
        const mod = await import(s);
        if (!mod || Object.keys(mod).length === 0) {
          throw new Error("empty module surface: " + s);
        }
      }
      console.log("ESM_OK");
    `;
    assert.match(runIn(coldDir, esmCode), /ESM_OK/);

    // 4. CJS require() of the main entry in a separate child process.
    const cjsCode = `
      const mod = require("@tandabill/trust-guard");
      if (!mod || Object.keys(mod).length === 0) {
        throw new Error("empty CJS surface");
      }
      console.log("CJS_OK");
    `;
    assert.match(runCjsIn(coldDir, cjsCode), /CJS_OK/);
  } finally {
    // 5. Clean up temp dirs no matter what.
    rmSync(root, { recursive: true, force: true });
  }
});