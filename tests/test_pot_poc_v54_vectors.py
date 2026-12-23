"""Unit tests for canonical PoT x PoC v5.4 cross-repo test vectors."""
from __future__ import annotations

import pathlib
import sys
import unittest

_TANDA_ROOT = pathlib.Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _TANDA_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import pot_poc_v54_canonical_vectors as v54  # noqa: E402


class PotPocV54VectorsTest(unittest.TestCase):
    def test_all_eight_links_verify_cleanly(self) -> None:
        res = v54.verify_vectors()
        self.assertTrue(res["ok"], f"Vector verification errors: {res['errors']}")
        self.assertEqual(res["links_verified"], 8)
        self.assertEqual(len(res["vectors_sha256"]), 64)

    def test_no_private_enclave_or_spline_tokens_in_trust_guard(self) -> None:
        for rel in (
            "packages/trust-guard/src/pot_poc_v54_math.mjs",
            "packages/trust-guard/src/pot_poc_v54_vectors.json",
        ):
            txt = (_TANDA_ROOT / rel).read_text(encoding="utf-8").lower()
            for banned in ("enclave", "spline"):
                self.assertNotIn(banned, txt, f"{banned} leaked into {rel}")


if __name__ == "__main__":
    unittest.main()
