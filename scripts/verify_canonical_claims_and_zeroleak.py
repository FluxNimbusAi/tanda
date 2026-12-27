#!/usr/bin/env python3
"""Canonical claims and zero-leak gate (DML8-TANDA-ZEROLEAK).

Fail-closed stdlib-only gate. Checks:
  (a) every .sol cited in docs/AUDIT_DOSSIER_V36.md exists under contracts/
  (b) every 0x40-hex address in the dossier and submission_kit/ is in the
      ratified allowlist derived from the canonical addresses in those files
  (c) zero dbvis / 45u5ai leaks in tracked public files (excluding
      scripts/ssot_check.py and this script itself)
  (d) zero retired TandaRailBUsdcZapRouter / 175 bps / 365d Jubilee /
      active 3.6.0.tgz strings in active flagship docs (historical files and
      the AUDIT_DOSSIER_V36.md immutability note on 3.6.0.tgz allowlisted)
  (e) SHA-256 + byte pins on the golden whitepaper, both PoP vector files,
      and the kaizen challenges registry (17 + 5 = 22 challenges)

Exit codes: 0 clean, 1 violations found.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

DOSSIER = "docs/AUDIT_DOSSIER_V36.md"

# (b) Ratified allowlist: canonical addresses ratified across the dossier and
# submission kit ( burn address, Base USDC, and the ratified chain contracts ).
RATIFIED_ADDRS = {
    "0x000000000000000000000000000000000000dead",
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",
    "0x2266bdf959eb7f48726d62b1a788262d7305ec98",
    "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3",
    "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1",
    "0x881d8ef5174cc57393120a9b798462f96d107975",
    "0x8a704a541f8976e2cc75c7d34342115ab546501b",
    "0x9a59fd7274084429fa11ea5575c509a7682062b3",
    "0xaecd54ff1f92bca82f00e359fca1dda614a20bff",
    "0xb3d6c7745d84bcd845dbbc996994fe698dd171f8",
    "0xca35b60c4cbb11bc17b902989f14c51d764dfb86",
    "0xfbf30eb4998048d17321fb916366469bc6308acc",
}

# (c) Leak scan exclusions (this script carries the denylist literals by design).
LEAK_SCAN_EXCLUDE = {"scripts/ssot_check.py", "scripts/verify_canonical_claims_and_zeroleak.py"}
LEAK_PATTERNS = ("dbvis", "45u5ai")

# (d) Retired-economy strings and the scanned flagship doc set.
RETIRED_PATTERNS = (
    ("TandaRailBUsdcZapRouter", re.compile(r"TandaRailBUsdcZapRouter")),
    ("175 bps", re.compile(r"175\s*bps")),
    ("365d Jubilee", re.compile(r"365[\s-]?(?:d|day)[\s-]*Jubilee|Jubilee[\s-]*365")),
    ("3.6.0.tgz", re.compile(r"3\.6\.0\.tgz")),
)
FLAGSHIP_DOCS = (
    "README.md",
    "CHANGELOG.md",
    "docs/AUDIT_DOSSIER_V36.md",
    "docs/TANDA_WHITEPAPER_2027_GOLDEN.md",
    "packages/trust-guard/README.md",
    "packages/trust-guard/SKILL.md",
    "submission_kit/PR_BODIES_AND_PAYLOADS.md",
    "submission_kit/submit_external_traction.py",
    "marketing/directory_submissions/DIRECTORY_SUBMISSION_PACK.json",
    ".well-known/kaizen-challenges.json",
)
HISTORICAL_ALLOWLIST = {
    # Historical reconciliation and superseded lineage docs may describe the
    # retired 175 bps taper and legacy Jubilee naming for the record.
    "docs/TANDANOMICS_V3_RECONCILIATION.md",
    "docs/TANDA_RIVER_ULTIMATE_SPEC_V2.md",
    "docs/COMMUNITY_CONTRIBUTION_AND_CUSTODY_CHARTER.md",
    "docs/SUPERSEDED_LINEAGE_README.md",
    "docs/AUDIT_DOSSIER_V34.md",
}

# (e) Byte + SHA-256 pins.
PINS = {
    "docs/TANDA_WHITEPAPER_2027_GOLDEN.md": (
        71403,
        "b4001e8d8767ead76b44bbf7e97ab7bbfcc422982ae7a3d1e5fdc49e93d8c660",
    ),
    "scripts/pot_poc_v54_vectors.json": (
        17630,
        "ba04717756a1de7030d2a5cdc9a5c6bfb776e37d37cd8fd9252d048bd61dbc37",
    ),
    "packages/trust-guard/src/pot_poc_v54_vectors.json": (
        17630,
        "ba04717756a1de7030d2a5cdc9a5c6bfb776e37d37cd8fd9252d048bd61dbc37",
    ),
    ".well-known/kaizen-challenges.json": (
        17888,
        "a4f68f7b1a4c2dff1b5deb9b4f76dea28d7ee7da2356487cbcbf74d5166d4dfa",
    ),
}

SOL_RE = re.compile(r"[A-Za-z0-9_./]+\.sol")
ADDR_RE = re.compile(r"0x[0-9a-fA-F]{40}")


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    sys.exit(1)


def check_sol_citations() -> int:
    text = (ROOT / DOSSIER).read_text(encoding="utf-8")
    cited = set(SOL_RE.findall(text))
    for token in sorted(cited):
        name = token.rsplit("/", 1)[-1]
        path = ROOT / "contracts" / name
        if not path.is_file():
            fail(f"{DOSSIER} cites {token} but contracts/{name} does not exist")
    return len(cited)


def check_addresses() -> int:
    targets = [ROOT / DOSSIER]
    sk = ROOT / "submission_kit"
    targets += sorted(p for p in sk.iterdir() if p.is_file())
    found = set()
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for addr in ADDR_RE.findall(text):
            found.add(addr.lower())
    unratified = sorted(a for a in found if a not in RATIFIED_ADDRS)
    if unratified:
        fail(f"unratified 0x addresses in dossier/submission_kit: {', '.join(unratified)}")
    return len(found)


def tracked_files():
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"],
        capture_output=True, check=True,
    ).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p]


def check_leaks() -> int:
    scanned = 0
    for rel in tracked_files():
        if rel in LEAK_SCAN_EXCLUDE:
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue  # binary
        low = data.decode("utf-8", errors="replace").lower()
        for pat in LEAK_PATTERNS:
            if pat in low:
                fail(f"leak '{pat}' in tracked public file {rel}")
        scanned += 1
    return scanned


def check_retired() -> int:
    scanned = 0
    for rel in sorted(set(FLAGSHIP_DOCS) | HISTORICAL_ALLOWLIST):
        path = ROOT / rel
        if not path.is_file():
            continue
        historical = rel in HISTORICAL_ALLOWLIST
        for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for label, rx in RETIRED_PATTERNS:
                if not rx.search(line):
                    continue
                if historical:
                    continue
                if rel == DOSSIER and label == "3.6.0.tgz" and "immutable" in line.lower():
                    continue  # immutability preservation note, allowlisted
                fail(f"retired string '{label}' at {rel}:{ln}: {line.strip()[:120]}")
        scanned += 1
    return scanned


def check_pins() -> None:
    for rel, (size, sha) in PINS.items():
        path = ROOT / rel
        if not path.is_file():
            fail(f"pinned file missing: {rel}")
        data = path.read_bytes()
        if len(data) != size:
            fail(f"{rel} size {len(data)} != pinned {size}")
        digest = hashlib.sha256(data).hexdigest()
        if digest != sha:
            fail(f"{rel} sha256 {digest} != pinned {sha}")
    kaizen = json.loads((ROOT / ".well-known" / "kaizen-challenges.json").read_text(encoding="utf-8"))
    refutation = len(kaizen["challenges"])
    constructive = len(kaizen["constructive_starter_challenges"])
    if (refutation, constructive) != (17, 5):
        fail(f"kaizen registry challenge counts {refutation}+{constructive} != 17+5")


def main() -> int:
    n_sol = check_sol_citations()
    n_addr = check_addresses()
    n_files = check_leaks()
    n_docs = check_retired()
    check_pins()
    print(
        f"PASS: verify_canonical_claims_and_zeroleak "
        f"(sol_citations={n_sol}, ratified_addrs={n_addr}, "
        f"leak_scanned={n_files}, retired_scanned={n_docs}, pins=4+17+5)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
