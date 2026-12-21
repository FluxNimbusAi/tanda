"""Whitepaper/TandaHBS math parity invariants (card A2A_Pass1.13).

Pins owner-declared GCF Golden canon and asserts trust-guard code parity:
33M fixed cap split, AV-SBCC declared caps (reconciliation tripwire),
10-field TrustAttestationV2 struct, clusters.size == 3 sponsor
independence, 6000 bp Paradiso evaluator floor, cold F=12.0 full margin.
Law S0: zero Unicode dashes. Zero internals. Explicit paths only.
"""
import json
import math
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TG = ROOT / "packages" / "trust-guard"
INDEX_JS = TG / "src" / "index.js"
MPOT_MJS = TG / "src" / "mpot_triad.mjs"

# GCF Golden canon (owner-locked 2026-12-21, Trinity card)
GENESIS_CAP = 33_000_000
RIVER_VAULT = 32_340_000      # 98% River
POL_POOL = 660_000            # 2% POL
FOUNDER_HBA = 0               # 0% Founder & HBA (forever)
AV_SBCC_DECLARED_CAP = 1288.47   # owner-declared gloss: 12 x $120.00
AV_SBCC_DECLARED_SUB = 26.21     # owner-declared gloss: 50 x $0.10
AV_SBCC_TRUE_CAP_PRODUCT = 1440.00  # true arithmetic 12 * 120.00
AV_SBCC_TRUE_SUB_PRODUCT = 5.00     # true arithmetic 50 * 0.10
PARADISO_FLOOR_BP = 6000
COLD_FLOOR_BP = 1200             # F=12.0 cold start
TRUST_ATTESTATION_V2_FIELDS = [
    "wallet", "sponsorCommitment", "agentCardHash", "delegationDepth",
    "taskNonce", "verifiedFloorBp", "leaseSliceUsdcMicros", "iat", "exp",
    "policyHash",
]
NODE = shutil.which("node")


