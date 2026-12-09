import pathlib
import sys
import tempfile
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from gpo_pillar_audit import check_token_receipt_parity, run_audit  # noqa: E402


class TestGpoPillarAudit(unittest.TestCase):
    def test_repo_audit_passes_cleanly(self) -> None:
        tanda_root = pathlib.Path(__file__).resolve().parent.parent
        sibling_root = tanda_root.parent if (tanda_root.parent / "agentmail-receiver").exists() else None
        res = run_audit(tanda_root, sibling_root)
        self.assertTrue(res["ok"], f"Expected clean GPO audit, got {res}")
        self.assertEqual(res["checks"]["river_v21_proofs"]["verified_leaves"], 3)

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
