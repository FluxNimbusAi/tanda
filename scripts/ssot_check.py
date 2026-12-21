#!/usr/bin/env python3
"""SSOT parity check: single source scripts/ssot.json, fail-closed.
Checks: banned terms (allowlist-aware incl. present-tense fee strings), retired miniapp ids,
user-visible band-cap drift, and v3.3 GTM Law S0 zero-leak NFKC denylist."""
import json, os, re, sys, pathlib, unicodedata

ROOT = pathlib.Path(os.environ.get("SSOT_ROOT") or pathlib.Path(__file__).resolve().parent.parent)
SSOT = json.loads((ROOT / "scripts" / "ssot.json").read_text(encoding="utf-8"))
TEXT_GLOBS = (".html", ".js", ".ts", ".tsx", ".json", ".md", ".yml")
SKIP_DIRS = {".git", "node_modules", ".next", "build", "scripts", "lib", "proofs", "audits", "test", "tests"}


def is_allowed(text: str, pos: int, end: int, sents: list[re.Pattern]) -> bool:
    for lo in range(max(0, pos - 160), pos):
        if text[lo] in '.!?"<>':
            start = lo
            break
    else:
        start = max(0, pos - 160)
    window = text[start:min(len(text), end + 160)].lower()
    return any(p.search(window) for p in sents)


def match_term(text: str, term: str):
    ascii_fold = text.lower()
    t = term.lower()
    start = 0
    while True:
        i = ascii_fold.find(t, start)
        if i < 0:
            return
        yield i
        start = i + 1


def is_archive(rel: str) -> bool:
    if rel in set(SSOT.get("archive_exempt_files", [])):
        return True
    if rel.startswith("bridge/") and not rel.startswith("bridge/v6_bundle_20261206/") and not rel.startswith("bridge/v3_flagship_drop_20261206/"):
        return True
    return any(rel.startswith(p) for p in SSOT.get("archive_exempt_prefixes", []))


def _scan_json_strings(obj, rx: re.Pattern, skip_keys: set[str]):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip_keys:
                continue
            hit = _scan_json_strings(v, rx, skip_keys)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for item in obj:
            hit = _scan_json_strings(item, rx, skip_keys)
            if hit is not None:
                return hit
    elif isinstance(obj, str):
        m = rx.search(obj)
        if m:
            return m.group(0)
    return None


