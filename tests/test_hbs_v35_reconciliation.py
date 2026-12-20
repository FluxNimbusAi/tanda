"""Bounded pytest suite for HBS_Pass3.13b v3.5 reconciliation (card t_9d121396).

Covers: g(N) keyed strictly on distinct verified nullifiers, CCQC fail-closed on
missing sponsor nullifier cluster bindings, and the Antibody Bounty H=4 funded
50/50 burn/bounty strictly from slashed author bonds with zero treasury minting.
"""
import importlib.util
import math
from pathlib import Path

SIM_PATH = Path(__file__).resolve().parents[1] / "scripts" / "tandanomics_v3_reconciliation_sim.py"


def _load_sim():
    spec = importlib.util.spec_from_file_location("tandanomics_v3_reconciliation_sim", SIM_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SIM = _load_sim()

AUTHOR = "0xauthor0000000000000000000000000000000000"
REPORTER = "0xreporter0000000000000000000000000000000"
W1 = "0x1111111111111111111111111111111111111111"
W2 = "0x2222222222222222222222222222222222222222"
W3 = "0x3333333333333333333333333333333333333333"
ADJ = {"r4": {"r3"}, "r3": {"r4", "r2"}, "r2": {"r3", "r1"}, "r1": {"r2", "c1"}, "c1": {"r1"}}


# --- g(N) on distinct verified nullifiers ---

def test_g_keys_strictly_on_distinct_nullifiers():
    set_ = {(1, "0xN1"), (1, "0xn1"), (2, "0xN2")}
    assert len(SIM.distinct_verified_nullifiers(set_)) == 2
    g = SIM.utilization_gate_from_nullifiers(set_)
    assert abs(g - 2.0 / (2.0 + 5000.0)) < 1e-12


def test_g_same_nullifier_across_epochs_counts_once():
    set_ = {(5, "0xSAME"), (6, "0xSAME"), (7, "0xSAME")}
    assert len(SIM.distinct_verified_nullifiers(set_)) == 1
    g = SIM.utilization_gate_from_nullifiers(set_)
    assert abs(g - 1.0 / (1.0 + 5000.0)) < 1e-12


def test_g_empty_and_blanks():
    assert SIM.utilization_gate_from_nullifiers(set()) == 0.0
    assert SIM.utilization_gate_from_nullifiers({(1, "  "), (2, "")}) == 0.0


def test_g_is_concave_increasing():
    lo = SIM.utilization_gate_from_nullifiers({(1, "a"), (2, "b")})
    hi = SIM.utilization_gate_from_nullifiers({(1, "a"), (2, "b"), (3, "c")})
    assert 0.0 < lo < hi < 1.0


# --- CCQC fail-closed on missing sponsor bindings ---

def test_ccqc_require_bindings_zero_for_unbound():
    strict_map = {W1: "cluster-alpha"}
    out = SIM._ccqc_cluster_weights({W2: 50.0}, strict_map, math.log1p, require_bindings=True)
    assert out[W2] == 0.0


def test_ccqc_require_bindings_preserves_cluster_invariance():
    strict_map = {W1: "cluster-alpha", W2: "cluster-alpha"}
    split = SIM._ccqc_cluster_weights({W1: 25.0, W2: 25.0}, strict_map, math.log1p, require_bindings=True)
    whole = SIM._ccqc_cluster_weights({W1: 50.0}, strict_map, math.log1p, require_bindings=True)
    assert abs((split[W1] + split[W2]) - whole[W1]) < 1e-9
    assert whole[W1] > 0.0


def test_ccqc_default_mode_keeps_standalone_fallback():
    out = SIM._ccqc_cluster_weights({W1: 50.0}, None, math.log1p)
    assert out[W1] > 0.0


def test_adjudicate_missing_binding_fails_closed():
    set_ = set()
    res = SIM.adjudicate_pull_claim(
        wallet=W1, chain_id=480, epoch_id=1, world_id_nullifier="0xN1",
        claimed_epoch_nullifiers=set_, live_hbs_attestation="clean_verified",
        amount_tanda=100.0,
    )
    assert res["status"] == "verified_pull_claim_settled"
    assert res["ccqc_sponsor_bound"] is False
    assert res["ccqc_compression_credit"] == 0.0
    assert res["ccqc_fail_closed_reason"] == "missing_sponsor_nullifier_cluster_binding"


def test_adjudicate_with_binding_credits_and_counts():
    set_ = set()
    res = SIM.adjudicate_pull_claim(
        wallet=W1, chain_id=480, epoch_id=1, world_id_nullifier="0xN1",
        claimed_epoch_nullifiers=set_, live_hbs_attestation="clean_verified",
        amount_tanda=100.0, sponsor_nullifier_cluster="cluster-alpha",
    )
    assert res["ccqc_sponsor_bound"] is True
    assert res["ccqc_compression_credit"] > 0.0
    assert res["n_distinct_verified_nullifiers"] == 1
    res2 = SIM.adjudicate_pull_claim(
        wallet=W1, chain_id=480, epoch_id=2, world_id_nullifier="0xN1",
        claimed_epoch_nullifiers=set_, live_hbs_attestation="clean_verified",
        amount_tanda=100.0, sponsor_nullifier_cluster="cluster-alpha",
    )
    assert res2["n_distinct_verified_nullifiers"] == 1


# --- Antibody Bounty H=4, slashed-bond funded, zero minting ---

def test_bounty_constants():
    assert SIM.ANTIBODY_CLAWBACK_WINDOW_EPOCHS_H == 4
    assert SIM.ANTIBODY_MIN_REPORTER_GRAPH_DISTANCE == 4
    assert SIM.ANTIBODY_BURN_SHARE + SIM.ANTIBODY_BOUNTY_SHARE == 1.0


def test_bounty_settles_50_50_from_bond_zero_minting():
    res = SIM.settle_antibody_bounty(
        author_wallet=AUTHOR, reporter_wallet="r4", sponsor_cluster_wallets={"c1"},
        adjacency=ADJ, author_bond_tanda=200.0, violation_epoch=10, current_epoch=14,
    )
    assert res["status"] == "antibody_bounty_settled"
    assert res["burned_tanda"] == 100.0 and res["bounty_tanda"] == 100.0
    assert res["treasury_minted_tanda"] == 0.0 and res["zero_treasury_minting"] is True
    assert res["funding_source"] == "slashed_author_bond"
    assert res["author_bond_slashed_tanda"] == 200.0


def test_bounty_window_h4_boundary():
    common = dict(
        author_wallet=AUTHOR, reporter_wallet="r4", sponsor_cluster_wallets={"c1"},
        adjacency=ADJ, author_bond_tanda=200.0, violation_epoch=10,
    )
    at_h = SIM.settle_antibody_bounty(**common, current_epoch=14)
    assert at_h["status"] == "antibody_bounty_settled"
    late = SIM.settle_antibody_bounty(**common, current_epoch=15)
    assert late["status"] == "rejected" and late["reject_reason"] == "clawback_window_expired"


def test_bounty_distance_floor_h():
    common = dict(
        author_wallet=AUTHOR, sponsor_cluster_wallets={"c1"}, adjacency=ADJ,
        author_bond_tanda=200.0, violation_epoch=10, current_epoch=12,
    )
    d4 = SIM.settle_antibody_bounty(**common, reporter_wallet="r4")
    assert d4["status"] == "antibody_bounty_settled" and d4["reporter_graph_distance"] == 4
    d3 = SIM.settle_antibody_bounty(**common, reporter_wallet="r2")
    assert d3["status"] == "rejected" and d3["reject_reason"] == "reporter_graph_distance_below_h"


def test_bounty_rejects_inside_cluster_and_self_report():
    base = dict(
        author_wallet=AUTHOR, adjacency=ADJ, author_bond_tanda=200.0,
        violation_epoch=10, current_epoch=12,
    )
    inside = SIM.settle_antibody_bounty(**base, reporter_wallet="c1", sponsor_cluster_wallets={"c1"})
    assert inside["reject_reason"] == "reporter_inside_sponsor_cluster"
    same = SIM.settle_antibody_bounty(**base, reporter_wallet=AUTHOR, sponsor_cluster_wallets={"c1"})
    assert same["reject_reason"] == "reporter_is_author"


def test_bounty_rejects_unreachable_and_no_bond():
    common = dict(
        author_wallet=AUTHOR, adjacency=ADJ, violation_epoch=10, current_epoch=12,
    )
    unreach = SIM.settle_antibody_bounty(**common, reporter_wallet="zzz", sponsor_cluster_wallets={"c1"}, author_bond_tanda=200.0)
    assert unreach["reject_reason"] == "reporter_unreachable_from_sponsor_cluster"
    nobond = SIM.settle_antibody_bounty(**common, reporter_wallet="r4", sponsor_cluster_wallets={"c1"}, author_bond_tanda=0.0)
    assert nobond["reject_reason"] == "insufficient_author_bond"


def test_shortest_graph_distance_basics():
    assert SIM.shortest_graph_distance(ADJ, "r4", {"c1"}) == 4
    assert SIM.shortest_graph_distance(ADJ, "c1", {"c1"}) == 0
    assert SIM.shortest_graph_distance(ADJ, "c1", {"r4"}) == 4
    assert SIM.shortest_graph_distance(ADJ, "zzz", {"c1"}) is None


# --- Law S0 byte-level hygiene ---

def test_law_s0_bytes():
    raw = SIM_PATH.read_bytes()
    assert b"\r" not in raw
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.endswith(b"\n")
    assert b"\xe2\x80\x94" not in raw and b"\xe2\x80\x93" not in raw
