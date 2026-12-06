#!/usr/bin/env python3
"""SSOT parity check — single source scripts/ssot.json, fail-closed.
Checks: banned terms (allowlist-aware incl. present-tense fee strings), retired miniapp ids,
user-visible band-cap drift. Scans contracts, services, tools, docs, and active v6 bundle;
pre-lock bridge memos/bundles (except v6_bundle_20261206 and v3_flagship_drop_20261206) are archived."""
import json, os, re, sys, pathlib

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
    if violations:
        print("SSOT PARITY FAIL:")
        [print("  " + v) for v in violations]
        return 1
    print("SSOT parity OK (banned terms allowlist-clean, ids single-valued)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
