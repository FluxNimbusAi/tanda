#!/usr/bin/env python3
"""Unit and Python-vs-Node JS parity tests for Wave-2 TandaHBS actuarial engine."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import hbs_wave2_actuarial_engine as eng


class TestHbsWave2ActuarialEngine(unittest.TestCase):
    def test_wave2_forgetting_and_poisson_canary_survival(self):
        clean = [{"tp": 10, "fn": 0, "tn": 10, "fp": 0}] * 20
        rogue = [{"tp": 10, "fn": 0, "tn": 0, "fp": 10}]
        surv_u = next(
            k for k in range(1, 60)
            if eng.compute_decayed_canary_youden_j(clean + rogue * k, gamma=1.0, psi_fp=1.0)["verdict"] == "REVOKED"
        )
        surv_d = next(
            k for k in range(1, 60)
            if eng.compute_decayed_canary_youden_j(clean + rogue * k)["verdict"] == "REVOKED"
        )
        self.assertEqual(surv_u, 37)
        self.assertEqual(surv_d, 4)

    def test_sliding_straddle_and_concave_av_sbcc(self):
        ms = eng.compute_sliding_straddle_lambda(1000.0, 1500.0, 2000.0)
        self.assertEqual(ms["v_eff_usd"], 3000.0)
        self.assertEqual(ms["lambda_extrap"], 3.0)
        self.assertEqual(ms["p_extrap"], 3.4225)
        hl = eng.compute_sliding_straddle_lambda(1000.0, 1000.0, 1000.0)
        self.assertEqual(hl["p_extrap"], 0.0)
        self.assertEqual(eng.compute_concave_av_sbcc(13.0811, 5.0)["concave_cap_usd"], 26.21)
        self.assertEqual(eng.compute_concave_av_sbcc(47.4275, 1440.0)["concave_cap_usd"], 1288.47)
        wh = eng.compute_concave_av_sbcc(90.0, 100000.0)
        self.assertEqual(wh["linear_cap_usd"], 166525.0)
        self.assertEqual(wh["concave_cap_usd"], 27448.68)

    def test_python_vs_node_js_parity(self):
        script = (
            "import { computeDecayedCanaryYoudenJ, computeSlidingStraddleLambda, computeConcaveAvSbcc } "
            "from './packages/trust-guard/src/index.js';"
            "const clean = Array.from({length:20},()=>({tp:10,fn:0,tn:10,fp:0}));"
            "const rogue = Array.from({length:4},()=>({tp:10,fn:0,tn:0,fp:10}));"
            "console.log(JSON.stringify({"
            "  youden: computeDecayedCanaryYoudenJ([...clean,...rogue]),"
            "  straddle: computeSlidingStraddleLambda(1000,1500,2000),"
            "  honest: computeSlidingStraddleLambda(1000,1000,1000),"
            "  whale: computeConcaveAvSbcc(90,100000),"
            "  dust: computeConcaveAvSbcc(13.0811,5)"
            "}));"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=str(ROOT),
            check=True,
            capture_output=True,
            text=True,
        )
        js = json.loads(proc.stdout)
        py_y = eng.compute_decayed_canary_youden_j(
            [{"tp": 10, "fn": 0, "tn": 10, "fp": 0}] * 20 + [{"tp": 10, "fn": 0, "tn": 0, "fp": 10}] * 4
        )
        self.assertEqual(js["youden"]["jHat"], py_y["j_hat"])
        self.assertEqual(js["youden"]["verdict"], py_y["verdict"])
        self.assertEqual(js["straddle"]["pExtrap"], 3.4225)
        self.assertEqual(js["honest"]["pExtrap"], 0.0)
        self.assertEqual(js["whale"]["concaveCapUsd"], 27448.68)
        self.assertEqual(js["dust"]["concaveCapUsd"], 26.21)

    def test_smt_n_info_trinity_exclusion(self):
        manifest = {"smt": {"depth": 256, "leaf_tag": "TSE-P1-LF", "node_tag": "TSE-P1-N0", "epoch_root": "0x" + "00" * 32}, "stewards": [], "sovereign_trinity_exclusions": []}
        res = eng.ingest_epoch_smt_n_info(manifest, "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8")
        self.assertTrue(res["ok"])
        self.assertTrue(res["excluded"])
        self.assertEqual(res["n_info"], 0)
        bad = eng.ingest_epoch_smt_n_info(manifest, "not-an-address")
        self.assertFalse(bad["ok"])


if __name__ == "__main__":
    unittest.main()
