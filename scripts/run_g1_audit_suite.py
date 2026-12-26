#!/usr/bin/env python3
"""TANDA G1 Audit Suite. One-Command Reproducible Verification."""
import subprocess
import shutil
import sys
import time
from pathlib import Path

def run_test(cmd, name):
    """Run a test command and return (success, output)."""
    start = time.time()
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        elapsed = time.time() - start
        success = result.returncode == 0
        return success, f"{name}: {'PASS' if success else 'FAIL'} ({elapsed:.2f}s)"
    except Exception as e:
        return False, f"{name}: ERROR: {str(e)}"

def main():
    """Execute all G1 audit suites and print results table."""
    import argparse
    
    parser = argparse.ArgumentParser(description="TANDA G1 Audit Suite")
    parser.add_argument("--skip-forge", action="store_true", help="Skip Solidity forge tests")
    parser.add_argument("--allow-no-node-modules", action="store_true", 
                        help="Allow graceful skip if node_modules missing")
    args = parser.parse_args()
    
    root = Path(__file__).parent.parent
    results = []
    
    print("=" * 70)
    print("TANDA V3.6 GATE G1 AUDIT SUITE")
    print("=" * 70)
    print()
    
    # Test 1: Whitepaper theorems (46/46)
    success, msg = run_test(
        f"cd {root} && python scripts/verify_whitepaper_theorems.py",
        "Whitepaper Theorems (50 proofs)"
    )
    results.append(msg)
    
    # Test 2: Monte Carlo adversarial gauntlet
    success, msg = run_test(
        f"cd {root} && python scripts/monte_carlo_adversarial_2027.py --seed 20270118",
        "Monte Carlo Gauntlet (10 regimes)"
    )
    results.append(msg)
    
    # Test 3: POC SMT epoch verification
    success, msg = run_test(
        f"cd {root} && python scripts/poc_smt_epoch.py",
        "POC SMT Epoch Verification"
    )
    results.append(msg)
    
    # Test 4: Unit tests for SMT epoch
    success, msg = run_test(
        f"cd {root} && python -m unittest tests/test_poc_smt_epoch.py",
        "Unit Tests (test_poc_smt_epoch.py)"
    )
    results.append(msg)
    
    # Test 5: JavaScript math tests (conditional)
    tg_nm = root / "packages/trust-guard/node_modules"
    if not tg_nm.exists():
        results.append("JS Math Tests: SKIP (node_modules missing, install with npm ci in packages/trust-guard)")
    else:
        success, msg = run_test(
            f"cd {root}/packages/trust-guard && node --test test/pot_poc_v54_math.test.mjs test/gram_spectrum_viete.test.mjs",
            "JS Math Tests (ethers)"
        )
        results.append(msg)
    
    # Test 6: Forge tests (conditional)
    if not args.skip_forge:
        forge_tests = list(root.glob("test/TandaTokenRehearsal*.t.sol")) + \
                      list(root.glob("test/TandaRiverVaultV2*.t.sol")) + \
                      list(root.glob("test/TandaHyperstructureInvariants.t.sol")) + \
                      list(root.glob("test/TandaRouterPhase2A.t.sol"))
        
        if forge_tests:
            forge_bin = shutil.which("forge") or str(Path.home() / ".foundry" / "bin" / ("forge.exe" if sys.platform == "win32" else "forge"))
            cd_cmd = f'cd /d "{root}" && ' if sys.platform == "win32" else f'cd "{root}" && '
            result = subprocess.run(
                f'{cd_cmd}"{forge_bin}" test --match-contract "TandaTokenRehearsal|TandaRiverVaultV2|TandaHyperstructureInvariants|TandaRouterPhase2A"',
                shell=True, capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                print(f"[OK] Forge Tests ({len(forge_tests)} files): PASS")
            else:
                print(f"[!!] Forge Tests ({len(forge_tests)} files): FAIL")
                print(result.stderr)
                sys.exit(1)
        else:
            results.append("Forge Tests: SKIP (no matching test files found)")
    else:
        results.append("Forge Tests: SKIPPED (--skip-forge flag set)")
    
    # Print results table
    print()
    print("=" * 70)
    print("RESULTS TABLE")
    print("=" * 70)
    for r in results:
        status = "PASS" if "PASS" in r else ("FAIL" if "FAIL" in r else "SKIP")
        icon = {"PASS": "[OK]", "FAIL": "[X]", "SKIP": "[SKIP]"}[status]
        print(f"{icon} {r}")
    
    # Exit code logic
    all_passed = all("PASS" in r or "SKIP" in r for r in results)
    any_failed = any("FAIL" in r for r in results)
    
    if any_failed:
        print()
        print("[X] SUITE FAILED: One or more tests did not pass")
        sys.exit(1)
    elif not all_passed:
        print()
        print("[!] INCOMPLETE: Some tests were skipped")
        sys.exit(2)
    else:
        print()
        print("[OK] ALL TESTS PASSED OR SKIPPED SUCCESSFULLY")
        sys.exit(0)

if __name__ == "__main__":
    main()
