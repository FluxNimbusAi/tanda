"""PoT v4 invariant lane for card t_9d121401 (FluxNimbusAi/tanda).

Python reconciliation lane: canonical reference equations pinned to the
card's asserted constants. Helper module: trust_guard_reference.py at repo
root. packages/trust-guard/src stays strictly JS EIP-712 verification with
zero scoring internals and zero enclave tokens; this lane is the
ground-truth oracle only.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF_PATH = ROOT / "trust_guard_reference.py"
SRC_JS = ROOT / "packages" / "trust-guard" / "src" / "index.js"
SELF_PATH = Path(__file__).resolve()


def _load_ref():
    spec = importlib.util.spec_from_file_location("trust_guard_reference", REF_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ref = _load_ref()


# ---- (a) AV-SBCC ----------------------------------------------------------


def test_av_sbcc_fifty_times_ten_cents_hits_26_21():
    assert ref.av_sbcc_cap([0.10] * 50) == 26.21


def test_av_sbcc_twelve_times_120_hits_1288_47():
    assert ref.av_sbcc_cap([120.0] * 12) == 1288.47


# ---- (b) NSMF (Edmonds-Karp) ----------------------------------------------


def test_nsmf_one_human_plus_100_bots_hits_1_0():
    assert ref.nsf_max_flow(1, 100) == 1.0


def test_nsmf_fifty_humans_hits_50_0():
    assert ref.nsf_max_flow(50, 0) == 50.0


def test_nsmf_no_humans_hits_0_0():
    assert ref.nsf_max_flow(0, 25) == 0.0


# ---- (c) RFC 8693 ---------------------------------------------------------


def test_rfc8693_depth1_hits_68_0():
    assert ref.rfc8693_floor_decay([72, 68]) == 68.0


def test_rfc8693_depth3_hits_46_96():
    assert ref.rfc8693_floor_decay([72, 68, 66, 65]) == 46.96


def test_rfc8693_depth2_low_floor_hits_10_20():
    assert ref.rfc8693_floor_decay([72, 68, 12]) == 10.20


def test_rfc8693_depth4_hits_0_0():
    assert ref.rfc8693_floor_decay([72, 68, 66, 65, 64]) == 0.0


# ---- scope contract + Law S0 byte hygiene ---------------------------------


def test_trust_guard_src_carries_no_enclave_or_spline_tokens():
    lowered = SRC_JS.read_text(encoding="utf-8").lower()
    assert "enclave" not in lowered
    assert "spline" not in lowered


def test_law_s0_bytes():
    raw = SELF_PATH.read_bytes()
    assert b"\r" not in raw
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.endswith(b"\n")
    assert b"\xe2\x80\x94" not in raw and b"\xe2\x80\x93" not in raw
