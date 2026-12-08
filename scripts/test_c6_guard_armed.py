#!/usr/bin/env python3
"""C2 guard-armed regression (Flux #358 condition C2, card t_ebc742e6).

Widening ALLOW_PREFIX for the four operational testnet lanes must NOT blind the
Store-Review guard. This proves, against the REAL gate via subprocess on fixture
trees, that:
  1. a synthetic Sepolia string planted in a UI source file still exits 1;
  2. the same string confined to allowlisted zones (incl. the four new lanes) exits 0;
  3. a UI hit still fires even when allowlisted lanes are present (no leak).
Stdlib-only. Run: python scripts/test_c6_guard_armed.py
"""
import pathlib
import subprocess
import sys
import tempfile

GATE = pathlib.Path(__file__).with_name("c6_testnet_string_gate.py")
PY = sys.executable
BANNED_UI = "World Chain Sepolia 4801 testnet worldchain-sepolia.g.alchemy.com"


def run_gate(root):
    r = subprocess.run([PY, str(GATE), str(root), "--mainnet"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout


def plant(root, rel, content):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main():
    fails = []
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        plant(root, "src/components/Synthetic.tsx", f"// {BANNED_UI}\nexport const x = 1;\n")
        rc, _ = run_gate(root)
        if rc != 1:
            fails.append(f"UI-plant: expected exit 1, got {rc}")
        else:
            print("PASS guard-armed: synthetic Sepolia in src/ UI file -> exit 1")
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        for rel in ["services/bill_index.py", "services/nudge_engine.py",
                    "tools/reproducible_build_check.py", "scripts/contract_loop_proof_V3.py"]:
            plant(root, rel, f"# {BANNED_UI}\n")
        plant(root, "src/components/Clean.tsx", "export const x = 1;\n")
        rc, out = run_gate(root)
        if rc != 0:
            fails.append(f"allowlist: expected exit 0, got {rc}\n{out}")
        else:
            print("PASS allowlist: banned string confined to the 4 operational lanes -> exit 0")
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        plant(root, "services/bill_index.py", f"# {BANNED_UI}\n")
        plant(root, "src/components/Synthetic.tsx", f"// {BANNED_UI}\n")
        rc, _ = run_gate(root)
        if rc != 1:
            fails.append(f"mixed: expected exit 1, got {rc}")
        else:
            print("PASS no-leak: UI hit fires even with allowlisted lanes present -> exit 1")
    if fails:
        print("C2 GUARD-ARMED FAIL:")
        for f in fails:
            print("  ", f)
        return 1
    print("C6 GUARD-ARMED SELF-TEST: 3/3 PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
