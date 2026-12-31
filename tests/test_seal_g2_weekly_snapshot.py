"""Tests for G2 weekly snapshot seal and pin verification (ACEO R24, card t_24e1b001)."""
import unittest
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import seal_g2_weekly_snapshot as seal

REAL_SNAP = REPO_ROOT / ".well-known" / "gate-g2-falsification-snapshots.json"
SCRIPT = REPO_ROOT / "scripts" / "seal_g2_weekly_snapshot.py"

GOLDEN_REL = Path("docs/TANDA_WHITEPAPER_2027_GOLDEN.md")
VECTORS_REL = Path("scripts/pot_poc_v54_vectors.json")
CHALLENGES_REL = Path(".well-known/kaizen-challenges.json")


class TestVerifyRealRepo(unittest.TestCase):
    """Verify pinned hashes and real file digests on the actual repo Slot 1."""

    def test_verify_pinned_and_files_pass_on_real_slot1(self):
        doc = seal.load_snapshots(REAL_SNAP)
        self.assertEqual(seal.verify_pinned(doc), [])
        self.assertEqual(seal.verify_files(doc, repo_root=REPO_ROOT), [])

    def test_verify_files_fails_closed_on_tampered_file_hash(self):
        doc = seal.load_snapshots(REAL_SNAP)
        doc["snapshots"][0]["golden_md_sha256"] = "0" * 64
        errors = seal.verify_files(doc, repo_root=REPO_ROOT)
        self.assertTrue(any("golden_md_sha256" in e for e in errors))

    def test_verify_files_fails_closed_on_invalid_hex(self):
        doc = seal.load_snapshots(REAL_SNAP)
        doc["snapshots"][0]["vectors_sha256"] = "zz"
        errors = seal.verify_files(doc, repo_root=REPO_ROOT)
        self.assertTrue(any("vectors_sha256" in e for e in errors))

    def test_verify_pinned_fails_closed_on_tampered_snapshot_sha(self):
        doc = seal.load_snapshots(REAL_SNAP)
        doc["snapshots"][0]["snapshot_sha256"] = "f" * 64
        errors = seal.verify_pinned(doc)
        self.assertTrue(any("snapshot_sha256" in e for e in errors))


class TestEmitCurrent(unittest.TestCase):
    """emit_current behavior on temp snapshot copies."""

    def _run_cli(self, snap_path, as_of):
        cmd = [
            sys.executable, "-B", str(SCRIPT),
            "--snapshot-path", str(snap_path),
            "--as-of-date", as_of,
            "--emit-current",
        ]
        return subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=120)

    def test_emit_current_on_2026_12_31_is_zero_write_noop(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "snapshots.json"
            orig = REAL_SNAP.read_bytes()
            tmp.write_bytes(orig)
            proc = self._run_cli(tmp, "2026-12-31")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(proc.stdout)
            self.assertTrue(summary["verify_passed"])
            self.assertEqual(summary["newly_sealed_slots"], [])
            self.assertEqual(tmp.read_bytes(), orig)

    def test_emit_current_on_2027_01_04_seals_slot2(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "snapshots.json"
            orig = REAL_SNAP.read_bytes()
            tmp.write_bytes(orig)
            proc = self._run_cli(tmp, "2027-01-04")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(proc.stdout)
            self.assertTrue(summary["verify_passed"])
            self.assertEqual(summary["newly_sealed_slots"], [2])

            raw = tmp.read_bytes()
            self.assertNotEqual(raw, orig)
            self.assertNotIn(b"\r", raw)
            doc = json.loads(raw.decode("utf-8"))

            slot2 = next(s for s in doc["snapshots"] if s["slot"] == 2)
            self.assertEqual(slot2["status"], "SEALED")
            self.assertEqual(slot2["pii_bytes"], 0)
            self.assertEqual(slot2["whitepaper_tag"], "whitepaper-v3.6.1-spec")
            self.assertEqual(slot2["theorem_proofs"], "50/50")
            self.assertEqual(slot2["monte_carlo_regimes"], "10/10")
            self.assertEqual(slot2["golden_md_sha256"], seal.sha256_file(REPO_ROOT / GOLDEN_REL))
            self.assertEqual(slot2["vectors_sha256"], seal.sha256_file(REPO_ROOT / VECTORS_REL))
            self.assertEqual(slot2["challenges_sha256"], seal.sha256_file(REPO_ROOT / CHALLENGES_REL))
            self.assertEqual(slot2["verified_community_count"], 0)
            self.assertEqual(slot2["internal_dogfood_count"], 4)

            slot1 = next(s for s in doc["snapshots"] if s["slot"] == 1)
            self.assertEqual(slot1["status"], "SEALED")
            self.assertEqual(slot1["snapshot_sha256"],
                             next(s for s in json.loads(orig.decode("utf-8"))["snapshots"] if s["slot"] == 1)["snapshot_sha256"])
            for s in doc["snapshots"]:
                if s["slot"] in (3, 4):
                    self.assertEqual(s["status"], "SCHEDULED")

            # Subsequent verification passes on the sealed temp copy.
            self.assertEqual(seal.verify_pinned(doc), [])
            self.assertEqual(seal.verify_files(doc, repo_root=REPO_ROOT), [])

    def test_emit_current_rejects_bad_as_of_date(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "snapshots.json"
            tmp.write_bytes(REAL_SNAP.read_bytes())
            proc = self._run_cli(tmp, "2027-1-4")
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(tmp.read_bytes(), REAL_SNAP.read_bytes())


if __name__ == "__main__":
    unittest.main()