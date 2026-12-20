"""Bounded pytest suite for the canonical Python-lane reference equations
(card t_9d121401). Loads trust_guard_reference.py by path (repo convention).

Scope contract under test: packages/trust-guard/src stays strictly JS
verification with zero scoring internals and zero enclave tokens; this suite
is the ground-truth oracle and never imports the JS package.
"""
import importlib.util
from pathlib import Path

REF_PATH = Path(__file__).resolve().parents[1] / "trust_guard_reference.py"
SRC_JS = (
    Path(__file__).resolve().parents[1]
    / "packages"
    / "trust-guard"
    / "src"
    / "index.js"
)


def _load_ref():
    spec = importlib.util.spec_from_file_location("trust_guard_reference", REF_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ref = _load_ref()


# ---- Lane 1: AV-SBCC ------------------------------------------------------


def test_av_sbcc_fifty_times_ten_cents():
    assert ref.av_sbcc_cap([0.10] * 50) == 26.21


def test_av_sbcc_twelve_times_120():
    assert ref.av_sbcc_cap([120.0] * 12) == 1288.47


# ---- Lane 2: NSMF ---------------------------------------------------------


def test_nsmf_one_human_plus_100_bots_is_one():
    assert ref.nsf_max_flow(1, 100) == 1.0


def test_nsmf_fifty_humans_is_fifty():
    assert ref.nsf_max_flow(50, 0) == 50.0


def test_nsmf_no_humans_is_zero():
    assert ref.nsf_max_flow(0, 25) == 0.0


# ---- Lane 3: RFC 8693 -----------------------------------------------------


def test_rfc8693_depth_one_is_min_floor():
    assert ref.rfc8693_floor_decay([72, 68]) == 68.0


def test_rfc8693_depth_three_decays_twice():
    assert ref.rfc8693_floor_decay([72, 68, 66, 65]) == 46.96


def test_rfc8693_depth_two_low_floor():
    assert ref.rfc8693_floor_decay([72, 68, 12]) == 10.20


def test_rfc8693_depth_four_is_zero():
    assert ref.rfc8693_floor_decay([72, 68, 66, 65, 64]) == 0.0


def test_rfc8693_depth_zero_is_zero():
    assert ref.rfc8693_floor_decay([72]) == 0.0


# ---- Scope contract -------------------------------------------------------


def test_trust_guard_src_carries_no_enclave_or_spline_tokens():
    lowered = SRC_JS.read_text(encoding="utf-8").lower()
    assert "enclave" not in lowered
    assert "spline" not in lowered
