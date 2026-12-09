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
    check_legacy_rewards_quarantine,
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


if __name__ == "__main__":
    unittest.main()
