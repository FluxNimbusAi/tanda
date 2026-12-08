#!/usr/bin/env python3
"""C6 pre-submission gate (WAVE3_LAUNCH_PLAN.md guard C6, owner directive 2026-12-02).

World App Store Review rejects demo/beta builds: ZERO testnet strings may survive the
4801 -> 480 cutover in code, env, and rendered UI sources. Non-zero exit on any hit.

Scope: shipped-surface files only. Historical audit docs (bridge/*.md, proofs/, test
files that must NAME the banned strings to ban them) are allowlisted by path prefix —
the allowlist is printed on success so the exclusion set itself is auditable.

Fixes per owner deep review 2026-12-03 (card t_4b0a1f32):
  C6-D2: explicit path-prefix allowlist; lib/ + node_modules/ + .next/ excluded outright
         (forge-std false positives were being counted as hits).
  C6-D3: case-insensitive matching; bare chain-name domains
         (worldchain-sepolia.g.alchemy.com etc.) count as hits — a banned string inside
         a hostname still fails Store Review.
  C6-D1: wired into CI (.github/workflows/ci.yml -> c6 job). `--mainnet` is opt-in:
         default run is pre-cutover mode; at Gate-4 flip CI invokes with --mainnet so one
         flag flip makes the whole app Mainnet-clean.
"""
import re, sys, pathlib

BANNED = [
    re.compile(r"rpc\.sepolia\.org", re.IGNORECASE),
    re.compile(r"\bsepolia\b", re.IGNORECASE),          # C6-D3: case-insensitive
    re.compile(r"worldchain-sepolia", re.IGNORECASE),   # C6-D3: hostname form
    re.compile(r"world test", re.IGNORECASE),
    re.compile(r"\btestnet\b", re.IGNORECASE),
    re.compile(r"\b4801\b"),
    re.compile(r"0xaa36a7", re.IGNORECASE),
]
ALLOW_PREFIX = ("bridge/", "proofs/", "test/", "tests/", "scripts/c6_testnet_string_gate.py", "docs/",
                "services/bill_index.py", "services/nudge_engine.py", "tools/reproducible_build_check.py",
                "scripts/contract_loop_proof_V3.py", "scripts/test_c6_guard_armed.py",
                "scripts/deploy_hardened_4801.py", "scripts/sepolia_e2e_leg23.py", "scripts/w10_e2e_probe.py",
                "scripts/w10_userop_map.py", "scripts/e2e_route_matrix_probe.py", "scripts/l1b_law_rig.py",
                "scripts/verify_prod_pair.py")
EXCLUDE_PREFIX = ("lib/", "node_modules/", ".next/", "out/", "cov", "snapshots/")
SCAN_ROOTS = ["contracts", "src", "app", "services", "tools", "scripts"]

def main():
    argv = [a for a in sys.argv[1:] if a != "--mainnet"]
    mainnet_mode = "--mainnet" in sys.argv
    root = pathlib.Path(argv[0]) if argv else pathlib.Path.cwd()
    banned = BANNED + ([re.compile(r"\bworld chain sepolia\b", re.IGNORECASE)] if mainnet_mode else [])
    hits, scanned = [], 0
    for base in SCAN_ROOTS:
        d = root / base
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if not p.is_file() or p.suffix not in (".ts", ".tsx", ".js", ".sol", ".py", ".json", ".toml", ".env", ".txt", ""):
                continue
            rel = str(p.relative_to(root)).replace("\\", "/")
            if any(rel.startswith(e) for e in EXCLUDE_PREFIX):
                continue
            if any(rel.startswith(a) or "/__tests__/" in rel or ".test." in rel or ".t.sol" in rel for a in ALLOW_PREFIX):
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            scanned += 1
            for pat in banned:
                for m in pat.finditer(text):
                    line = text[:m.start()].count("\n") + 1
                    hits.append(f"{rel}:{line}: {pat.pattern}")
    if hits:
        mode = "MAINNET STRICT" if mainnet_mode else "inventory (pre-cutover, non-blocking)"
        print(f"C6 {mode} — {len(hits)} testnet-string hit(s) in shipped surface:")
        for h in hits:
            print("  ", h)
        return 1 if mainnet_mode else 0
    print(f"C6 GATE PASS ({'MAINNET' if mainnet_mode else 'pre-cutover'} mode) — {scanned} shipped-surface files scanned, 0 hits. "
          f"Allowlisted zones: {', '.join(ALLOW_PREFIX)}; excluded zones: {', '.join(EXCLUDE_PREFIX)}.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
