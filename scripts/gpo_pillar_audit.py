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

from river_customer_receipt import ASCENT_MILESTONES, CANARY_HBAS  # noqa: E402
from river_epoch_ledger import (  # noqa: E402
    FOUNDER_WALLET,
    build_shadow_epoch_ledger,
    mainnet_seed_epoch_input,
    verify_evm_merkle_proof,
)
from tandanomics_v3_reconciliation_sim import (  # noqa: E402
    RIVER_VAULT_CEILING_TANDA,
    derive_vault_consistent_e_base,
    run_selftest as run_tandanomics_selftest,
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

        v54_candidates = {
            "tanda": tanda_root / "packages" / "trust-guard" / "src" / "pot_poc_v54_vectors.json",
            "tanda-scripts": tanda_root / "scripts" / "pot_poc_v54_vectors.json",
            "fluxnimbusai-web": workspace_root / "fluxnimbusai-web" / "scripts" / "pot_poc_v54_vectors.json",
            "tandabill-website": workspace_root / "tandabill-website" / "scripts" / "pot_poc_v54_vectors.json",
        }
        v54_present = {name: p for name, p in v54_candidates.items() if p.exists()}
        v54_hashes = {name: hashlib.sha256(p.read_bytes()).hexdigest() for name, p in v54_present.items()}
        if len(set(v54_hashes.values())) > 1:
            errors.append(f"Cross-repo pot_poc_v54_vectors.json mismatch: {v54_hashes}")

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
        if js_engine.exists():
            js_text = js_engine.read_text(encoding="utf-8")
            if "ci-stub-neutral-v2" not in js_text:
                errors.append("fluxnimbusai-web/api/wallet-behavior.js missing ci-stub-neutral-v2")
            if "open_guest: 15, B1: 40, B2: 120, B3: 400, B4: 1000, B5: 2500" not in js_text:
                errors.append("fluxnimbusai-web/api/wallet-behavior.js missing canonical lookupMap (15/40/120/400/1000/2500)")

        rewards_html = workspace_root / "fluxnimbusai-web" / "tandabill" / "rewards" / "index.html"
        if rewards_html.exists():
            rewards_text = rewards_html.read_text(encoding="utf-8")
            for req in ("settled >= 60", "settled >= 25", "settled >= 10", "settled >= 3", "TandaSave", "Pull-Claim"):
                if req not in rewards_text:
                    errors.append(f"fluxnimbusai-web/tandabill/rewards/index.html missing {req!r}")
            for stale in ("settled >= 50", "settled >= 8", "175 bps", "365d Jubilee"):
                if stale in rewards_text:
                    errors.append(f"fluxnimbusai-web/tandabill/rewards/index.html retains stale copy/threshold {stale!r}")

    receipt_path = tanda_root / "scripts" / "river_customer_receipt.py"
    if receipt_path.exists():
        receipt_text = receipt_path.read_text(encoding="utf-8")
        if "daily_trust_quota_usdc" in receipt_text or "daily_bureau_lookup_allowance" not in receipt_text:
            errors.append("scripts/river_customer_receipt.py missing canonical daily_bureau_lookup_allowance schema")
        for hba in CANARY_HBAS:
            if hba.lower() not in receipt_text.lower():
                errors.append(f"scripts/river_customer_receipt.py missing Canary HBA exclusion {hba}")
        if tanda_root.resolve() == _TANDA_ROOT.resolve():
            quotas = [m.get("daily_bureau_lookup_allowance") for m in ASCENT_MILESTONES]
            if quotas != [120, 400, 1000, 2500]:
                errors.append(f"ASCENT_MILESTONES lookup quotas mismatch: {quotas}")

    return {"ok": not errors, "vector_hashes": vector_hashes, "errors": errors}


def check_river_vault_invariants(tanda_root: pathlib.Path) -> dict[str, Any]:
    """Verify TandaToken & TandaRiverVault source invariants match Phase-0/M4 guarantees."""
    errors: list[str] = []
    token_path = tanda_root / "contracts" / "TandaToken.sol"
    vault_path = tanda_root / "contracts" / "TandaRiverVault.sol"

    if not token_path.exists():
        errors.append("Missing contracts/TandaToken.sol")
    else:
        token_src = token_path.read_text(encoding="utf-8")
        token_lower = token_src.lower()
        for snippet, label in (
            ("33_000_000e18", "TOTAL_GENESIS 33_000_000e18"),
            ("32_340_000e18", "98% CommunityRiverVault genesis mint"),
            ("660_000e18", "2% POLVault genesis mint"),
            ("function burn(uint256", "deflationary burn(uint256) selector"),
            (FOUNDER_WALLET, "founder exclusion in constructor"),
        ):
            if snippet.lower() not in token_lower:
                errors.append(f"contracts/TandaToken.sol missing {label}")
        if re.search(r"\bfunction\s+mint\b", token_src):
            errors.append("contracts/TandaToken.sol exposes forbidden mint() selector")
        for admin_kw in ("ownable", "onlyowner", "upgradeto"):
            if re.search(rf"\b{admin_kw}\b", token_lower):
                errors.append(f"contracts/TandaToken.sol contains forbidden admin marker {admin_kw!r}")

    if not vault_path.exists():
        errors.append("Missing contracts/TandaRiverVault.sol")
    else:
        vault_src = vault_path.read_text(encoding="utf-8")
        vault_lower = vault_src.lower()
        for snippet, label in (
            (FOUNDER_WALLET, "FOUNDER_EXCLUDED address"),
            ("max_epoch_decay_bps = 175", "175 bps decay cap"),
            ("bps_denominator = 10_000", "10_000 bps denominator"),
            ("epoch_duration = 7 days", "7-day epoch cadence"),
            ("valid_ascent_mask = 0x3c", "B2..B5 valid ascent mask 0x3C"),
            ("msg.sender == founder_excluded", "claimEpoch founder exclusion"),
            ("(ascentbitmapafter & prev) != prev", "monotonic ascent bitmap check"),
            ("(ascentbitmapafter & ~valid_ascent_mask) != 0", "ascent bitmap mask check"),
            ("merkleproof.verifycalldata", "OpenZeppelin MerkleProof verification"),
            ("totalcommittedunclaimed", "committed unclaimed reserve accounting"),
            ("block.chainid", "EVM chainid leaf domain separation"),
            ("address(this)", "vault address leaf domain separation"),
            ("recycleexpiredepoch", "permissionless 365-day Jubilee recycle"),
        ):
            if snippet not in vault_lower:
                errors.append(f"contracts/TandaRiverVault.sol missing invariant: {label}")
        for admin_fn in (r"\bownable\b", r"\bonlyowner\b", r"\bupgradeto\b", r"\bfunction\s+(pause|unpause|sweep|withdraw|emergencywithdraw|mint)\b"):
            if re.search(admin_fn, vault_lower):
                errors.append(f"contracts/TandaRiverVault.sol exposes forbidden admin/escape hatch matching {admin_fn!r}")

    return {"ok": not errors, "errors": errors}


def check_copy_watermark_and_sacred_checkout(
    tanda_root: pathlib.Path, workspace_root: pathlib.Path | None
) -> dict[str, Any]:
    """Enforce River watermark compliance, zero-fee honesty, and checkout separation from $TANDA."""
    errors: list[str] = []
    for req_doc in (
        "docs/TANDA_RIVER_COPY_WATERMARK.md",
        "docs/TANDAHBS_VOCABULARY_LOCK.md",
        "docs/TANDA_RIVER_ULTIMATE_SPEC_V2.md",
    ):
        if not (tanda_root / req_doc).exists():
            errors.append(f"Missing required compliance/River doc: {req_doc}")

    ssot_path = tanda_root / "scripts" / "ssot.json"
    if not ssot_path.exists():
        errors.append("Missing scripts/ssot.json")
    else:
        ssot = json.loads(ssot_path.read_text(encoding="utf-8"))
        if ssot.get("zero_fee_mvp") is not True:
            errors.append("scripts/ssot.json zero_fee_mvp must remain True while contracts are fee-free MVP")
        if ssot.get("claim_fn") != "claimSettlement()":
            errors.append(f"scripts/ssot.json claim_fn drift: {ssot.get('claim_fn')!r}")
        banned = set(ssot.get("banned_terms", []))
        for req_term in ("$WLD", "TBTS", "streaks"):
            if req_term not in banned:
                errors.append(f"scripts/ssot.json banned_terms missing {req_term!r}")

    watermark_deny: tuple[tuple[str, re.Pattern[str]], ...] = (
        ("passive_income", re.compile(r"\bpassive\s+income\b", re.IGNORECASE)),
        ("earn_while_you_sleep", re.compile(r"\bearn\s+while\s+you\s+sleep\b", re.IGNORECASE)),
        ("profit_share", re.compile(r"\bprofit[- ]share\b", re.IGNORECASE)),
        ("revenue_share", re.compile(r"\brevenue[- ]share\b", re.IGNORECASE)),
        ("apy", re.compile(r"\bapy\b", re.IGNORECASE)),
        ("apr", re.compile(r"\bapr\b", re.IGNORECASE)),
        ("dividend", re.compile(r"\bdividends?\b", re.IGNORECASE)),
        ("yield", re.compile(r"\byield\b", re.IGNORECASE)),
        ("moon", re.compile(r"\bmoon\b", re.IGNORECASE)),
        ("fomo", re.compile(r"\bfomo\b", re.IGNORECASE)),
    )

    tanda_surfaces = [
        tanda_root / "scripts" / "river_customer_receipt.py",
        tanda_root / "scripts" / "river_epoch_ledger.py",
        tanda_root / "scripts" / "build_epoch_input_480.py",
        tanda_root / "scripts" / "crown_token_deflation_sim.py",
        tanda_root / "scripts" / "tandanomics_v3_reconciliation_sim.py",
        tanda_root / "docs" / "TANDA_CROWN_TOKEN_ARCHITECTURE.md",
        tanda_root / "docs" / "TANDANOMICS_V3_RECONCILIATION.md",
    ]
    for path in tanda_surfaces:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for label, pat in watermark_deny:
            if pat.search(text):
                errors.append(f"Watermark violation ({label}) in {path.relative_to(tanda_root)}")

    if workspace_root is not None:
        checkout_path = workspace_root / "tanda-miniapp" / "src" / "components" / "CreateBillForm" / "index.tsx"
        if checkout_path.exists():
            checkout_text = checkout_path.read_text(encoding="utf-8", errors="ignore")
            sacred_deny: tuple[tuple[str, re.Pattern[str]], ...] = watermark_deny + (
                ("cashtag_tanda", re.compile(r"\$tanda\b", re.IGNORECASE)),
                ("tanda_river_vault", re.compile(r"\bTandaRiverVault\b")),
                ("stake", re.compile(r"\bstak(e|ing)\b", re.IGNORECASE)),
                ("airdrop", re.compile(r"\bairdrops?\b", re.IGNORECASE)),
            )
            for label, pat in sacred_deny:
                if pat.search(checkout_text):
                    errors.append(f"Sacred checkout violation ({label}) in tanda-miniapp CreateBillForm/index.tsx")

        sibling_copy_surfaces = (
            workspace_root / "tanda-miniapp" / "src" / "components" / "CommunityCard" / "index.tsx",
            workspace_root / "tanda-miniapp" / "src" / "components" / "StewardshipCloseoutCard" / "index.tsx",
            workspace_root / "tanda-miniapp" / "src" / "components" / "HbsTrustCard" / "index.tsx",
            workspace_root / "tanda-miniapp" / "src" / "components" / "TandaRiverShowcase" / "index.tsx",
            workspace_root / "tanda-miniapp" / "src" / "lib" / "tandaRiverUtility.ts",
            workspace_root / "fluxnimbusai-web" / "skills" / "tandahbs-trust-bureau" / "SKILL.md",
            workspace_root / "fluxnimbusai-web" / "api" / "mcp.js",
            workspace_root / "fluxnimbusai-web" / "api" / "wallet-behavior.js",
            workspace_root / "fluxnimbusai-web" / "tandabill" / "rewards" / "index.html",
            workspace_root / "fluxnimbusai-web" / "tandabill" / "trust" / "index.html",
        )
        for path in sibling_copy_surfaces:
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for label, pat in watermark_deny:
                if pat.search(text):
                    errors.append(f"Watermark violation ({label}) in {path.relative_to(workspace_root)}")

    return {"ok": not errors, "errors": errors}


def check_tandanomics_v3_reconciliation(tanda_root: pathlib.Path) -> dict[str, Any]:
    import contextlib
    import io

    errors: list[str] = []
    sim_path = tanda_root / "scripts" / "tandanomics_v3_reconciliation_sim.py"
    if not sim_path.exists():
        errors.append("Missing scripts/tandanomics_v3_reconciliation_sim.py")
    else:
        sim_text = sim_path.read_text(encoding="utf-8")
        for marker in (
            "PAUSED_NO_GO",
            "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
            "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
            "compute_kaizen_shapley_pool",
            "compute_diverse_escrow_pool",
            "compute_tandasave_stewardship_pool",
            "step_adaptive_burn_controller",
            "adjudicate_pull_claim",
        ):
            if marker not in sim_text:
                errors.append(f"scripts/tandanomics_v3_reconciliation_sim.py missing required invariant {marker!r}")

    doc_path = tanda_root / "docs" / "TANDANOMICS_V3_RECONCILIATION.md"
    if not doc_path.exists():
        errors.append("Missing docs/TANDANOMICS_V3_RECONCILIATION.md")
    else:
        doc_text = doc_path.read_text(encoding="utf-8")
        for marker in ("32,340,000", "40% / 35% / 25%", "F_{\\text{floor}}", "Chain `480`", "TRAIN-2"):
            if marker not in doc_text:
                errors.append(f"docs/TANDANOMICS_V3_RECONCILIATION.md missing {marker!r}")

    if not errors and tanda_root.resolve() == _TANDA_ROOT.resolve():
        try:
            e_base = derive_vault_consistent_e_base()
            decay = 2.0 ** (-1.0 / 208.0)
            if abs((e_base / (1.0 - decay)) - RIVER_VAULT_CEILING_TANDA) > 1e-6:
                errors.append("TandaNomics v3.1 (E_base, tau) sum does not equal 32,340,000")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = run_tandanomics_selftest()
            if rc != 0:
                errors.append(f"tandanomics_v3_reconciliation_sim.run_selftest() exited {rc}")
        except Exception as exc:  # pragma: no cover - defensive runtime check
            errors.append(f"tandanomics_v3_reconciliation_sim self-test raised: {exc}")

    return {"ok": not errors, "errors": errors}


def run_audit(tanda_root: pathlib.Path, workspace_root: pathlib.Path | None = None) -> dict[str, Any]:
    checks = {
        "token_receipt_parity": check_token_receipt_parity(tanda_root),
        "legacy_rewards_quarantine": check_legacy_rewards_quarantine(tanda_root),
        "river_v21_proofs": check_river_proofs(tanda_root),
        "river_vault_invariants": check_river_vault_invariants(tanda_root),
        "copy_watermark_and_sacred_checkout": check_copy_watermark_and_sacred_checkout(tanda_root, workspace_root),
        "ssot_and_band_parity": check_ssot_and_band_parity(tanda_root, workspace_root),
        "tandanomics_v3_reconciliation": check_tandanomics_v3_reconciliation(tanda_root),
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
        (fake / "contracts" / "TandaRiverVault.sol").write_text("contract TandaRiverVault { function sweep() external {} }", encoding="utf-8")
        (fake / "TOKEN_BUILD_RECEIPT.txt").write_text("source   contracts/TandaToken.sol sha256: " + ("0" * 64), encoding="utf-8")
        (fake / "services" / "rogue.py").write_text("ref = 'TandaRewards'\n", encoding="utf-8")
        bad = check_token_receipt_parity(fake)
        assert bad["ok"] is False and len(bad["errors"]) >= 2, f"Expected failure detection, got {bad}"
        q_bad = check_legacy_rewards_quarantine(fake)
        assert q_bad["ok"] is False and "services/rogue.py" in q_bad["errors"][0], f"Expected quarantine hit, got {q_bad}"

        bad_vault = check_river_vault_invariants(fake)
        assert bad_vault["ok"] is False and len(bad_vault["errors"]) >= 4, f"Expected vault failure detection, got {bad_vault}"

        bad_ws = fake / "ws"
        (bad_ws / "tanda-miniapp" / "src" / "components" / "CreateBillForm").mkdir(parents=True)
        (bad_ws / "tanda-miniapp" / "src" / "components" / "CreateBillForm" / "index.tsx").write_text(
            "<div>Stake $TANDA Vault for passive income</div>", encoding="utf-8"
        )
        bad_copy = check_copy_watermark_and_sacred_checkout(fake, bad_ws)
        assert bad_copy["ok"] is False and any("Sacred checkout violation" in e for e in bad_copy["errors"]), (
            f"Expected sacred checkout detection, got {bad_copy}"
        )

        bad_tnv3 = check_tandanomics_v3_reconciliation(fake)
        assert bad_tnv3["ok"] is False and len(bad_tnv3["errors"]) >= 2, f"Expected v3.1 failure detection, got {bad_tnv3}"

        (bad_ws / "fluxnimbusai-web" / "tandabill" / "rewards").mkdir(parents=True)
        (bad_ws / "fluxnimbusai-web" / "tandabill" / "rewards" / "index.html").write_text(
            "if (settled >= 50) return 'B5'; // 175 bps", encoding="utf-8"
        )
        bad_parity = check_ssot_and_band_parity(_TANDA_ROOT, bad_ws)
        assert bad_parity["ok"] is False and any("retains stale" in e for e in bad_parity["errors"]), (
            f"Expected stale rewards detection, got {bad_parity}"
        )

    print("GPO_PILLAR_AUDIT SELF-TEST: 7/7 PASS")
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
