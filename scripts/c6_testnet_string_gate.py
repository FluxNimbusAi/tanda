#!/usr/bin/env python3
"""C6 pre-submission gate (WAVE3_LAUNCH_PLAN.md guard C6, owner directive 2026-12-02).

World App Store Review rejects demo/beta builds: ZERO testnet strings may survive the
4801 -> 480 cutover in code, env, and rendered UI sources. Non-zero exit on any hit.

Scope: shipped-surface files only. Historical audit docs (bridge/*.md, proofs/, test
files that must NAME the banned strings to ban them) are allowlisted by path prefix —
the allowlist is printed on success so the exclusion set itself is auditable.
"""
import re, sys, pathlib

BANNED = [
    re.compile(r"rpc\.sepolia\.org"),
    re.compile(r"\bSepolia\b"),
    re.compile(r"World Test"),
    re.compile(r"\bTESTNET\b", re.IGNORECASE),
    re.compile(r"\b4801\b"),
    re.compile(r"0xaa36a7", re.IGNORECASE),
]
ALLOW_PREFIX = ("bridge/", "proofs/", "test/", "scripts/c6_testnet_string_gate.py", "docs/")
SCAN_ROOTS = ["contracts", "src", "app", "services", "agent-bench"]

def main():
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
    hits = []
    scanned = 0
    for base in SCAN_ROOTS:
        d = root / base
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if not p.is_file() or p.suffix not in (".ts", ".tsx", ".js", ".sol", ".py", ".json", ".toml", ".env", ".txt", ""):
                continue
            rel = str(p.relative_to(root)).replace("\\", "/")
            if any(rel.startswith(a) or "/__tests__/" in rel or ".test." in rel or ".t.sol" in rel for a in ALLOW_PREFIX):
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            scanned += 1
            for pat in BANNED:
                for m in pat.finditer(text):
                    line = text[:m.start()].count("\n") + 1
                    hits.append(f"{rel}:{line}: {pat.pattern}")
    if hits:
        print(f"C6 GATE FAIL — {len(hits)} testnet-string hit(s) in shipped surface:")
        for h in hits[:40]:
            print("  ", h)
        return 1
    print(f"C6 GATE PASS — {scanned} shipped-surface files scanned, 0 hits. "
          f"Allowlisted zones: {', '.join(ALLOW_PREFIX)} (test files must name banned strings to ban them).")
    return 0

if __name__ == "__main__":
    sys.exit(main())
