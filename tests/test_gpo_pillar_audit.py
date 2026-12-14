import pathlib
import sys
import tempfile
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from gpo_pillar_audit import (  # noqa: E402
    _FORBIDDEN_IP_DIGESTS,
    _scan_forbidden_ip_text,
    check_copy_watermark_and_sacred_checkout,
    check_legacy_rewards_quarantine,
    check_river_vault_invariants,
    check_ssot_and_band_parity,
    check_tandanomics_v3_reconciliation,
    check_token_receipt_parity,
    run_audit,
)


class TestGpoPillarAudit(unittest.TestCase):
    def test_repo_audit_passes_cleanly(self) -> None:
        tanda_root = pathlib.Path(__file__).resolve().parent.parent
        sibling_root = tanda_root.parent if (tanda_root.parent / "agentmail-receiver").exists() else None
        res = run_audit(tanda_root, sibling_root)
        self.assertTrue(res["ok"], f"Expected clean GPO audit, got {res}")
        self.assertEqual(res["checks"]["river_v21_proofs"]["verified_leaves"], 3)
        self.assertTrue(res["checks"]["river_vault_invariants"]["ok"])
        self.assertTrue(res["checks"]["copy_watermark_and_sacred_checkout"]["ok"])
        self.assertTrue(res["checks"]["tandanomics_v3_reconciliation"]["ok"])

    def test_audit_script_contains_zero_plaintext_ip_weights(self) -> None:
        self.assertEqual(len(_FORBIDDEN_IP_DIGESTS), 4)
        audit_src = (SCRIPTS_DIR / "gpo_pillar_audit.py").read_text(encoding="utf-8")
        self.assertEqual(_scan_forbidden_ip_text(audit_src, "scripts/gpo_pillar_audit.py"), [])

    def test_legacy_rewards_quarantine_scans_services_and_tools(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gpo_quarantine_test_") as td:
            root = pathlib.Path(td)
            (root / "services").mkdir()
            (root / "tools").mkdir()
            (root / "services" / "bad_svc.py").write_text("x = 'TandaRewards'\n", encoding="utf-8")
            (root / "tools" / "bad_tool.py").write_text("y = 'TandaRewards'\n", encoding="utf-8")
            res = check_legacy_rewards_quarantine(root)
            self.assertFalse(res["ok"])
            self.assertEqual(len(res["errors"]), 2)

    def test_token_receipt_drift_detected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gpo_audit_test_") as td:
            root = pathlib.Path(td)
            (root / "contracts").mkdir()
            (root / "contracts" / "TandaToken.sol").write_text("contract TandaToken {}", encoding="utf-8")
            (root / "TOKEN_BUILD_RECEIPT.txt").write_text(
                "source   contracts/TandaToken.sol sha256: " + ("f" * 64),
                encoding="utf-8",
            )
            res = check_token_receipt_parity(root)
            self.assertFalse(res["ok"])
            self.assertGreaterEqual(len(res["errors"]), 2)

    def test_river_vault_mutation_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gpo_vault_mut_") as td:
            root = pathlib.Path(td)
            (root / "contracts").mkdir()
            (root / "contracts" / "TandaToken.sol").write_text(
                "contract TandaToken { function mint() external {} }", encoding="utf-8"
            )
            (root / "contracts" / "TandaRiverVault.sol").write_text(
                "contract TandaRiverVault { function sweep() external {} }", encoding="utf-8"
            )
            res = check_river_vault_invariants(root)
            self.assertFalse(res["ok"])
            self.assertTrue(any("mint" in e for e in res["errors"]))
            self.assertTrue(any("sweep" in e for e in res["errors"]))

    def test_sacred_checkout_and_watermark_mutation_rejected(self) -> None:
        tanda_root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(prefix="gpo_copy_mut_") as td:
            fake_ws = pathlib.Path(td)
            checkout_dir = fake_ws / "tanda-miniapp" / "src" / "components" / "CreateBillForm"
            checkout_dir.mkdir(parents=True)
            (checkout_dir / "index.tsx").write_text(
                "<button>Stake $TANDA Vault for guaranteed APY</button>", encoding="utf-8"
            )
            res = check_copy_watermark_and_sacred_checkout(tanda_root, fake_ws)
            self.assertFalse(res["ok"])
            self.assertTrue(any("Sacred checkout violation" in e for e in res["errors"]))

    def test_tandanomics_v3_reconciliation_rejects_missing_or_drifted_artifacts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="gpo_tnv3_mut_") as td:
            root = pathlib.Path(td)
            res = check_tandanomics_v3_reconciliation(root)
            self.assertFalse(res["ok"])
            self.assertGreaterEqual(len(res["errors"]), 2)

    def test_ssot_and_band_parity_rejects_stale_rewards_copy_and_gate50(self) -> None:
        tanda_root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(prefix="gpo_rewards_mut_") as td:
            fake_ws = pathlib.Path(td)
            rewards_dir = fake_ws / "fluxnimbusai-web" / "tandabill" / "rewards"
            rewards_dir.mkdir(parents=True)
            (rewards_dir / "index.html").write_text("if (settled >= 50) return 'B5'; // 175 bps", encoding="utf-8")
            res = check_ssot_and_band_parity(tanda_root, fake_ws)
            self.assertFalse(res["ok"])
            self.assertTrue(any("retains stale" in e for e in res["errors"]))


if __name__ == "__main__":
    unittest.main()