def main() -> int:
    banned = SSOT["banned_terms"]
    sents = [re.compile(p, re.I) for p in SSOT["allowlist_patterns"]]
    retired = SSOT.get("retired_miniapp_ids", [])
    live_id = SSOT["miniapp_id"]
    violations = []
    for f in ROOT.rglob("*"):
        if not f.is_file() or f.suffix not in TEXT_GLOBS:
            continue
        rel = f.relative_to(ROOT).as_posix()
        if any(d in f.parts for d in SKIP_DIRS):
            continue
        if is_archive(rel):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for term in banned:
            for i in match_term(text, term):
                if not is_allowed(text, i, i + len(term), sents):
                    violations.append(f"{rel}: banned '{term}' @ {i}")
        for rid in retired:
            idx = text.find(rid)
            if idx >= 0:
                ctx = text[max(0, idx - 300):idx + len(rid) + 120].lower()
                if not any(w in ctx for w in ("retired", "quarantined", "voided", "rotation", "superseded", "self_correction", "fusion")):
                    violations.append(f"{rel}: retired miniapp id {rid[:12]}.. without 'retired' context")
        for wrong in ("25/100/500/1000/3000", "25, 100, 500, 1000, 3000"):
            if wrong in text and "wrong" not in text[max(0, text.find(wrong)-300):text.find(wrong)+len(wrong)+100].lower():
                violations.append(f"{rel}: WRONG BiStander cap sequence '{wrong}' (canonical 25/100/300/500/500)")
        if live_id in text:
            ids = set(re.findall(r"app_[a-f0-9]{32}", text))
            bad_ids = ids - {live_id} - set(retired)
            for b in sorted(bad_ids):
                violations.append(f"{rel}: unknown miniapp id {b[:12]}.. (SSOT single-value law)")

    # Fail-closed Law S0 & zero-leak NFKC denylist (WP2027 v3.3 GTM gate)
    zero_leak_targets = [
        "docs/TANDA_WHITEPAPER_2027_GOLDEN.md",
        "docs/ORIGIN_IDEATOR_WLD_COVENANT_SPEC.md",
        "docs/KTP_POST_V33_EXECUTION_PLAN.md",
        "artifacts/wp_golden_vectors.json",
        ".well-known/kaizen-challenges.json",
        "llms-full.txt",
        "scripts/verify_whitepaper_theorems.py",
        "scripts/og_wld_covenant_model.py",
        "tests/test_og_wld_covenant.py",
        "packages/trust-guard/src/index.js",
        "packages/trust-guard/src/mpot_triad.mjs",
        "packages/trust-guard/test/index.test.js",
    ]
    denylist_patterns = [
        ("unicode_dash", re.compile(r"[\u2013\u2014]")),
        ("bot_handle", re.compile(r"@\w*Bot\b", re.I)),
        ("personal_or_internal_handle", re.compile(r"(?:(?:@|\b)d3b0m3n|\b0m3n|\bAeye|\bQwen4Max|\bTufai|\bHarley|\bIHITL|\bValorCorp)\b")),
        ("internal_infra_token", re.compile(r"(?:45u5AI|(?<!\w):8096\b|\bt_9d12[0-9a-f]*\b|\bDOC_RELAY_EXCEPTION\b|\bagent_armor_release\b|\bvpg_web3\b|\bVPG_Web3\b|\bcso_security\b|\bVPG_Visual_Design\b|\bVPG_Users\b)", re.I)),
        ("internal_drive_path", re.compile(r"(?:My\s+Drive|\b0[123]_(?:Ledger|Ethos|Comms)\b|MAILBOX\.md)", re.I)),
        ("retired_term", re.compile(r"(?:\bbistander\b|\bQuantile_0\.20\b|\bwld_x402_multiplier\b|\bPoH-unlocked\b|\bunlock(?:ed|s|ing)?\b|\bseamless(?:ly)?\b|\bdollar-WLD\b)", re.I)),
        ("part1_private_noun", re.compile(r"\b(?:enclave|enclaves|spline|splines|knot|knots)\b", re.I)),
    ]
    prose_spaced_hyphen = re.compile(r" - ")
    double_comma_rx = re.compile(r"(?:,,|,\s*;)")
    for rel in zero_leak_targets:
        tf = ROOT / rel
        if not tf.is_file():
            continue
        raw_t = tf.read_text(encoding="utf-8", errors="ignore")
        if rel == "scripts/verify_whitepaper_theorems.py":
            if "\u2013" in raw_t or "\u2014" in raw_t:
                violations.append(f"{rel}: Law S0 unicode_dash")
            scrubbed = re.sub(r"# ssot-exempt-begin.*?# ssot-exempt-end", "", raw_t, flags=re.S)
            norm_check = unicodedata.normalize("NFKC", scrubbed)
            for label, rx in denylist_patterns[1:]:
                m = rx.search(norm_check)
                if m:
                    violations.append(f"{rel}: zero-leak {label} '{m.group(0)}'")
            continue
        norm_t = unicodedata.normalize("NFKC", raw_t)
        for label, rx in denylist_patterns:
            m = rx.search(norm_t)
            if m:
                violations.append(f"{rel}: zero-leak {label} '{m.group(0)}'")
        if rel.endswith(".json"):
            try:
                parsed = json.loads(norm_t)
                hit = _scan_json_strings(parsed, double_comma_rx, {"base_js_body", "style_css"})
                if hit is not None:
                    violations.append(f"{rel}: JSON prose punctuation artifact '{hit}'")
            except json.JSONDecodeError as exc:
                violations.append(f"{rel}: invalid JSON ({exc})")
        elif rel.endswith((".md", ".txt")):
            if prose_spaced_hyphen.search(norm_t):
                violations.append(f"{rel}: Law S0 prose spaced hyphen ' - '")
            if double_comma_rx.search(norm_t):
                violations.append(f"{rel}: punctuation artifact (,, or , ;)")
    if violations:
        print("SSOT PARITY FAIL:")
        [print("  " + v) for v in violations]
        return 1
    print("SSOT parity OK (banned terms allowlist-clean, ids single-valued, zero-leak v3.3 denylist OK)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
