#!/usr/bin/env python3
"""$0 GPO Pillar Preflight Watchdog for $TANDA & TandaHBS Rewards.

Checks deterministically across tanda and (when present under --workspace-root)
sibling FluxNimbusAi repositories:
  1. TandaToken.sol <-> TOKEN_BUILD_RECEIPT.txt source SHA-256 & 98/2 invariants.
  2. Legacy Wave-3 TandaRewards quarantine (zero active deploy references).
  3. Phase-1 Shadow Epoch reference parity + EVM keccak256 inclusion proofs.
  4. SSOT parity check + cross-repo 3/10/25/60 golden vector parity + zero IP leak.

Python 3.12 stdlib only. Zero network calls, zero LLM tokens.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import Any

_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
_TANDA_ROOT = _SCRIPTS_DIR.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from river_epoch_ledger import (  # noqa: E402
    FOUNDER_WALLET,
    build_shadow_epoch_ledger,
    mainnet_seed_epoch_input,
    verify_evm_merkle_proof,
)


def check_token_receipt_parity(tanda_root: pathlib.Path) -> dict[str, Any]:
    token_path = tanda_root / "contracts" / "TandaToken.sol"
    receipt_path = tanda_root / "TOKEN_BUILD_RECEIPT.txt"
    errors: list[str] = []

    if not token_path.exists() or not receipt_path.exists():
        return {"ok": False, "errors": ["Missing TandaToken.sol or TOKEN_BUILD_RECEIPT.txt"]}

    token_src = token_path.read_text(encoding="utf-8")
    token_sha = hashlib.sha256(token_path.read_bytes()).hexdigest()
    receipt_txt = receipt_path.read_text(encoding="utf-8")

    m = re.search(r"source\s+contracts/TandaToken\.sol\s+sha256:\s*([0-9a-f]{64})", receipt_txt)
    pinned_sha = m.group(1) if m else None
    if pinned_sha != token_sha:
        errors.append(f"TandaToken.sol sha256 {token_sha} != receipt pin {pinned_sha}")

    for required in ("32_340_000e18", "660_000e18", "FounderExcluded", "TOTAL_GENESIS = 33_000_000e18"):
        if required not in token_src:
            errors.append(f"Missing {required!r} in TandaToken.sol")
    if re.search(r"\bfunction\s+mint\b", token_src):
        errors.append("Forbidden function mint() found in TandaToken.sol")

    return {"ok": not errors, "source_sha256": token_sha, "errors": errors}


def check_legacy_rewards_quarantine(tanda_root: pathlib.Path) -> dict[str, Any]:
    errors: list[str] = []
    for folder in ("script", "scripts", "services", "tools"):
        d = tanda_root / folder
        if not d.exists():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.suffix not in (".sol", ".py", ".sh"):
                continue
            if p.name in ("gpo_pillar_audit.py",) or p.name.startswith("test_"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if "TandaRewards" in txt:
                errors.append(
                    f"Deploy/script path references deprecated TandaRewards: {p.relative_to(tanda_root).as_posix()}"
                )
    return {"ok": not errors, "errors": errors}


def check_river_proofs(tanda_root: pathlib.Path) -> dict[str, Any]:
    errors: list[str] = []
    ref_path = tanda_root / "docs" / "proof" / "river_epoch_ledger_phase1_reference.json"
    if not ref_path.exists():
        return {"ok": False, "errors": ["Missing docs/proof/river_epoch_ledger_phase1_reference.json"]}

    ref = json.loads(ref_path.read_text(encoding="utf-8"))
    plain = build_shadow_epoch_ledger(mainnet_seed_epoch_input(), include_proofs=False)
    if plain != ref:
        errors.append("Phase-1 default shadow ledger drifted from committed reference artifact")

    proved = build_shadow_epoch_ledger(mainnet_seed_epoch_input(), include_proofs=True)
    evm_root = proved.get("evm_keccak256_root")
    prov_root = proved.get("provisional_holds_root")
    if not evm_root or not str(evm_root).startswith("0x") or len(str(evm_root)) != 66:
        errors.append("Invalid evm_keccak256_root")
    for leaf in proved.get("verified_leaves", []):
        if leaf["entity_id"] == FOUNDER_WALLET:
            errors.append("Founder wallet leaked into verified_leaves")
        if not verify_evm_merkle_proof(leaf["evm_leaf_hash"], leaf["evm_merkle_proof"], evm_root):
            errors.append(f"Verified leaf proof failed for {leaf['entity_id']}")
    for hold in proved.get("provisional_bistander_holds", []):
        if not verify_evm_merkle_proof(hold["evm_provisional_leaf_hash"], hold["evm_merkle_proof"], prov_root):
            errors.append(f"Provisional hold proof failed for {hold['entity_id']}")

    return {
        "ok": not errors,
        "evm_keccak256_root": evm_root,
        "provisional_holds_root": prov_root,
        "verified_leaves": len(proved.get("verified_leaves", [])),
        "errors": errors,
    }


_FORBIDDEN_IP_DIGESTS = frozenset({
    "981317473441dfb0de1982b30e590113ca3871173ea6fd2715f3b39d13637f05",
    "2bab0718791e4cd134f97c251f6ade90b08e21a1e4c1990d939c2cd01e56898c",
    "481d01e8ea7af250c007af4b32f3b3268aab99bf9aed0d1a3ba2d33c7c9804e3",
    "271ee2cbf1d3791bbbcea4cf7ab7ed495c9d4c161f5af3fdad6f14cd11475436",
})
_FORBIDDEN_IP_RE = re.compile(
    r"\b(tx_log_coef|settlement_log_coef|alltime_depth|wallet_hbs)\s*:\s*([0-9]+(?:\.[0-9]+)?)"
)


def _scan_forbidden_ip_text(text: str, rel_label: str) -> list[str]:
    hits: list[str] = []
    for m_ip in _FORBIDDEN_IP_RE.finditer(text):
        key_name, raw_val = m_ip.group(1), m_ip.group(2)
        digest = hashlib.sha256(f"cso-hbs-ip-v1:{key_name}:{raw_val}".encode("utf-8")).hexdigest()
        if digest in _FORBIDDEN_IP_DIGESTS:
            hits.append(f"Proprietary IP constant for key {key_name!r} leaked in {rel_label}")
    return hits


def check_ssot_and_band_parity(tanda_root: pathlib.Path, workspace_root: pathlib.Path | None) -> dict[str, Any]:
    errors: list[str] = []
    proc = subprocess.run(
        [sys.executable, str(tanda_root / "scripts" / "ssot_check.py")],
        cwd=str(tanda_root),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        errors.append(f"tanda ssot_check.py failed: {(proc.stdout + proc.stderr).strip()}")

    self_audit_path = tanda_root / "scripts" / "gpo_pillar_audit.py"
    if self_audit_path.exists():
        errors.extend(
            _scan_forbidden_ip_text(
                self_audit_path.read_text(encoding="utf-8"),
                self_audit_path.relative_to(tanda_root).as_posix(),
            )
        )

    vector_hashes: dict[str, str] = {}
    if workspace_root is not None:
        candidates = {
            "agentmail-receiver": workspace_root / "agentmail-receiver" / "tandahbs_ip" / "hbs_band_vectors.json",
            "fluxnimbusai-web": workspace_root / "fluxnimbusai-web" / "scripts" / "hbs_band_vectors.json",
            "tanda-miniapp": workspace_root / "tanda-miniapp" / "src" / "lib" / "__tests__" / "hbs_band_vectors.json",
        }
        present = {name: p for name, p in candidates.items() if p.exists()}
        for name, p in present.items():
            vector_hashes[name] = hashlib.sha256(p.read_bytes()).hexdigest()
        if len(set(vector_hashes.values())) > 1:
            errors.append(f"Cross-repo hbs_band_vectors.json mismatch: {vector_hashes}")

        for repo_name in ("fluxnimbusai-web", "tanda-miniapp"):
            repo_dir = workspace_root / repo_name
            ssot_script = repo_dir / "scripts" / "ssot_check.py"
            if ssot_script.exists():
                sub = subprocess.run(
                    [sys.executable, str(ssot_script)],
                    cwd=str(repo_dir),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if sub.returncode != 0:
                    errors.append(f"{repo_name} ssot_check.py failed: {(sub.stdout + sub.stderr).strip()}")

        ts_engine = workspace_root / "tanda-miniapp" / "src" / "lib" / "multichainTrustEngine.ts"
        js_engine = workspace_root / "fluxnimbusai-web" / "api" / "wallet-behavior.js"
        for path in (ts_engine, js_engine):
            if path.exists():
                rel_path = path.relative_to(workspace_root).as_posix()
                errors.extend(_scan_forbidden_ip_text(path.read_text(encoding="utf-8"), rel_path))
        if js_engine.exists() and "ci-stub-neutral-v2" not in js_engine.read_text(encoding="utf-8"):
            errors.append("fluxnimbusai-web/api/wallet-behavior.js missing ci-stub-neutral-v2")

    return {"ok": not errors, "vector_hashes": vector_hashes, "errors": errors}


def run_audit(tanda_root: pathlib.Path, workspace_root: pathlib.Path | None = None) -> dict[str, Any]:
    checks = {
        "token_receipt_parity": check_token_receipt_parity(tanda_root),
        "legacy_rewards_quarantine": check_legacy_rewards_quarantine(tanda_root),
        "river_v21_proofs": check_river_proofs(tanda_root),
        "ssot_and_band_parity": check_ssot_and_band_parity(tanda_root, workspace_root),
    }
    ok = all(item["ok"] for item in checks.values())
    return {"schema": "gpo-pillar-audit/v1", "ok": ok, "checks": checks}


def run_selftest() -> int:
    ok_res = run_audit(_TANDA_ROOT, None)
    assert ok_res["ok"] is True, f"Expected live tanda audit pass, got {ok_res}"

    with tempfile.TemporaryDirectory(prefix="gpo_audit_selftest_") as td:
        fake = pathlib.Path(td)
        (fake / "contracts").mkdir()
        (fake / "services").mkdir()
        (fake / "contracts" / "TandaToken.sol").write_text("contract TandaToken { function mint() external {} }", encoding="utf-8")
        (fake / "TOKEN_BUILD_RECEIPT.txt").write_text("source   contracts/TandaToken.sol sha256: " + ("0" * 64), encoding="utf-8")
        (fake / "services" / "rogue.py").write_text("ref = 'TandaRewards'\n", encoding="utf-8")
        bad = check_token_receipt_parity(fake)
        assert bad["ok"] is False and len(bad["errors"]) >= 2, f"Expected failure detection, got {bad}"
        q_bad = check_legacy_rewards_quarantine(fake)
        assert q_bad["ok"] is False and "services/rogue.py" in q_bad["errors"][0], f"Expected quarantine hit, got {q_bad}"

    print("GPO_PILLAR_AUDIT SELF-TEST: 3/3 PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run $0 GPO Pillar Preflight Watchdog")
    parser.add_argument("--workspace-root", type=pathlib.Path, default=None, help="Parent dir containing sibling FluxNimbusAi repos")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run offline positive + negative watchdog self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_selftest()

    ws = args.workspace_root.resolve() if args.workspace_root else (_TANDA_ROOT.parent if (_TANDA_ROOT.parent / "agentmail-receiver").exists() else None)
    res = run_audit(_TANDA_ROOT, ws)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        for name, detail in res["checks"].items():
            status = "PASS" if detail["ok"] else "FAIL"
            print(f"[{status}] {name}")
            for err in detail["errors"]:
                print(f"  - {err}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
