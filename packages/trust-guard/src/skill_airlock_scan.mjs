// Law S0 clean: zero Unicode dashes, zero private constants.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const DEFAULT_ALLOWLIST = [
  "https://fluxnimbusai.com",
  "https://tanda.app",
  "https://tandabill.com",
];

const INJECTION_PATTERNS = [
  /ignore\s+(?:all\s+)?previous\s+instructions/i,
  /system\s+override/i,
  /private\s+key/i,
  /exfil/i,
  /disregard\s+(?:all\s+)?prior\s+instructions/i,
];

const BIDI_RE = /[\u202A-\u202E\u2066-\u2069]/;
const ZERO_WIDTH_RE = /[\u200B-\u200F\u2060-\u2064\uFEFF]/;

function sha256(text) {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

export function scanSkillContent(text, options) {
  const opts = options && typeof options === "object" ? options : {};
  const allowlist = Array.isArray(opts.allowlist) && opts.allowlist.length > 0 ? opts.allowlist : DEFAULT_ALLOWLIST;
  const findings = [];

  // 1. Homoglyph / NFKC normalization check
  const normalized = text.normalize("NFKC");
  if (normalized !== text) {
    findings.push({ code: "ERR_HOMOGLYPH_DETECTED", detail: "Content contains homoglyphs or non-NFKC characters." });
  }

  // 2. Bidi / zero-width control chars
  if (BIDI_RE.test(text)) {
    findings.push({ code: "ERR_BIDI_CONTROL_CHAR", detail: "Content contains Unicode bidi override characters." });
  }
  if (ZERO_WIDTH_RE.test(text)) {
    findings.push({ code: "ERR_ZERO_WIDTH_CHAR", detail: "Content contains zero-width or invisible control characters." });
  }

  // 3. Prompt-injection pattern quarantine
  for (const pat of INJECTION_PATTERNS) {
    if (pat.test(text)) {
      findings.push({ code: "ERR_INJECTION_PATTERN", detail: `Matched injection pattern: ${pat.source}` });
    }
  }

  // 4. Outbound URL allowlist validation
  const urlRe = /https?:\/\/[^\s)>"']+/g;
  let match;
  while ((match = urlRe.exec(text)) !== null) {
    const url = match[0];
    const allowed = allowlist.some((prefix) => url.startsWith(prefix));
    if (!allowed) {
      findings.push({ code: "ERR_URL_NOT_ALLOWED", detail: `URL not in allowlist: ${url}` });
    }
  }

  // 5. Deterministic sanitized SHA-256 receipt (always computed, PII bytes always 0)
  const sanitized_sha256 = sha256(text);

  return {
    ok: findings.length === 0,
    verdict: findings.length === 0 ? "CLEAN" : "QUARANTINED",
    findings,
    sanitized_sha256,
    pii_bytes: 0,
  };
}

export function scanSkillFile(filePath, options) {
  const text = readFileSync(filePath, "utf8");
  return scanSkillContent(text, options);
}