def node_json(script: str) -> dict:
    if not NODE:
        raise unittest.SkipTest("node not on PATH; runtime parity requires node")
    r = subprocess.run([NODE, "--input-type=module", "-e", script],
                       cwd=str(TG), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, "node runtime failed: " + r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


RUNTIME = """
import { computeBilateralActuarialMargin, evaluateErc8183TriadAndMutualPoT,
         computeAudienceTaskNonce, FORBIDDEN_SIGNERS } from "./src/mpot_triad.mjs";
import { CANONICAL_ATTESTATION_TYPES, ERC8183_MIN_EVALUATOR_FLOOR_BP,
         MASTER_WALLET, computeAudienceTaskNonce as canonicalNonce } from "./src/index.js";
const ATTESTER = "0x1111111111111111111111111111111111111111";
const ORIGIN_A = "https://x402.merchant-alpha.world";
const RAW_NONCE = "epoch21_job_0001";
const POLICY = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
function base() {
  return {
    clientAtt: { wallet: "0x1000000000000000000000000000000000000001",
      sponsorCommitment: "0xbbb1", clusterId: "c_client", delegationDepth: 1,
      taskNonce: computeAudienceTaskNonce(ORIGIN_A, RAW_NONCE),
      verifiedFloorBp: 5970, leaseSliceUsdcMicros: "150000000",
      iat: 1700000000, exp: 1700000300, policyHash: POLICY },
    providerAtt: { wallet: "0x2000000000000000000000000000000000000002",
      sponsorCommitment: "0xbbb2", clusterId: "c_provider", delegationDepth: 1,
      taskNonce: "0x22", verifiedFloorBp: 7200, leaseSliceUsdcMicros: "250000000",
      iat: 1700000000, exp: 1700000300, policyHash: POLICY },
    evaluatorAtt: { wallet: "0x3000000000000000000000000000000000000003",
      sponsorCommitment: "0xbbb3", clusterId: "c_evaluator", delegationDepth: 0,
      taskNonce: "0x33", verifiedFloorBp: 7500, leaseSliceUsdcMicros: "250000000",
      iat: 1700000000, exp: 1700000300, policyHash: POLICY },
    expectedProviderOrigin: ORIGIN_A, clientRawNonce: RAW_NONCE,
    jobUsdcMicros: "100000000", recoveredSigners: [ATTESTER, ATTESTER, ATTESTER],
    nowUnixSec: 1700000120
  };
}
const out = {};
const v = evaluateErc8183TriadAndMutualPoT(base());
out.valid = { ok: v.ok, vetoCode: v.vetoCode, independentSeats: v.independentSeats };
const cold = base(); cold.clientAtt.verifiedFloorBp = 1200;
const cv = evaluateErc8183TriadAndMutualPoT(cold);
out.cold = { ok: cv.ok, margin: cv.requiredClientMarginMicros };
const ring = base(); ring.evaluatorAtt.clusterId = "c_client";
out.ring = { vetoCode: evaluateErc8183TriadAndMutualPoT(ring).vetoCode };
const low = base(); low.evaluatorAtt.verifiedFloorBp = 5999;
out.lowEval = { vetoCode: evaluateErc8183TriadAndMutualPoT(low).vetoCode };
const over = base(); over.jobUsdcMicros = "200000000";
out.slice = { vetoCode: evaluateErc8183TriadAndMutualPoT(over).vetoCode };
const z = base(); z.recoveredSigners = ["0x0000000000000000000000000000000000000000"];
out.zeroSigner = { vetoCode: evaluateErc8183TriadAndMutualPoT(z).vetoCode };
out.mid = computeBilateralActuarialMargin(5600, 5600, "100000000", "150000000").requiredMarginMicros;
out.zero = computeBilateralActuarialMargin(10000, 10000, "100000000", "150000000").requiredMarginMicros;
out.sliceExceeded = computeBilateralActuarialMargin(5970, 7200, "200000000", "150000000").code;
out.nonceCross = canonicalNonce("HTTPS://FluxNimbusAi.com/", "raw") ===
                   computeAudienceTaskNonce("https://fluxnimbusai.com", "raw");
out.nonceFmt = { canonical: /^0x[0-9a-f]{64}$/.test(canonicalNonce("Origin-X", "raw")),
                 module: /^0x[0-9a-f]{64}$/.test(computeAudienceTaskNonce("Origin-X", "raw")) };
out.floorBp = ERC8183_MIN_EVALUATOR_FLOOR_BP;
out.struct = CANONICAL_ATTESTATION_TYPES.TrustAttestationV2;
out.masterForbidden = FORBIDDEN_SIGNERS.has(MASTER_WALLET.toLowerCase());
console.log(JSON.stringify(out));
"""


def expected_margin_ppm(f_client_bp: float, f_provider_bp: float) -> int:
    fc = max(0.0, min(100.0, f_client_bp / 100.0))
    fp = max(0.0, min(100.0, f_provider_bp / 100.0))
    relief = (max(0.0, fc - 12) / 88) ** 1.6
    trust = 0.85 + 0.15 * ((max(0.0, fp - 12) / 88) ** 1.6)
    ratio = max(0.0, min(1.0, 1 - relief * trust))
    return math.floor(ratio * 1_000_000 + 0.5)


class PillarMathParityInvariants(unittest.TestCase):
    def test_genesis_cap_split(self):
        assert GENESIS_CAP == 33_000_000
        assert RIVER_VAULT == int(GENESIS_CAP * 0.98) == 32_340_000
        assert POL_POOL == int(GENESIS_CAP * 0.02) == 660_000
        assert FOUNDER_HBA == 0
        assert RIVER_VAULT + POL_POOL + FOUNDER_HBA == GENESIS_CAP


    def test_av_sbcc_declared_cap_tripwire(self):
        # Owner-declared canon is pinned verbatim; true products are pinned
        # separately. If either side changes, this tripwire fails until the
        # owner reconciles the gloss (12 x $120.00 vs 1288.47).
        assert AV_SBCC_DECLARED_CAP == 1288.47
        assert AV_SBCC_DECLARED_SUB == 26.21
        assert AV_SBCC_TRUE_CAP_PRODUCT == 12 * 120.00 == 1440.00
        assert AV_SBCC_TRUE_SUB_PRODUCT == 50 * 0.10 == 5.00
        src = INDEX_JS.read_text(encoding="utf-8") + MPOT_MJS.read_text(encoding="utf-8")
        assert "1288.47" not in src  # no silent hardcoded divergence in code


    def test_struct_and_floor_constants(self):
        d = node_json(RUNTIME)
        struct_names = [f["name"] if isinstance(f, dict) else f for f in d["struct"]]
        assert struct_names == TRUST_ATTESTATION_V2_FIELDS
        assert "agentCardHash" in struct_names
        assert d["floorBp"] == 6000 == PARADISO_FLOOR_BP
        assert d["masterForbidden"] is True
        # Unified RFC-6454 wire: mixed-case + trailing-slash origins normalize identically
        # across #421 canonical and #422 module (card A2A_Pass1.13b_NonceUnify).
        assert d["nonceCross"] is True
        assert d["nonceFmt"]["canonical"] is True
        assert d["nonceFmt"]["module"] is True


    def test_triad_independence_and_floor(self):
        d = node_json(RUNTIME)
        assert d["valid"] == {"ok": True, "vetoCode": "NONE", "independentSeats": 3}
        assert d["ring"]["vetoCode"] == "ERR_COLLUSIVE_SPONSOR_RING"
        assert d["lowEval"]["vetoCode"] == "ERR_EVALUATOR_BELOW_PARADISO_6000BP"
        assert d["zeroSigner"]["vetoCode"] == "ERR_ZERO_SIGNER"


    def test_cold_f12_full_margin_reset_arbitrage(self):
        d = node_json(RUNTIME)
        # Cold F=12.0 (1200 bp) client: relief is zero, margin is 100% of the
        # job, i.e. $0 reset arbitrage protection.
        assert d["cold"] == {"ok": True, "margin": "100000000"}
        assert d["slice"]["vetoCode"] == "ERR_SLICE_EXCEEDED"
        assert d["sliceExceeded"] == "ERR_SLICE_EXCEEDED"


    def test_bilateral_margin_parity_independent_recomputation(self):
        d = node_json(RUNTIME)
        ppm_mid = expected_margin_ppm(5600, 5600)
        job = 100_000_000
        expected_mid = str((job * ppm_mid + 999_999) // 1_000_000)
        assert d["mid"] == expected_mid
        assert d["zero"] == "0"  # 100% floors zero the margin


if __name__ == "__main__":
    unittest.main()
